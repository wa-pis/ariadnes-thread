"""Reuse a checked E46 pair under its original SI/SSB/J2000/TDB identity.

Only baseline observations and a measured model cross the episode boundary.
New arcs use FullObservations; consumed rights and native checkpoints do not.
"""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from pathlib import Path

from . import model, parent_check
from ..research_e31.tnw_refusal_contract import encode, file_sha256, is_sha256
from ..research_e33.admission import ArchiveAdmission
from ..research_e36.trial import CaseData, digest
from ..research_e37.inputs import read, require
from ..research_e41 import numerics as n
from ..research_e41.continuation_store import FullObservations

SCHEMA = "ariadna-e47-parent-seed-review-v1"
E47_INPUT = "ariadna-e47-authenticated-parent-input-v1"
E47_CHECK = parent_check.SCHEMA
ALIASES = ("baseline-T2", "baseline-T3")


def _project(value: CaseData) -> CaseData:
    result = deepcopy(value)
    result.pop("left_boundaries", None)
    return result


def _model_projection(value: CaseData) -> CaseData:
    result = deepcopy(value)
    # Scoped references hash the complete operands, including raw provenance.
    if result.get("kind") in ("coordinate-observed", "coordinate-invalidated"):
        return result
    for provenance in (result.get("provenance", {}), result.get("inputs", {}).get("provenance", {})):
        provenance.pop("evidence", None)
    return result


def _pinned(path: Path, pin: str) -> CaseData:
    require(is_sha256(pin) and path.is_file()
            and not any(part.is_symlink() for part in (path, *path.parents))
            and file_sha256(path) == pin, "E47 seed input digest or custody differs")
    return read(path)


def _source_compatibility(old: CaseData, new: CaseData, *, e47_parent: bool = False) -> CaseData:
    require(type(old) is dict and type(new) is dict and bool(old)
            and set(old) <= set(new)
            and all(type(path) is str and is_sha256(pin)
                    for inventory in (old, new) for path, pin in inventory.items()),
            "E47 parent source inventory differs")
    changed = {path: {"old": pin, "new": new[path]}
               for path, pin in old.items() if new[path] != pin}
    added = {path: pin for path, pin in new.items() if path not in old}
    require(all(path == "src/space_nav/research_e41/continuation.py"
                or (e47_parent and path.startswith("src/space_nav/research_e47/")
                    and path.endswith(".py") and ".." not in Path(path).parts)
                for path in changed)
            and all(path.startswith("src/space_nav/research_e47/")
                    and path.endswith(".py") and ".." not in Path(path).parts for path in added),
            "E47 undeclared physical source change")
    return {"old_sources_sha256": digest(old), "new_sources_sha256": digest(new),
            "changed": changed, "added": added}


def physical_path(parent: FullObservations, ref: str) -> Path:
    """Resolve an original observation without importing its native cache."""
    if isinstance(parent, SeededObservations) and ref in parent.parent_refs:
        return physical_path(parent.parent, parent.parent_refs[ref])
    return parent.path(ref)


def _checked_e47_parent(parent: FullObservations, prefix: CaseData, seed: CaseData) -> CaseData:
    """Authenticate real old cold stdout, full tree/runtime/Q and parent bytes."""
    declaration = seed["provenance"]["parent_check"]
    require(set(declaration) == {"path", "sha256"}
            and Path(declaration["path"]).is_absolute(), "E47 parent check descriptor differs")
    check = parent_check.load(declaration)
    parent_check.validate(check, parent=parent.root, prefix=prefix)
    require(encode(parent_check.read(parent.root / "base.json")) == encode(parent.base)
            and encode(parent_check.read(parent.root / "request.json")) == encode(parent.invocation),
            "E47 parent store differs from old checked context")
    return check


def _physical_context(base: CaseData, qualification_sha256: str) -> CaseData:
    """Admit only recomputed source/qualification metadata in native receipts."""
    manifest, seed = base["manifest"], base["seed"]
    resources = seed["resources"]
    require(is_sha256(qualification_sha256)
            and manifest["qualification_sha256"] == resources["qualification_sha256"] == qualification_sha256
            and resources["source_sha256"] == digest(manifest["sources"])
            and resources["runtime_sha256"] == digest(manifest["runtime"])
            and resources["force_resources_sha256"] == digest(manifest["forces"])
            and seed["resources_sha256"] == digest(resources),
            "E47 source, qualification or resource fingerprint differs")
    return {"context": {k: v for k, v in base.items() if k not in {"manifest", "seed"}},
            "seed": {k: v for k, v in seed.items() if k not in {"resources", "resources_sha256"}},
            "resources": {k: v for k, v in resources.items()
                          if k not in {"source_sha256", "qualification_sha256"}},
            "manifest": {k: v for k, v in manifest.items()
                         if k not in {"head", "sources", "qualification_sha256"}}}


