"""Append-only observations binding the E41 controller to shared native engines."""

from __future__ import annotations

from collections.abc import Iterable
import re
from pathlib import Path
import shutil
from typing import Protocol

from . import branch
from ..research_e31.tnw_refusal_contract import encode, file_sha256
from ..research_e33.admission import ArchiveAdmission
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read
from ..research_e38.__main__ import write
from ..research_e40.anchor import need
from ..research_e40.branch import Trial, make_trial
from ..research_e40.response import Probe


def files(root: Path, *, except_names: tuple[str, ...] = ()) -> dict[str, str]:
    """Hash regular evidence files without accepting symbolic links."""
    need(root.is_dir() and not root.is_symlink(), "invalid evidence root")
    result = {}
    for path in sorted(root.rglob("*")):
        need(not path.is_symlink(), "symbolic evidence path")
        if path.is_file() and str(path.relative_to(root)) not in except_names:
            result[str(path.relative_to(root))] = file_sha256(path)
    return result


def trial_at(raw: list[str], anchor: CaseData, base: CaseData) -> Trial | None:
    """Normalize only at the physical boundary, keeping the continuous chart separate."""
    return make_trial(
        Probe("absolute", (0.0,) * 7), anchor | {"controls_and_phase_hex": raw}, base
    )


class Observations(Protocol):
    """Inject the evaluator/data boundary for manufactured end-to-end checks."""

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str: ...
    def checked(self, ref: str, raw: list[str], role: str, frozen: list[str] | None = None) -> CaseData: ...
    def row(self, ref: str) -> CaseData: ...
    def evidence(self, refs: Iterable[str]) -> dict[str, str]: ...
    def profiles(self, t2: str, t3: str) -> CaseData: ...
    def confirm(self, t2: str, t3: str) -> None: ...
    def confirmation(self, t2: str, t3: str) -> CaseData: ...
    def references(self) -> set[str]: ...
    def new_pair_native_arcs(self, refs: Iterable[str]) -> int: ...


