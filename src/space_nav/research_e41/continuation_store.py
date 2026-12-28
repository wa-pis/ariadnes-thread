"""E46 full-ladder observations and unreset arrival confirmation.

All exposed states use SI/SSB/J2000, epochs TDB seconds since J2000.  Historical
baseline certificates remain distinct from newly measured full observations.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from copy import deepcopy
import json
import math
from pathlib import Path
import re
import resource
import time
from typing import Any

from . import branch
from .continuation_recovery import durable_write as write, sync_directory, sync_tree
from .storage import files, trial_at
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e33 import native
from ..research_e33.admission import ArchiveAdmission
from ..research_e33.audit import _under
from ..research_e36.trial import CaseData, decode, digest
from ..research_e37 import verify
from ..research_e37.inputs import PROFILES, read, require
from ..research_e38 import evidence, flight as arrival
from ..research_e39.screen import conic
from ..research_e40.anchor import seam
from ..research_e40.branch import publish_arc, require_setup
from ..research_native_epoch import ignition_audit, ignition_workflow
from ..research_native_epoch.ignition_contract import trial_plan

METHOD = "verified-surrogate-full-hour-continuation-v1"
BASELINE_PATH = "docs/adr/experiments/0455-recovery-result/result.json"
BASELINE_SHA256 = "9d535f79a49d839a3c6b104439894320de53054c6c65190075182ea48b2bd151"


def _state_agrees(first: list[str], second: list[str]) -> bool:
    """Use the original exact-rational inclusive 7-state profile/seam gates."""
    a, b = decode(first, 7), decode(second, 7)
    return (_under(a[:3], b[:3], 10.0) and _under(a[3:6], b[3:6], 1e-4)
            and _under(a[6:], b[6:], 1e-6))


def paired_boundaries(first: list[CaseData], second: list[CaseData]) -> list[CaseData]:
    """Compare every ordinal without the legacy finite boundary-label list.

    Original native epoch equality, canonical SI state words and exact inclusive
    vector gates remain unchanged; no interpolation or epoch projection occurs.
    """
    require(type(first) is list and type(second) is list and bool(first)
            and len(first) == len(second), "E46 profile boundary count differs")
    checks: list[CaseData] = []
    previous: float | None = None
    for ordinal, (left, right) in enumerate(zip(first, second, strict=True)):
        require(type(left) is dict and type(right) is dict
                and set(left) == set(right) == {"epoch", "state"},
                "E46 profile boundary fields differ")
        at = left["epoch"]
        require(type(at) is dict and set(at) == {"actual", "scheduled"}
                and at == right["epoch"] and at["actual"] == at["scheduled"],
                "E46 common boundary native epoch differs")
        epoch, = decode([at["actual"]], 1)
        require(previous is None or previous < epoch, "E46 profile boundary epochs are not ordered")
        previous = epoch
        a, b = decode(left["state"], 7), decode(right["state"], 7)
        checks.append({"boundary_ordinal": ordinal, "epoch": deepcopy(at),
            **verify.differences(a, b), "mass_kg": abs(a[-1]-b[-1]),
            "pass": _state_agrees(left["state"], right["state"])})
    return checks


def baseline(repo: Path, bundle: CaseData) -> tuple[CaseData, dict[str, CaseData]]:
    """Authenticate the published H certificate and actual ignition operands.

    This reuses the already completed full cold audit, rather than pretending
    selected endpoint files are a new replay of every historical native arc.
    """
    path = repo / BASELINE_PATH
    require(not path.is_symlink() and file_sha256(path) == BASELINE_SHA256,
            "E46 published baseline changed")
    report = read(path)
    root = path.parent
    for name, item in report["files"].items():
        relative = Path(name)
        require(not relative.is_absolute() and ".." not in relative.parts,
                "E46 unsafe baseline member")
        current = root
        for component in relative.parts:
            current /= component
            require(not current.is_symlink(), "E46 symbolic baseline member")
        require(current.is_file() and current.stat().st_size == item["bytes"]
                and file_sha256(current) == item["sha256"], "E46 baseline member changed")
    forward_context = read(root/"run/base.json")
    audited = report["independent_cold_audit"]
    require(report["episode"] == "E45.4" and report["accepted_control_changes"] == 0
            and report["cold_audit_exit_code"] == 0 and report["cold_scientific_imports"] == 0
            and audited["artifact_valid"] is True and audited["complete"] is True
            and audited["outcome"] == "ignition-baseline-confirmed"
            and report["T2_T3_difference"]["passed"] is True,
            "E46 numerical baseline is not confirmed")
    result: dict[str, CaseData] = {}
    for role, profile in zip(("T2", "T3"), PROFILES, strict=True):
        item = read(root / f"run/{role}/indices/segment-00004397.json")
        endpoint, oracle = item["endpoint"], item["decision"]["reverse_oracle"]
        left = endpoint["sample"]
        old = bundle["archived_observations"][role]
        right = bundle["archived_rights"][role]["history"][-1]
        require(endpoint["complete"] is True and left["vehicle"] == endpoint["end"]
                and left["epoch"] == right["epoch"]
                and all(left[key] == right[key] for key in ("mars", "moon", "positions"))
                and encode(ignition_audit.seam(left["vehicle"], right["vehicle"]))
                == encode(oracle["residual"])
                and oracle["eligible"] is True and oracle["mass_pass"] is True
                and oracle["common_cutoff7_hex"] == old["cutoff"],
                "E46 saved ignition operands or coupled target differ")
        inherited = {key: deepcopy(value) for key, value in old.items()
                     if key not in {"raw_prefix_sha256", "raw_pair_sha256", "exact_context_sha256"}}
        result[f"baseline-{role}"] = inherited | {
            "role": role, "profile": profile, "status": "complete", "trial": bundle["trial"],
            "epoch": left["epoch"], "residual": seam(left["vehicle"], right["vehicle"]),
            "left_state_hex": left["vehicle"], "right_state_hex": right["vehicle"],
            "left_sample": left, "cutoff": old["cutoff"],
            "cutoff_reserve_kg": oracle["cutoff_reserve_kg"], "eligible": True,
            "mass_pass": True, "seam_pass": False, "attempted_arcs": 0,
            "left_boundaries": [], "historical_baseline": {
                "path": BASELINE_PATH, "sha256": BASELINE_SHA256,
                "role": role, "all_checkpoint_profile_agreement": "previously-cold-audited",
                "forward_context_sha256": digest(forward_context),
                "saved_reverse_context_sha256": digest(bundle["original_base"]),
                "fresh_native_arcs": 0,
            },
        }
    return report, result


def endpoint_decision(
    root: Path, view: CaseData, arc: CaseData, segment: CaseData,
    invocation: CaseData, bridge: CaseData, bundle: CaseData, base: CaseData,
    t2: CaseData | None, t2_burn_mass: str, *, proof: CaseData | None = None,
) -> CaseData:
    """Apply native/domain and checkpoint-profile gates before the next arc.

    Changed commands deliberately have no archived case30 parity or old right
    oracle.  Their actual reverse leg is admitted after the complete forward.
    """
    if proof is None:
        proof, _, _ = ignition_audit.endpoint(
            root, view, arc, segment, invocation, bridge, admitted_plan=bundle["plan"])
    paired = None if t2 is None else ignition_audit.compare(arc["end"], t2["end"])
    return {"index": segment["index"], "proof": proof, "prefix_match": None,
            "comparison": paired, "archived_reference_comparison": None,
            "reverse_oracle": None,
            "accepted": proof["qualified_for_next_dispatch"] is True
            and (paired is None or paired["passed"] is True)}


class FlightBoundary(ignition_workflow.NativeBoundary):
    """Use the shared engine, injecting only the prospectively admitted trial plan."""

    @staticmethod
    def evaluate(setup: Any, saved: CaseData, profile: str, directory: Path,
                 retain: Callable[[int, CaseData], None], *,
                 prefix_check: Callable[[CaseData], None] | None,
                 endpoint_check: Callable[[int, CaseData], None],
                 cancelled: Callable[[], None]) -> CaseData:
        from ..research_native_epoch.ignition_flight import evaluate_trial

        def checked(index: int, arc: CaseData) -> None:
            """Commit flat arc/capture/index names before any next dispatch."""
            primary: BaseException | None = None
            try:
                endpoint_check(index, arc)
            except BaseException as fault:
                primary = fault
                raise
            finally:
                try:
                    # The shared publisher already fsyncs each raw file. These
                    # three inventories are flat; no prior arc tree is scanned.
                    for folder in (directory, directory.parent/"epoch-capture",
                                   directory.parent/"indices", directory.parent):
                        sync_directory(folder)
                except BaseException as secondary:
                    if primary is None:
                        raise
                    primary.add_note(f"E46 secondary endpoint durability: {secondary!r}")

        return evaluate_trial(setup, saved, profile, directory, retain,
                              prefix_check=prefix_check, endpoint_check=checked,
                              cancelled=cancelled)


class FullObservations:
    """Append-only physical observations, with distinct H/baseline identities."""

    def __init__(self, root: Path, bundle: CaseData, base: CaseData,
                 archive: ArchiveAdmission, manifest: CaseData | None = None, *,
                 repo: Path, invocation: CaseData, bridge: CaseData,
                 baseline_rows: dict[str, CaseData], baseline_report: CaseData,
                 allow_incomplete_tail: bool = False) -> None:
        require(type(allow_incomplete_tail) is bool
                and (not allow_incomplete_tail or manifest is None),
                "E46 incomplete-tail inventory is read-only")
        self.root, self.bundle, self.base, self.archive = root, bundle, base, archive
        self.manifest, self.repo, self.invocation, self.bridge = manifest, repo, invocation, bridge
        self.baseline_rows, self.baseline_report = deepcopy(baseline_rows), deepcopy(baseline_report)
        self.cache: dict[str, str] = {}
        self.rows: dict[str, CaseData] = {}
        self._profile_reports: dict[str, CaseData] = {}
        self._left_pins: dict[str, dict[str, str]] = {}
        self._case_pins: dict[str, str] = {}
        self._incomplete_tail: set[str] = set()
        self._configuration_sha256 = self._configuration()
        folder = root / "observations"
        require(not any(path.is_symlink() for path in (folder, *folder.parents)),
                "E46 symbolic observation namespace")
        if manifest is not None:
            folder.mkdir(exist_ok=True)
            sync_directory(root)
        paths = sorted(folder.iterdir()) if folder.exists() else []
        require([path.name for path in paths] == [f"case-{i:08d}" for i in range(len(paths))],
                "E46 observation dispatch inventory is not canonical and contiguous")
        for path in paths:
            require(path.is_dir() and not path.is_symlink(), "E46 invalid observation path")
            case = path / "case.json"
            if allow_incomplete_tail and path == paths[-1] and not case.exists():
                require(not case.is_symlink(), "E46 symbolic incomplete observation identity")
                self._incomplete_tail.add(path.name)
                continue
            item = read(path / "case.json")
            require(item["key"] not in self.cache, "E46 duplicate observation identity")
            self.cache[item["key"]] = path.name

    def path(self, ref: str) -> Path:
        require(re.fullmatch(r"case-[0-9]{8,}", ref) is not None,
                "E46 invalid observation reference")
        return self.root / "observations" / ref

    def _cancelled(self) -> None:
        require(self._configuration() == self._configuration_sha256,
                "E46 observation context or authority changed after construction")
        if (self.root / "cancel.request").exists():
            raise KeyboardInterrupt("E46 cancellation before next physical dispatch")

    def _trial(self, raw: list[str]) -> Any:
        trial = trial_at(raw, self.bundle["anchor"], self.base)
        require(trial is not None, "E46 represented trial is inadmissible")
        return trial

    def _key(self, raw: list[str], role: str, frozen: list[str] | None) -> str:
        require(role in ("T2", "T3") and (role == "T2") == (frozen is None),
                "E46 target/profile policy differs")
        trial = self._trial(raw)
        return digest({"method": METHOD, "raw_hex": raw, "trial": trial.record(),
                       "profile": role, "frozen": frozen,
                       "context_sha256": digest(self.base),
                       "plan_sha256": digest(trial_plan(trial.record()))})

    def _bundle(self, trial: Any) -> CaseData:
        return self.bundle | {"trial": trial.record(), "plan": trial_plan(trial.record())}

    def _identity(self, bundle: CaseData, profile: str) -> CaseData:
        return ignition_audit.identity(self.invocation, self.base, bundle, profile) | {
            "stage": "E46.3", "method_id": bundle["plan"]["method_id"],
        }

    def _configuration(self) -> str:
        return digest({"base": self.base, "anchor": self.bundle["anchor"],
                       "invocation": self.invocation, "bridge": self.bridge})

    def _left_dependency(self, record: CaseData) -> str:
        """Bind only actual forward dependencies; old raw receipts stay untouched.

        Arrival direction and target anomaly do not enter the forward engine.
        Arrival duration does, through the ignition epoch. Continuous departure
        words remain exact: wrapped chart aliases are deliberately not reused.
        """
        require(self._configuration() == self._configuration_sha256,
                "E46 observation context or authority changed after construction")
        raw = record["raw_hex"]
        trial = self._trial(raw).record()
        plan = trial_plan(trial)
        return digest({"method": METHOD, "controls_hex": [raw[k] for k in (0, 1, 2, 5)],
            "epochs": trial["epochs"], "segments": plan["segments"], "role": record["role"],
            "profile": PROFILES[("T2", "T3").index(record["role"])],
            "context_sha256": digest(self.base), "invocation_sha256": digest(self.invocation),
            "terminal_bridge_sha256": digest(self.bridge)})

    def _left(self, ref: str) -> Path:
        """Resolve an exact earlier prefix without rewriting its trial identity."""
        folder = self.path(ref)
        reused = folder/"left-reuse.json"
        if not reused.exists():
            require(not reused.is_symlink() and (folder/"left").is_dir()
                    and not (folder/"left").is_symlink(), "E46 missing original forward evidence")
            left = folder/"left"
            if ref in self._left_pins:
                require(files(left) == self._left_pins[ref]
                        and file_sha256(folder/"case.json") == self._case_pins[ref],
                        "E46 original forward bytes or identity changed after audit")
            return left
        require(not reused.is_symlink() and not (folder/"left").exists(),
                "E46 ambiguous forward reuse")
        proof = read(reused)
        require(set(proof) == {"source", "dependency_sha256", "files"}, "E46 forward reuse fields differ")
        source = proof["source"]
        source_folder = self.path(source)
        require(int(source.split('-')[1]) < int(ref.split('-')[1])
                and not (source_folder/"left-reuse.json").exists(), "E46 forward reuse is not an earlier original")
        left = source_folder/"left"
        require(left.is_dir() and not left.is_symlink()
                and proof["dependency_sha256"] == self._left_dependency(read(folder/"case.json"))
                == self._left_dependency(read(source_folder/"case.json"))
                and proof["files"] == files(left), "E46 forward reuse dependency or bytes differ")
        if source in self._left_pins:
            require(files(left) == self._left_pins[source]
                    and file_sha256(source_folder/"case.json") == self._case_pins[source],
                    "E46 original forward bytes or identity changed after audit")
        return left

    def _reuse_left(self, ref: str) -> str | None:
        """Select only a complete authenticated original with identical dependencies."""
        record = read(self.path(ref)/"case.json")
        dependency = self._left_dependency(record)
        for source in sorted(self.cache.values()):
            if source == ref or (self.path(source)/"left-reuse.json").exists():
                continue
            old = read(self.path(source)/"case.json")
            if self._left_dependency(old) == dependency and self.row(source)["status"] == "complete":
                self._left(source)  # Enforce hashes captured at the original successful audit.
                return source
        return None

    def _reference(self, raw: list[str], frozen: list[str]) -> list[CaseData]:
        ref = self.cache.get(self._key(raw, "T2", None))
        require(ref is not None, "E46 T3 lacks an actual same-trial T2")
        row = self.row(ref)
        require(row["status"] == "complete" and row["cutoff"] == frozen,
                "E46 T3 common cutoff does not bind actual T2")
        return read(self._left(ref) / "index.json")["entries"]

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        require(self.manifest is not None, "E46 cold auditor cannot dispatch")
        self._cancelled()
        key = self._key(raw, role, frozen)
        if key in self.cache:
            ref = self.cache[key]
            self.checked(ref, raw, role, frozen)
            return ref
        trial = self._trial(raw)
        bundle = self._bundle(trial)
        # All clock/domain checks precede any environment or propagation work.
        reference = None if role == "T2" else self._reference(raw, frozen or [])
        ref = f"case-{len(self.cache):08d}"
        folder = self.path(ref)
        folder.mkdir()
        sync_directory(folder.parent)
        write(folder / "case.json", {"key": key, "raw_hex": raw, "role": role,
            "trial": trial.record(), "frozen": frozen, "method": METHOD,
            "plan_sha256": digest(bundle["plan"]), "context_sha256": digest(self.base)})
        self.cache[key] = ref
        start, cpu = time.monotonic(), time.process_time()
        primary: BaseException | None = None
        try:
            source = self._reuse_left(ref)
            if source is None:
                setup = native.prepare(self.archive, self.manifest)
                require_setup(setup, self.base)
                self._cancelled()
                left = folder / "left"
                left.mkdir()
                sync_directory(folder)
                write(left / "base.json", self.base)
                profile = PROFILES[("T2", "T3").index(role)]
                collected = ignition_workflow.collect_trial_profile(
                    left, self.root, bundle, self.base, setup, FlightBoundary(),
                    self._identity(bundle, profile), self.bridge, reference,
                    decision_policy=endpoint_decision)
            else:
                left = self._left(source)
                write(folder/"left-reuse.json", {"source": source,
                    "dependency_sha256": self._left_dependency(read(folder/"case.json")),
                    "files": files(left)})
                collected = {"complete": True}
                self._reused_profile_reference(ref, reference)
            if collected["complete"]:
                sample = read(left / "index.json")["entries"][-1]["endpoint"]["sample"]
                context = branch.right_plan(trial, self.base, sample, role=role, frozen_target=frozen)
                self._cancelled()
                setup = native.prepare(self.archive, self.manifest)
                require_setup(setup, self.base)
                self._cancelled()
                right = folder / "right"
                right.mkdir()
                sync_directory(folder)
                publish_arc(right / "arc.json.gz", arrival.evaluate(
                    setup, context, role, "reverse", context["cutoff"], right))
            row = self._audit_fresh(ref)
            sync_tree(folder)
            write(folder / "observation.json", row)
            self.rows[ref] = deepcopy(row)
            return ref
        except BaseException as fault:
            primary = fault
            raise
        finally:
            try:
                write(folder / "resources.json", {"elapsed_s": time.monotonic() - start,
                    "cpu_s": time.process_time() - cpu,
                    "maximum_resident_set_size": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    "ephemeris_query_count": None, "ephemeris_query_count_status": "unavailable"})
            except BaseException as secondary:
                if primary is None:
                    raise
                primary.add_note(f"E46 secondary resource publication: {type(secondary).__name__}: {secondary}")

    def _reused_profile_reference(self, ref: str, reference: list[CaseData] | None) -> None:
        """Recheck every reused T3 checkpoint against this actual same-trial T2."""
        if reference is None:
            return
        entries = read(self._left(ref)/"index.json")["entries"]
        require(len(entries) == len(reference) and all(
            a["endpoint"]["native_epochs"] == b["endpoint"]["native_epochs"]
            and a["endpoint"]["complete"] is True
            and b["endpoint"]["complete"] is True
            and _state_agrees(a["endpoint"]["end"], b["endpoint"]["end"])
            for a, b in zip(entries, reference, strict=True)),
            "E46 reused T3 checkpoint differs from actual T2")

    def _audit_fresh(self, ref: str) -> CaseData:
        folder = self.path(ref)
        record = read(folder / "case.json")
        raw, role, frozen = record["raw_hex"], record["role"], record["frozen"]
        trial = self._trial(raw)
        bundle = self._bundle(trial)
        require(record == {"key": self._key(raw, role, frozen), "raw_hex": raw, "role": role,
            "trial": trial.record(), "frozen": frozen, "method": METHOD,
            "plan_sha256": digest(bundle["plan"]), "context_sha256": digest(self.base)},
            "E46 observation identity changed")
        reference = None if role == "T2" else self._reference(raw, frozen)
        profile = PROFILES[("T2", "T3").index(role)]
        left_folder = self._left(ref)
        reused = folder/"left-reuse.json"
        source = None
        if reused.exists():
            source = read(reused)["source"]
            original = self.row(source)  # Audit original receipts under their original trial/plan.
            require(original["status"] == "complete", "E46 reused original was not complete")
            checked = deepcopy(original["native_audit"])
            self._reused_profile_reference(ref, reference)
        else:
            # The strict auditor compares persisted JSON. Keep the live tuple
            # manifest unchanged for native preparation/resource admission.
            checked = ignition_audit.audit_trial_profile(
                left_folder, bundle, json.loads(encode(self.base)), self._identity(bundle, profile),
                self.bridge, reference, decision_policy=endpoint_decision)
        self._profile_reports[ref] = checked
        if source is None:
            self._left_pins[ref] = files(left_folder)
            self._case_pins[ref] = file_sha256(folder/"case.json")
        entries = read(left_folder / "index.json")["entries"]
        initial = [*self.base["seed"]["initial_state_si_hex"], self.base["seed"]["initial_mass_kg_hex"]]
        boundaries = [{"epoch": {"actual": trial.epochs[0].hex(), "scheduled": trial.epochs[0].hex()},
                       "state": initial}]
        boundaries.extend({"epoch": e["endpoint"]["native_epochs"][-1],
                           "state": e["endpoint"]["end"]}
                          for e in entries if e["endpoint"]["complete"])
        common = {"role": role, "profile": profile, "trial": trial.record(),
            "resource_sha256": branch._resource(self.base), "engine_sha256": branch._engine(self.base),
            "exact_context_sha256": digest(self.base), "method": METHOD,
            "frozen_cutoff_hex": deepcopy(frozen), "left_boundaries": boundaries, "attempted_arcs": checked["attempted_arcs"] if source is None else 0,
            "reused_native_arcs": 0 if source is None else checked["attempted_arcs"],
            "forward_source": source,
            "native_audit": checked}
        allowed = {"case.json", "left", "left-reuse.json", "right", "observation.json", "resources.json"}
        actual_names = {p.name for p in folder.iterdir()}
        require(actual_names <= allowed, "E46 unaccounted observation files")
        if not checked["complete"]:
            require(not (folder / "right").exists(), "E46 reverse dispatched after forward refusal")
            return common | {"status": "blocked", "error": checked["first_error"]}
        require(checked["artifact_valid"] and checked["capture_complete"], "E46 incomplete native custody")
        left = entries[-1]["endpoint"]["sample"]
        context = branch.right_plan(trial, self.base, left, role=role, frozen_target=frozen)
        right_dir = folder / "right"
        arc = evidence.compressed(right_dir / "arc.json.gz")
        reverse = evidence.check_leg(arc, context, role, "reverse", context["cutoff"],
                                     right_dir / "tnw-refusal.json")
        require({p.name for p in right_dir.iterdir()} == (
            {"arc.json.gz", "tnw-refusal.json"} if reverse["status"] == "tnw-refused"
            else {"arc.json.gz"}), "E46 unaccounted reverse evidence")
        common["attempted_arcs"] += int(reverse["attempted"])
        if reverse["status"] != "complete":
            return common | {"status": reverse["status"], "error": reverse["error"], "cutoff": context["cutoff"]}
        right = arc["history"][-1]
        require(all(right[k] == left[k] for k in ("epoch", "mars", "moon", "positions")),
                "E46 forward/reverse epoch or ephemeris words differ")
        geometry = reverse["geometry"] | conic(reverse["geometry"],
            self.base["seed"]["goal"]["gm_m3_s2"], self.archive.candidate.arrival_v_infinity_m_s)
        eligible = (geometry["local_approach"] == "incoming-positive-energy"
            and geometry["eccentricity"] > 1 and geometry["incoming_vinf_m_s"] is not None
            and evidence.tangent(list(trial.record()["controls_hex"])) < 0)
        return common | {"status": "complete", "error": None,
            "epoch": left["epoch"], "left_sample": left,
            "residual": seam(left["vehicle"], right["vehicle"]),
            "left_state_hex": left["vehicle"], "right_state_hex": right["vehicle"],
            "cutoff": context["cutoff"], "geometry": geometry, "eligible": eligible,
            "cutoff_reserve_kg": float.fromhex(context["cutoff"][-1])
                - float.fromhex(self.base["seed"]["dry_mass_kg_hex"]),
            "mass_pass": evidence.compare(left["vehicle"], right["vehicle"])["mass_kg"] <= 1e-6,
            "seam_pass": evidence.compare(left["vehicle"], right["vehicle"])["pass"]}

    def row(self, ref: str) -> CaseData:
        if ref in self.baseline_rows:
            return deepcopy(self.baseline_rows[ref])
        if ref not in self.rows:
            actual = self._audit_fresh(ref)
            require(encode(actual) == encode(read(self.path(ref) / "observation.json")),
                    "E46 saved observation differs from actual evidence")
            self.rows[ref] = actual
        return deepcopy(self.rows[ref])

    def checked(self, ref: str, raw: list[str], role: str,
                frozen: list[str] | None = None) -> CaseData:
        require(role in ("T2", "T3") and (role == "T2") == (frozen is None),
                "E46 target/profile policy differs")
        row = self.row(ref)
        require(row["role"] == role and row["profile"] == PROFILES[("T2", "T3").index(role)]
                and row["trial"] == self._trial(raw).record(),
                "E46 observation reference does not bind exact trial and mass")
        if ref not in self.baseline_rows:
            record = read(self.path(ref) / "case.json")
            require(record["raw_hex"] == raw, "E46 continuous chart words differ")
            require(record["role"] == role and record["frozen"] == frozen
                    and record["key"] == self._key(raw, role, frozen)
                    and row["frozen_cutoff_hex"] == frozen,
                    "E46 observation reference does not bind declared profile and target")
        else:
            require(raw == self.bundle["center_hex"], "E46 baseline chart differs")
        # A refused forward has no independently constructed actual cutoff.
        # Its declaration still binds the exact T2 target without inventing one.
        if role == "T3" and "cutoff" in row:
            require(row["cutoff"] == frozen, "E46 observation common mass differs")
        return row

    def profiles(self, t2: str, t3: str) -> CaseData:
        first, second = self.row(t2), self.row(t3)
        require((first["role"], second["role"]) == ("T2", "T3")
                and (first["profile"], second["profile"]) == PROFILES
                and first["trial"] == second["trial"], "E46 paired trial/profile differs")
        historical = (t2, t3) == ("baseline-T2", "baseline-T3")
        if not historical:
            require(t2 not in self.baseline_rows and t3 not in self.baseline_rows,
                    "E46 cannot pair historical and fresh observations")
            a, b = read(self.path(t2)/"case.json"), read(self.path(t3)/"case.json")
            require(a["raw_hex"] == b["raw_hex"], "E46 profile pair continuous chart differs")
            require(a["role"] == "T2" and a["frozen"] is None and b["role"] == "T3"
                    and first["frozen_cutoff_hex"] is None
                    and b["frozen"] == second["frozen_cutoff_hex"] == first.get("cutoff")
                    and first["status"] == "complete", "E46 paired trial/common mass differs")
        if first["status"] != "complete" or second["status"] != "complete":
            require(not historical, "E46 incomplete historical profile certificate")
            return {"admitted": False, "pass": False, "profile_anchor": None,
                    "boundaries": [], "reason": "incomplete-profile-pair",
                    "profiles": {"T2": {"status": first["status"], "error": first.get("error")},
                                 "T3": {"status": second["status"], "error": second.get("error")}}}
        require(first["cutoff"] == second["cutoff"], "E46 paired trial/common mass differs")
        left = seam(first["left_state_hex"], second["left_state_hex"])
        right = seam(first["right_state_hex"], second["right_state_hex"])
        anchor = {"states": {"T2": first, "T3": second},
                  "left_profile_spread": left, "right_profile_spread": right}
        if historical:
            certificate = self.baseline_report["independent_cold_audit"]
            require(certificate["artifact_valid"] is True and certificate["complete"] is True
                    and certificate["outcome"] == "ignition-baseline-confirmed"
                    and self.baseline_report["T2_T3_difference"]["passed"] is True
                    and _state_agrees(first["left_state_hex"], second["left_state_hex"])
                    and _state_agrees(first["right_state_hex"], second["right_state_hex"]),
                    "E46 historical baseline profile certificate differs")
            return {"admitted": True, "pass": True, "profile_anchor": anchor,
                    "baseline_certificate": {"path": BASELINE_PATH, "sha256": BASELINE_SHA256}}
        checks = paired_boundaries(first["left_boundaries"], second["left_boundaries"])
        passed = all(check["pass"] for check in checks) and (
            _state_agrees(first["left_state_hex"], second["left_state_hex"])
            and _state_agrees(first["right_state_hex"], second["right_state_hex"]))
        return {"admitted": passed, "pass": passed, "profile_anchor": anchor, "boundaries": checks}

    def references(self) -> set[str]:
        return set(self.cache.values()) | set(self.baseline_rows) | self._incomplete_tail

    def evidence(self, refs: Iterable[str]) -> dict[str, str]:
        result: dict[str, str] = {}
        for ref in sorted(set(refs)):
            self.row(ref)
            if ref in self.baseline_rows:
                result[BASELINE_PATH] = BASELINE_SHA256
            else:
                result.update({f"observations/{ref}/{name}": pin
                    for name, pin in files(self.path(ref)).items()})
        return result

    def new_pair_native_arcs(self, refs: Iterable[str]) -> int:
        return sum(self.row(ref)["attempted_arcs"] for ref in set(refs) if ref not in self.baseline_rows)

    def confirm(self, t2: str, t3: str) -> None:
        require(self.manifest is not None, "E46 cold auditor cannot dispatch arrival")
        profile = self.profiles(t2, t3)
        require(profile["admitted"] is True, "E46 arrival needs the admitted full profile pair")
        for role, ref in (("T2", t2), ("T3", t3)):
            row = self.row(ref)
            reserve = row.get("cutoff_reserve_kg")
            require(row["role"] == role and row["status"] == "complete"
                    and row.get("historical_baseline") is None and row.get("eligible") is True
                    and type(reserve) in (int, float) and math.isfinite(reserve) and reserve > 0
                    and _state_agrees(row["left_state_hex"], row["right_state_hex"]),
                    "E46 arrival needs eligible closed actual full-forward seams")
        destination = self.root / "confirmation"
        destination.mkdir()
        sync_directory(self.root)
        cutoff = self.row(t2)["cutoff"]
        for role, ref in (("T2", t2), ("T3", t3)):
            row = self.row(ref)
            require(row["status"] == "complete" and row.get("historical_baseline") is None,
                    "E46 confirmation needs actual accepted full forward prefix")
            folder = destination / role
            folder.mkdir()
            sync_directory(destination)
            trial = self._trial(read(self.path(ref) / "case.json")["raw_hex"])
            left = row["left_sample"]
            context = branch._confirmation_plan(trial, self.base, left, role, cutoff)
            write(folder / "reuse.json", {"ref": ref, "prefix": files(self._left(ref)),
                "entry": left["vehicle"], "cutoff": context["cutoff"], "context_sha256": digest(self.base)})
            self._cancelled()
            setup = native.prepare(self.archive, self.manifest)
            require_setup(setup, self.base)
            self._cancelled()
            publish_arc(folder / "arc.json.gz", arrival.evaluate(
                setup, context, role, "forward", left["vehicle"], folder))
            verdict = self._confirm_one(ref, folder, role, cutoff)
            write(folder / "verdict.json", verdict)
            if verdict["status"] != "complete":
                break

    def _confirm_one(self, ref: str, folder: Path, role: str, cutoff: list[str]) -> CaseData:
        row = self.row(ref)
        trial = self._trial(read(self.path(ref) / "case.json")["raw_hex"])
        left = row["left_sample"]
        context = branch._confirmation_plan(trial, self.base, left, role, cutoff)
        require(read(folder / "reuse.json") == {"ref": ref, "prefix": files(self._left(ref)),
            "entry": left["vehicle"], "cutoff": context["cutoff"], "context_sha256": digest(self.base)},
            "E46 confirmation prefix or actual entry was replaced")
        arc = evidence.compressed(folder / "arc.json.gz")
        checked = evidence.check_leg(arc, context, role, "forward", left["vehicle"], folder / "tnw-refusal.json")
        if arc["history"]:
            require(all(arc["history"][0][key] == left[key]
                for key in ("epoch", "vehicle", "mars", "moon", "positions")),
                "E46 arrival does not continue actual full forward state")
        require({p.name for p in folder.iterdir()} - {"verdict.json"} == {
            "arc.json.gz", "reuse.json"} | ({"tnw-refusal.json"} if checked["status"] == "tnw-refused" else set()),
            "E46 unaccounted arrival files")
        end = arc["history"][-1] if checked["status"] == "complete" else None
        closure = None if end is None else branch._terminal_closure(end["vehicle"], cutoff)
        return {"role": role, "profile": PROFILES[("T2", "T3").index(role)],
            "status": checked["status"], "error": checked["error"], "endpoint": end,
            "closure": closure, "confirmed": closure is not None and closure["pass"],
            "attempted_arcs": int(checked["attempted"]), "reused_native_arcs": row["native_audit"]["attempted_arcs"]}

    def confirmation(self, t2: str, t3: str) -> CaseData:
        cutoff = self.row(t2)["cutoff"]
        results: dict[str, CaseData] = {}
        boundaries: dict[str, list[CaseData]] = {}
        for role, ref in (("T2", t2), ("T3", t3)):
            folder = self.root / "confirmation" / role
            checked = self._confirm_one(ref, folder, role, cutoff)
            require(encode(checked) == encode(read(folder / "verdict.json")), "E46 arrival verdict differs")
            results[role] = checked
            boundaries[role] = list(self.row(ref)["left_boundaries"])
            if checked["endpoint"] is not None:
                end = checked["endpoint"]
                boundaries[role].append({"epoch": {"actual": end["epoch"], "scheduled": end["epoch"]},
                                         "state": end["vehicle"]})
            if checked["status"] != "complete":
                break
        require({p.name for p in (self.root / "confirmation").iterdir()} == set(results),
                "E46 arrival dispatch after first refusal")
        complete_pair = len(results) == 2 and all(r["status"] == "complete" for r in results.values())
        pairs = paired_boundaries(boundaries["T2"], boundaries["T3"]) if complete_pair else []
        passed = len(results) == 2 and all(r["confirmed"] for r in results.values()) and all(
            check["pass"] for check in pairs) and len(pairs) == len(boundaries["T2"]) == len(boundaries["T3"])
        return {"confirmed": passed, "pass": passed, "profiles": results, "boundaries": pairs,
                "attempted_arcs": sum(r["attempted_arcs"] for r in results.values()),
                "reused_native_arcs": sum(r["reused_native_arcs"] for r in results.values())}