def review_inputs(parent: FullObservations, prefix: CaseData, seed: CaseData,
                  base: CaseData, invocation: CaseData, bridge: CaseData) -> CaseData:
    """Describe exact compatibility for a separately bound new qualification.

    The parent retains its historical base, request and bridge. This descriptive
    review neither prepares a native runtime nor consumes any claim.
    """
    require(isinstance(parent, FullObservations) and parent.manifest is None,
            "E47 parent must be a read-only original observation store")
    e47_parent = prefix.get("schema") == "ariadna-e47-progress-v1"
    require(prefix.get("schema") in {"ariadna-e46-progress-v1", "ariadna-e47-progress-v1"}
            and prefix.get("prefix_valid") is True and prefix.get("complete") is False
            and prefix.get("resume_authorized") is False
            and prefix.get("last_state_sha256") == digest(prefix["last_state"]),
            "E47 requires the checked interrupted prefix, not resume authority")
    state, center = prefix["last_state"], seed["center_hex"]
    require(state["center_hex"] == center == seed["domain"]["center_hex"]
            and seed["schema"] == (E47_INPUT if e47_parent
                                    else "ariadna-e47-authenticated-observed-e46-input-v1")
            and _model_projection(state["model"]) == seed["model"]
            and seed["model"]["kind"] in (("observed", "surrogate", "coordinate-observed",
                "coordinate-invalidated") if e47_parent else ("observed",)),
            "E47 seed is not the prefix's accepted center/model")
    checked = None
    if e47_parent:
        model.audit(seed["model"])
        require(seed["radius_hex"] == state["radius_hex"]
                and n.decode([seed["radius_hex"]], 1)[0] > 0.0,
                "E47 seed changes the checked radius or unresolved model state")
        checked = _checked_e47_parent(parent, prefix, seed)
    require(encode(_physical_context(parent.base, parent.invocation["qualification_sha256"]))
            == encode(_physical_context(base, invocation["qualification_sha256"])),
            "E47 parent physics or runtime differs")
    require(invocation["qualification_sha256"] != parent.invocation["qualification_sha256"],
            "E47 cannot reuse the consumed parent qualification")
    sources = _source_compatibility(parent.base["manifest"]["sources"], base["manifest"]["sources"],
                                    e47_parent=e47_parent)
    rows: dict[str, CaseData] = {}
    for role, field in (("T2", "baseline"), ("T3", "t3")):
        ref = state[role.lower()]
        declaration = seed["provenance"]["observation_inputs"][role]
        path = physical_path(parent, ref) / "observation.json"
        require(str(path.resolve()) == declaration["path"]
                and file_sha256(path) == declaration["sha256"],
                "E47 original observation custody differs")
        rows[role] = parent.checked(ref, center, role,
                                   None if role == "T2" else rows["T2"]["cutoff"])
        require(rows[role]["status"] == "complete"
                and encode(_project(rows[role])) == encode(seed[field]),
                "E47 seed endpoint projection differs")
    paired = parent.profiles(state["t2"], state["t3"])
    require(paired["admitted"] is True and paired["pass"] is True,
            "E47 parent accepted profile pair is not admitted")
    custody = parent.evidence((state["t2"], state["t3"]))
    result = {"schema": SCHEMA, "parent_root": str(parent.root.resolve()),
            "parent_prefix_sha256": digest(prefix), "seed_sha256": digest(seed),
            "parent_configuration_sha256": parent._configuration(),
            "parent_context_sha256": digest(parent.base),
            "parent_invocation_sha256": digest(parent.invocation),
            "parent_bridge_sha256": digest(parent.bridge),
            "parent_evidence_sha256": digest(custody), "parent_profile_sha256": digest(paired),
            # The new receipt binds this static review. Its own digest and
            # qualified HEAD cannot occur here without a cryptographic cycle.
            # Exact per-run Q/resource/request identity is checked dynamically
            # above and by FullObservations' frozen configuration.
            "new_physical_context_sha256": digest(_physical_context(
                base, invocation["qualification_sha256"])),
            "new_runtime_sha256": digest(base["manifest"]["runtime"]),
            "new_bridge_sha256": digest(bridge), "source_compatibility": sources,
            "accepted_refs": {"T2": state["t2"], "T3": state["t3"]},
            "center_hex": list(center), "old_authority_reused": False,
            "cross_context_forward_reuse": False, "native_dispatch_authorized": False}
    if e47_parent:
        result.update(parent_kind="E47", parent_check_sha256=digest(checked),
                      accepted_radius_hex=state["radius_hex"], parent_model_kind=seed["model"]["kind"],
                      validation_required=seed["model"]["validation_required"],
                      cross_context_forward_reuse_scope="observation-cache",
                      terminal_parent_prefix_scope="actual-unreset-arrival-only")
    return result