class NativeObservations:
    """Retain each unique physical trial once and audit original native words."""

    def __init__(
        self,
        root: Path,
        bundle: CaseData,
        base: CaseData,
        archive: ArchiveAdmission,
        manifest: CaseData | None = None,
    ) -> None:
        self.root, self.bundle, self.base = root, bundle, base
        self.archive, self.manifest = archive, manifest
        self.anchor = bundle["anchor"]
        self.cache: dict[str, str] = {}
        self.rows: dict[str, CaseData] = {}
        cases = root / "observations"
        need(not cases.is_symlink(), "symbolic observations root")
        if manifest is not None:
            cases.mkdir(exist_ok=True)
        for path in sorted(cases.iterdir()) if cases.exists() else ():
            need(path.is_dir() and not path.is_symlink(), "invalid observation directory")
            record = read(path / "case.json")
            need(record["key"] not in self.cache, "duplicate physical observation")
            self.cache[record["key"]] = path.name

    @staticmethod
    def key(trial: Trial, role: str, frozen: list[str] | None) -> str:
        need(role in ("T2", "T3"), "unknown profile role")
        need((role == "T2") == (frozen is None), "profile target policy differs")
        return digest({"trial": trial.record(), "role": role, "frozen": frozen})

    def path(self, ref: str) -> Path:
        need(re.fullmatch(r"case-[0-9]{8,}", ref) is not None, "invalid observation reference")
        path = self.root / "observations" / ref
        need(not path.is_symlink(), "symbolic observation")
        return path

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        need(self.manifest is not None, "read-only auditor cannot dispatch a trial")
        if (self.root / "cancel.request").exists():
            raise KeyboardInterrupt("E41 cancellation before observation dispatch")
        trial = trial_at(raw, self.anchor, self.base)
        need(trial is not None, "inadmissible represented trial")
        if trial is None:
            raise AssertionError("unreachable")
        key = self.key(trial, role, frozen)
        if key in self.cache:
            ref = self.cache[key]
            self.checked(ref, raw, role, frozen)
            return ref
        ref = f"case-{len(self.cache):08d}"
        path = self.path(ref)
        path.mkdir()
        original = self.bundle["trial"]
        reused = role == "T2" and trial.record() == original
        context = self.bundle["original_base"] if reused else self.base
        write(path / "case.json", {
            "key": key, "role": role, "trial": trial.record(), "frozen": frozen,
            "raw_hex": raw, "context_sha256": digest(context),
            "reuse": self.bundle["source_receipts"] if reused else None,
        })
        write(path / "context.json", context)
        pair = path / "pair"
        if reused:
            shutil.copytree(Path(self.bundle["retained_t2_path"]), pair)
        else:
            pair.mkdir()
            write(pair / "trial.json", trial.record())
            branch.fly(trial, context, self.archive, self.manifest, pair,
                       role=role, frozen_cutoff=frozen,
                       cancelled=lambda: (self.root / "cancel.request").exists())
        row = branch.audit_pair(trial, context, pair,
                                self.archive.candidate.arrival_v_infinity_m_s,
                                role=role, frozen_target=frozen)
        write(path / "observation.json", row)
        self.cache[key] = ref
        self.rows[ref] = row
        return ref

    def row(self, ref: str) -> CaseData:
        if ref in self.rows:
            return self.rows[ref]
        path = self.path(ref)
        record, context = read(path / "case.json"), read(path / "context.json")
        need(digest(context) == record["context_sha256"], "observation context differs")
        need(encode(context) in (encode(self.base), encode(self.bundle["original_base"])),
             "unadmitted observation context")
        trial = trial_at(record["raw_hex"], self.anchor, context)
        need(trial is not None and trial.record() == record["trial"], "observation trial differs")
        if trial is None:
            raise AssertionError("unreachable")
        need(record["key"] == self.key(trial, record["role"], record["frozen"]),
             "physical cache key differs")
        if record["reuse"] is not None:
            need(record["role"] == "T2" and record["trial"] == self.bundle["trial"]
                 and record["reuse"] == self.bundle["source_receipts"]
                 and encode(context) == encode(self.bundle["original_base"]), "unadmitted archive reuse")
            source = Path(self.bundle["retained_t2_path"])
            need(files(path / "pair") == files(source), "reused native bytes differ")
        else:
            need(encode(context) == encode(self.base), "fresh trial uses archival context")
        actual = branch.audit_pair(trial, context, path / "pair",
                                   self.archive.candidate.arrival_v_infinity_m_s,
                                   role=record["role"], frozen_target=record["frozen"])
        need(encode(actual) == encode(read(path / "observation.json")), "observation summary differs")
        need({p.name for p in path.iterdir()} == {"case.json", "context.json", "pair", "observation.json"},
             "unaccounted observation files")
        self.rows[ref] = actual
        return actual

    def checked(self, ref: str, raw: list[str], role: str,
                frozen: list[str] | None = None) -> CaseData:
        trial = trial_at(raw, self.anchor, self.base)
        record = read(self.path(ref) / "case.json")
        need(trial is not None and record["trial"] == trial.record()
             and record["role"] == role and record["frozen"] == frozen,
             "trial reference does not bind selected controls and target")
        return self.row(ref)

    def evidence(self, refs: Iterable[str]) -> dict[str, str]:
        result = {}
        for ref in sorted(set(refs)):
            self.row(ref)
            result.update({f"observations/{ref}/{name}": pin
                           for name, pin in files(self.path(ref)).items()})
        return result

    def references(self) -> set[str]:
        """Return every retained physical observation, including otherwise unreferenced work."""
        return set(self.cache.values())

    def new_pair_native_arcs(self, refs: Iterable[str]) -> int:
        """Count new attempted arcs without counting the authenticated E40 prefix."""
        return sum(self.row(ref)["attempted_arcs"] for ref in set(refs)
                   if read(self.path(ref) / "case.json")["reuse"] is None)

    def profiles(self, t2: str, t3: str) -> CaseData:
        return branch.compare_profiles(self.row(t2), self.row(t3))

    def confirm(self, t2: str, t3: str) -> None:
        need(self.manifest is not None, "read-only auditor cannot confirm")
        destination = self.root / "confirmation"
        destination.mkdir()
        cutoff = self.row(t2)["cutoff"]
        for role, ref in (("T2", t2), ("T3", t3)):
            if (self.root / "cancel.request").exists():
                raise KeyboardInterrupt("E41 cancellation before confirmation dispatch")
            record = read(self.path(ref) / "case.json")
            trial = trial_at(record["raw_hex"], self.anchor, self.base)
            need(trial is not None, "confirmation trial inadmissible")
            if trial is None:
                raise AssertionError("unreachable")
            folder = destination / role
            folder.mkdir()
            branch.confirm_forward(trial, self.base, self.archive, self.manifest,
                                   self.path(ref) / "pair", folder, role=role,
                                   frozen_target=cutoff,
                                   prefix_base=read(self.path(ref) / "context.json"),
                                   cancelled=lambda: (self.root / "cancel.request").exists())
            verdict = branch.audit_confirmation(trial, self.base, self.path(ref) / "pair", folder,
                                                role=role, frozen_target=cutoff,
                                                prefix_base=read(self.path(ref) / "context.json"))
            write(folder / "verdict.json", verdict)
            if verdict["status"] != "complete":
                break

    def confirmation(self, t2: str, t3: str) -> CaseData:
        destination = self.root / "confirmation"
        cutoff = self.row(t2)["cutoff"]
        rows = {}
        for role, ref in (("T2", t2), ("T3", t3)):
            folder = destination / role
            record = read(self.path(ref) / "case.json")
            trial = trial_at(record["raw_hex"], self.anchor, self.base)
            need(trial is not None, "confirmation trial inadmissible")
            if trial is None:
                raise AssertionError("unreachable")
            row = branch.audit_confirmation(trial, self.base, self.path(ref) / "pair", folder,
                                            role=role, frozen_target=cutoff,
                                            prefix_base=read(self.path(ref) / "context.json"))
            need(encode(row) == encode(read(folder / "verdict.json")), "confirmation verdict differs")
            rows[role] = row
            if row["status"] != "complete":
                break
        need({p.name for p in destination.iterdir()} == set(rows), "unexpected confirmation dispatch")
        return branch.compare_confirmations(rows["T2"], rows.get("T3"))