class SeededObservations(FullObservations):
    """Use original checked baseline aliases and the maintained physical store."""

    def __init__(self, root: Path, bundle: CaseData, base: CaseData, archive: ArchiveAdmission,
                 manifest: CaseData | None = None, *, repo: Path, invocation: CaseData,
                 bridge: CaseData, parent: FullObservations, seed: CaseData, review: CaseData,
                 pinned_inputs: tuple[tuple[Path, str], ...], allow_incomplete_tail: bool = False) -> None:
        self.parent = parent
        self.seed_record = deepcopy(seed)
        self.seed_review = deepcopy(review)
        self.pinned_inputs = pinned_inputs
        self.parent_refs = {alias: review["accepted_refs"][role]
                            for alias, role in zip(ALIASES, ("T2", "T3"), strict=True)}
        self._seed_configuration_sha256 = self._seed_configuration()
        e47_parent = review.get("parent_kind") == "E47"
        if not e47_parent:
            require(bundle["anchor"] == parent.bundle["anchor"], "E47 seed changes mission anchor")
        else:
            require(all(bundle["anchor"]["epochs_tdb_s_hex"][i]
                        == parent.bundle["anchor"]["epochs_tdb_s_hex"][i] for i in (0, 2, 4)),
                    "E47 parent changes fixed mission epochs")
        epochs = seed["baseline"]["trial"]["epochs"]
        require(all(epochs[i] == bundle["anchor"]["epochs_tdb_s_hex"][i] for i in (0, 2, 4)),
                "E47 seed changes fixed mission epochs")
        anchor = parent.bundle["anchor"] if e47_parent else bundle["anchor"]
        rebound = bundle | {"center_hex": list(seed["center_hex"]), "anchor": anchor | {
            "controls_and_phase_hex": list(seed["center_hex"]), "epochs_tdb_s_hex": list(epochs)}}
        baseline_rows = {alias: parent.row(ref) for alias, ref in self.parent_refs.items()}
        super().__init__(root, rebound, base, archive, manifest, repo=repo,
                         invocation=invocation, bridge=bridge, baseline_rows=baseline_rows,
                         baseline_report={"parent_seed_review": deepcopy(review)},
                         allow_incomplete_tail=allow_incomplete_tail)
        self._validate_seed()

    def _seed_configuration(self) -> str:
        return digest({"seed": self.seed_record, "review": self.seed_review,
                       "references": self.parent_refs, "parent_root": str(self.parent.root.resolve()),
                       "pinned_inputs": [[str(path), pin] for path, pin in self.pinned_inputs]})

    def _validate_seed(self) -> None:
        require(self._seed_configuration() == self._seed_configuration_sha256
                and self.parent.manifest is None
                and self.parent._configuration() == self.seed_review["parent_configuration_sha256"]
                and all(not any(part.is_symlink() for part in (path, *path.parents))
                        and file_sha256(path) == pin
                        for path, pin in self.pinned_inputs), "E47 original seed binding changed")
        if self.seed_review.get("parent_kind") == "E47":
            _checked_e47_parent(self.parent, _pinned(*self.pinned_inputs[0]), self.seed_record)
        custody = self.parent.evidence(self.parent_refs.values())
        require(digest(custody) == self.seed_review["parent_evidence_sha256"],
                "E47 original seed raw evidence changed")

    def observe(self, raw: list[str], role: str, frozen: list[str] | None = None) -> str:
        """Recheck seed before an observation; old prefixes never enter the cache."""
        self._validate_seed()
        return super().observe(raw, role, frozen)

    def row(self, ref: str) -> CaseData:
        if ref in self.parent_refs:
            self._validate_seed()
            require(self.parent._configuration() == self.seed_review["parent_configuration_sha256"],
                    "E47 original observation context changed")
            return self.parent.row(self.parent_refs[ref])
        return super().row(ref)

    def path(self, ref: str) -> Path:
        """Resolve an E47 parent alias without adding it to the new cache."""
        if ref in self.parent_refs:
            self._validate_seed()
            require(self.seed_review.get("parent_kind") == "E47",
                    "E47 inherited E46 aliases have no forward-reuse authority")
            return physical_path(self.parent, self.parent_refs[ref])
        return super().path(ref)

    def _left(self, ref: str) -> Path:
        """Keep the authenticated original context of a terminal parent prefix."""
        if ref in self.parent_refs:
            self._validate_seed()
            require(self.seed_review.get("parent_kind") == "E47",
                    "E47 inherited E46 aliases have no forward-reuse authority")
            return self.parent._left(self.parent_refs[ref])
        return super()._left(ref)

    def profiles(self, t2: str, t3: str) -> CaseData:
        """Use the original full-boundary profile, never an E45 certificate."""
        if (t2, t3) == ALIASES:
            self._validate_seed()
            paired = self.parent.profiles(self.parent_refs[t2], self.parent_refs[t3])
            require(digest(paired) == self.seed_review["parent_profile_sha256"],
                    "E47 original profile evidence changed")
            return deepcopy(paired) | {"parent_seed_review_sha256": digest(self.seed_review)}
        require(t2 not in self.parent_refs and t3 not in self.parent_refs,
                "E47 cannot pair an original baseline with a new observation")
        return super().profiles(t2, t3)

    def evidence(self, refs: Iterable[str]) -> dict[str, str]:
        selected = set(refs)
        original = selected & set(self.parent_refs)
        result = super().evidence(selected - original)
        if original:
            self._validate_seed()
            result.update({str(path): pin for path, pin in self.pinned_inputs})
            result.update({str(self.parent.root / name): pin for name, pin in
                           self.parent.evidence(self.parent_refs[ref] for ref in original).items()})
        return result

    def confirm(self, t2: str, t3: str) -> None:
        """Continue a new or checked E47 pair through the unchanged arrival engine."""
        original = t2 in self.parent_refs or t3 in self.parent_refs
        require(not original or ((t2, t3) == ALIASES
                and self.seed_review.get("parent_kind") == "E47"),
                "E47 terminal reuse requires one checked original E47 pair")
        self._validate_seed()
        super().confirm(t2, t3)


def open_seed(root: Path, bundle: CaseData, base: CaseData, archive: ArchiveAdmission,
              manifest: CaseData | None = None, *, repo: Path, invocation: CaseData,
              bridge: CaseData, parent: FullObservations, prefix_path: Path,
              prefix_sha256: str, seed_path: Path, seed_sha256: str, review_path: Path,
              review_sha256: str, allow_incomplete_tail: bool = False) -> SeededObservations:
    """Bind immutable inputs and the new receipt's source/physics review.

    The separately qualified entry must authorize a non-null native manifest.
    A checked prefix or a seed supplies no native dispatch authority.
    """
    pins = ((prefix_path, prefix_sha256), (seed_path, seed_sha256), (review_path, review_sha256))
    prefix, seed, review = (_pinned(path, pin) for path, pin in pins)
    expected = review_inputs(parent, prefix, seed, base, invocation, bridge)
    require(review == expected, "E47 seed compatibility review differs")
    if prefix["schema"] == "ariadna-e47-progress-v1":
        check = seed["provenance"]["parent_check"]
        pins += ((Path(check["path"]), check["sha256"]),)
    return SeededObservations(root, bundle, base, archive, manifest, repo=repo,
        invocation=invocation, bridge=bridge, parent=parent, seed=seed, review=review,
        pinned_inputs=pins, allow_incomplete_tail=allow_incomplete_tail)


def initial(seed: CaseData, store: SeededObservations) -> CaseData:
    """Make the new accepted initial state from the reviewed original pair."""
    require(seed == store.seed_record, "E47 initial seed differs")
    current = seed["model"]
    response = model.from_legacy(current) if current["schema"] != model.SCHEMA else model.audit(current)
    store.checked("baseline-T2", seed["center_hex"], "T2")
    store.checked("baseline-T3", seed["center_hex"], "T3", seed["baseline"]["cutoff"])
    store.profiles(*ALIASES)
    return {"center_hex": list(seed["center_hex"]), "t2": ALIASES[0], "t3": ALIASES[1],
            "model": response, "radius_hex": seed["radius_hex"] if seed["schema"] == E47_INPUT
            else (2.0).hex()}
