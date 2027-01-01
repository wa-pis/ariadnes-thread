"""Explicit reviewed Full06-derived0467 retention; no project/native/science calls.

Only an actual successful candidate, independent custody review and clean local x
may admit these exact exclusive copies. Final publication/CI/preflight remain future.
"""

from __future__ import annotations
import hashlib
import importlib.util
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
from typing import Any

REPO = Path("/Users/agrudin/dev/my/ariadna")
WORK = Path("/Users/agrudin/ariadna/e47-implementation-20261229")
PYTHON = Path("/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12")
PARENT_HEAD = "6f523137e440defc64d8fa38eab77f4c5bedfa34"
SCOPE = "unchanged184-full06-local-accepted-pareto-all7"
PRODUCER = (
    WORK
    / "derived-full06-selection-q-producer-preparation-01/produce-derived-selection.py"
)
PRODUCER_SHA = "718de4c3e999ea93ffe9ac90a255f78f3b9b13fbc10d5f6416b4b28a09895fe5"
PRODUCER_REVIEW = (
    WORK / "derived-full06-selection-q-producer-independent-review-01/report.json"
)
PRODUCER_REVIEW_SHA = "9250f17844e793375bdde78e5b3e549b49970b40d8a148ad81d459f4f69eeae1"
MATERIALIZER = (
    WORK / "science-launch-materialization-0467-full06-01/materialize-science-inputs-0467.py"
)
MATERIALIZER_SHA = "a2c54e3162aae1bf3a0e9254d11710502bda3a59aa7314a2b31b4661af5387b8"
CANDIDATE = WORK / "derived-full06-selection-q-actual-01"
FULL06 = WORK / "numerical-ci-qualification-20261231-06"
CLAIMS = Path("/Users/agrudin/ariadna/e46-state/claims")
SEED = {
    "path": str(
        WORK / "pareto-accepted-all7-assembly-actual-01/accepted-e47-seed.json"
    ),
    "sha256": "09af9f536219b1c59022bbc31448131b3e9d2fd01a12d7cfbdac4004d23adcf4",
}
PLAN = {
    "path": str(WORK / "pareto-accepted-all7-assembly-actual-01/starting-plan.json"),
    "sha256": "2dd1974c1411a25ae4504123be2f8bb8f5a043c24888c2c3f4ce203ab9415233",
}
Record = dict[str, Any]
SOURCE = "a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de"
DATA = "docs/adr/experiments/0467"
QNAME = "docs/adr/experiments/0467-qualification.json"
DOCS = {
    "CURRENT_STATE.md",
    "openspec/ROADMAP.md",
    "openspec/changes/refine-physical-trajectory/design.md",
    "openspec/changes/refine-physical-trajectory/proposal.md",
    "openspec/changes/refine-physical-trajectory/tasks.md",
    "docs/adr/0467-partition-portable-ci-with-an-exact-union.md",
    "docs/adr/0466-retain-pareto-pair-and-select-full-response-validation.md",
    "docs/adr/README.md",
    "docs/adr/0468-preserve-independent-test-archives-with-cow.md",
}
CODE = {
    ".py",
    ".pyi",
    ".sh",
    ".bash",
    ".zsh",
    ".m",
    ".c",
    ".h",
    ".cpp",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
    ".lock",
}


def need(value: object, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(v: object) -> bytes:
    return (json.dumps(v, sort_keys=True, indent=2, allow_nan=False) + "\n").encode(
        "ascii"
    )


def digest(v: object) -> str:
    return hashlib.sha256(encode(v)).hexdigest()


def safe(p: Path) -> Path:
    need(
        p.is_absolute()
        and ".." not in p.parts
        and not any(x.is_symlink() for x in (p, *p.parents)),
        "unsafe path",
    )
    return p


def fp(p: Path) -> Record:
    safe(p)
    need(p.is_file(), "regular input required: " + str(p))
    with p.open("rb") as f:
        h = hashlib.file_digest(f, "sha256").hexdigest()
    return {"bytes": p.stat().st_size, "sha256": h}


def desc(p: Path) -> dict[str, str]:
    return {"path": str(p), "sha256": fp(p)["sha256"]}


def pin(v: object) -> Path:
    need(
        type(v) is dict
        and set(v) == {"path", "sha256"}
        and type(v["path"]) is str
        and type(v["sha256"]) is str
        and re.fullmatch("[0-9a-f]{64}", v["sha256"]),
        "actual descriptor required",
    )
    p = Path(v["path"])
    need(desc(p) == v, "source pin differs: " + str(p))
    return p


def read(p: Path) -> Any:
    return json.loads(safe(p).read_bytes())


def put(p: Path, v: object) -> None:
    with p.open("xb") as f:
        f.write(encode(v))


def rel(name: str) -> str:
    need(
        type(name) is str and name not in ("", "."),
        "nonempty relative file path required",
    )
    p = PurePosixPath(name)
    need(
        type(name) is str
        and not p.is_absolute()
        and ".." not in p.parts
        and p.as_posix() == name,
        "unsafe relative path",
    )
    return name


def git(*args: str) -> bytes:
    r = subprocess.run(
        ["/usr/bin/git", "-C", str(REPO), *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )
    need(r.returncode == 0 and not r.stderr, "read-only Git query failed")
    return r.stdout


def source_map() -> dict[str, str]:
    return {
        p.relative_to(REPO).as_posix(): fp(p)["sha256"]
        for p in sorted((REPO / "src/space_nav").rglob("*.py"))
    }


def namespace(root: Path) -> dict[str, Record]:
    """Pin a bounded exact packet/claim namespace and reject links/special files."""
    safe(root)
    need(root.is_dir(), "exact existing namespace required")
    result: dict[str, Record] = {}
    for folder, directories, names in os.walk(root, followlinks=False):
        current = safe(Path(folder))
        for name in directories:
            path = safe(current / name)
            need(
                stat.S_ISDIR(path.lstat().st_mode),
                "non-directory namespace child refused",
            )
        for name in names:
            path = safe(current / name)
            need(
                stat.S_ISREG(path.lstat().st_mode),
                "non-regular namespace member refused",
            )
            result[path.relative_to(root).as_posix()] = fp(path)
    return result


def current_files() -> dict[str, Record]:
    names = {
        os.fsdecode(n)
        for n in git(
            "ls-files", "-z", "--cached", "--others", "--exclude-standard"
        ).split(b"\0")
        if n
    }
    return {rel(name): fp(REPO / rel(name)) for name in sorted(names)}


def selection_contract(
    q: Record,
    provenance: Record,
    checkpoint: Record,
    expected_head: object,
    review: Record,
) -> None:
    """Pure identity check; manufactured mappings confer no genuine authority."""
    need(
        type(expected_head) is str
        and re.fullmatch("[0-9a-f]{40}", expected_head)
        and provenance["historical_local_head"]
        == checkpoint["local_head"]
        == expected_head
        and review["pre_retention_head"] == expected_head,
        "exact independently reviewed clean local x required",
    )
    need(
        provenance["scope"] == SCOPE
        and provenance["producer"] == {"path": str(PRODUCER), "sha256": PRODUCER_SHA}
        and provenance["producer_review"]
        == {"path": str(PRODUCER_REVIEW), "sha256": PRODUCER_REVIEW_SHA}
        and provenance["historical_qualification"]["path"]
        == str(REPO / "docs/adr/experiments/0467-base-qualification.json")
        and provenance["original_parent_published_head"] == PARENT_HEAD
        and checkpoint["published_or_physical_authority"] is False,
        "new Full06 local base and original published parent must stay distinct",
    )
    need(
        q["proposal_input"] == q["lineage"]["seed"] == review["fresh_seed"] == SEED
        and q["proposal"] == review["fresh_starting_plan"] == PLAN
        and review["producer"] == provenance["producer"]
        and review["producer_review"] == provenance["producer_review"],
        "exact actual09af/2dd operands or reviewed new producer differ",
    )


def main() -> None:
    need(
        sys.flags.isolated
        and sys.flags.dont_write_bytecode
        and not sys.flags.optimize
        and Path(sys.executable) == PYTHON
        and len(sys.argv) == 3,
        "requires pinned Python -IB INPUTS SHA",
    )
    config_path = pin({"path": sys.argv[1], "sha256": sys.argv[2]})
    c = read(config_path)
    need(
        c["schema"] == "ariadna-e47-explicit0467-retention-inputs-v1"
        and c["ready_after_actual_candidate_review"] is True,
        "actual candidate/review inputs still pending",
    )
    need(
        set(c)
        == {
            "schema",
            "repo",
            "expected_head",
            "ready_after_actual_candidate_review",
            "candidate_qualification",
            "candidate_members",
            "independent_review",
            "independent_review_files",
            "independent_review_source",
            "independent_review_capture",
            "producer_capture",
            "additional_evidence",
            "documents",
            "report_directory",
        },
        "exact current retention input fields required",
    )
    need(c["repo"] == str(REPO), "fixed pre-retention repository differs")
    head = c["expected_head"]
    need(
        type(head) is str and re.fullmatch("[0-9a-f]{40}", head),
        "actual clean local x required",
    )
    need(
        not config_path.is_relative_to(REPO) and not config_path.is_relative_to(CLAIMS),
        "external config required",
    )
    qpath, member_path, review_path = (
        pin(c[k])
        for k in ("candidate_qualification", "candidate_members", "independent_review")
    )
    candidate = qpath.parent
    review_root = review_path.parent
    result, cold, q, review = (
        read(p)
        for p in (
            candidate / "result.json",
            candidate / "final-q-cold-admission.json",
            qpath,
            review_path,
        )
    )
    need(
        qpath == CANDIDATE / "candidate-qualification.json"
        and member_path == candidate / "members.json",
        "genuine candidate packet path differs",
    )
    need(
        review["schema"] == "ariadna-e47-actual-derived-q-independent-custody-review-v1"
        and review["passed"] is True
        and review["candidate_qualification"] == c["candidate_qualification"]
        and review["candidate_members"] == c["candidate_members"]
        and review["pre_retention_head"] == head
        and review["source_sha256"] == SOURCE
        and review["all64_outer_owner_bytes_rehashed"] is True
        and review["new_candidate_claim_absent"] is True,
        "actual independent candidate success binding differs",
    )
    need(
        result["schema"] == "ariadna-e47-derived-selection-candidate-result-v1"
        and result["candidate_validated"] is True
        and result["candidate_qualification"] == c["candidate_qualification"]
        and result["cold_admission"]
        == review["final_q_cold_admission"]
        == desc(candidate / "final-q-cold-admission.json")
        and result["intended_qualification_relative"] == QNAME
        and result["canonical_retention_performed"]
        is result["canonical_retention_authorized"]
        is False
        and all(
            result[k] == 0
            for k in (
                "native_collections",
                "trajectory_arc_dispatches_by_producer",
                "claims_consumed",
                "canonical_writes",
            )
        ),
        "actual candidate result differs",
    )
    need(
        cold["passed"] is True
        and cold["qualification_sha256"] == c["candidate_qualification"]["sha256"]
        and cold["initial_action"] == "model-validation"
        and cold["actual_readonly_initial_action"] is True
        and cold["genuine_preparation_used"] is True
        and cold["trajectory_arc_dispatches_by_producer"] == 0,
        "actual final-Q cold admission differs",
    )
    need(
        q["schema"] == "ariadna-e47-continuous-qualification-v1"
        and q["initial_action"] == "model-validation"
        and q["lineage"]["parent_run"]
        == "/Users/agrudin/ariadna/e47-science-20261230/pareto-01/run"
        and q["proposal_input"] == q["lineage"]["seed"] == review["fresh_seed"]
        and q["proposal"] == review["fresh_starting_plan"],
        "exact model-validation Q/seed/plan binding differs",
    )
    for k in (
        "original_config",
        "producer",
        "producer_review",
        "genuine_prepared_base",
        "fresh_seed",
        "fresh_starting_plan",
    ):
        pin(review[k])
    need(
        desc(MATERIALIZER)["sha256"] == MATERIALIZER_SHA,
        "held shared Full06 mapping validator changed",
    )
    spec = importlib.util.spec_from_file_location(
        "e47_retention_mapping_validator", MATERIALIZER
    )
    need(
        spec is not None and spec.loader is not None,
        "stdlib mapping validator unavailable",
    )
    mapping = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mapping)
    provenance = read(mapping.descriptor_file(q["derived_selection_provenance"]))
    checkpoint = read(
        mapping.descriptor_file(provenance["local_qualification_checkpoint"])
    )
    base = read(mapping.descriptor_file(provenance["historical_qualification"]))
    verification = read(mapping.descriptor_file(provenance["historical_verification"]))
    suites = read(mapping.descriptor_file(q["test_evidence"]))
    before = read(mapping.descriptor_file(q["qualified_worktree_snapshot"]))
    mapping.generation_contract(
        q,
        provenance,
        base,
        checkpoint,
        verification,
        suites,
        before,
        desc(PRODUCER_REVIEW),
        read(PRODUCER_REVIEW),
    )
    selection_contract(q, provenance, checkpoint, head, review)
    for path, digest_value in mapping.PINS.items():
        need(
            desc(path)["sha256"] == digest_value,
            "qualified controller/runtime/helper input changed",
        )
    need(
        fp(FULL06 / "intent.json")["sha256"] == mapping.FULL06_INTENT_SHA,
        "actual frozen Full06 intent changed",
    )
    need(
        read(FULL06 / "before.json") == before == read(FULL06 / "after.json")
        and read(FULL06 / "result.json") == suites["full_result"],
        "genuine Full06 terminal bytes differ",
    )
    for key in ("original_before", "original_after", "original_result"):
        mapping.descriptor_file(verification[key])
    for first in (checkpoint["actual_remote_head"], before["head"], PARENT_HEAD):
        git("merge-base", "--is-ancestor", first, head)
    base_path = mapping.descriptor_file(provenance["historical_qualification"])
    need(
        git("show", head + ":" + str(base_path.relative_to(REPO)))
        == base_path.read_bytes(),
        "new base Q is not exact clean local x committed bytes",
    )
    original_q = mapping.descriptor_file(provenance["original_parent_qualification"])
    need(
        git("show", PARENT_HEAD + ":" + str(original_q.relative_to(REPO)))
        == original_q.read_bytes(),
        "original published parent Q bytes changed",
    )
    actual_config = read(pin(review["original_config"]))
    need(
        actual_config["historical"]["local_head"] == head
        and actual_config["historical"]["qualification"]
        == provenance["historical_qualification"]
        and actual_config["historical"]["full_root"] == str(FULL06)
        and actual_config["fresh"] == mapping.FRESH
        and actual_config["intended_qualification_relative"] == QNAME,
        "actual producer config must bind new local Full06 base and original accepted parent",
    )
    candidate_before = read(candidate / "before.json")
    need(
        candidate_before["head"] == head
        and candidate_before["status_hex"] == ""
        and candidate_before["producer"] == provenance["producer"]
        and candidate_before["producer_review"] == provenance["producer_review"],
        "original candidate clean-local custody differs",
    )
    raw = c["producer_capture"]
    need(
        type(raw) is dict and set(raw) == {"process", "stdout", "stderr"},
        "exact raw producer capture required",
    )
    process = read(pin(raw["process"]))
    out, err = pin(raw["stdout"]), pin(raw["stderr"])
    need(
        raw == review["raw_capture"]
        and process["raw_wait_status"] == process["returncode"] == 0
        and process["stdout_sha256"] == fp(out)["sha256"]
        and process["stderr_sha256"] == fp(err)["sha256"]
        and not err.read_bytes()
        and process["argv"]
        == [
            str(PYTHON),
            "-IB",
            str(pin(review["producer"])),
            "produce",
            str(pin(review["original_config"])),
            review["original_config"]["sha256"],
        ],
        "actual complete root producer raw capture differs",
    )
    reviewer = pin(c["independent_review_source"])
    counter_raw = c["independent_review_capture"]
    need(
        type(counter_raw) is dict
        and set(counter_raw) == {"process", "stdout", "stderr"},
        "complete actual independent reviewer raw capture required",
    )
    counter_process = read(pin(counter_raw["process"]))
    counter_out, counter_err = pin(counter_raw["stdout"]), pin(counter_raw["stderr"])
    expected_review_argv = [
        str(PYTHON),
        "-IB",
        str(reviewer),
        "--process-sha256",
        raw["process"]["sha256"],
        "--qualification-sha256",
        c["candidate_qualification"]["sha256"],
        "--members-sha256",
        c["candidate_members"]["sha256"],
        "--output",
        str(review_root),
    ]
    need(
        counter_process["raw_wait_status"] == counter_process["returncode"] == 0
        and counter_process["argv"] == expected_review_argv
        and counter_process["stdout_sha256"] == fp(counter_out)["sha256"]
        and counter_process["stderr_sha256"] == fp(counter_err)["sha256"]
        and not counter_err.read_bytes()
        and read(counter_out)["report"] == c["independent_review"],
        "actual successful independent review process/printed report binding differs",
    )
    plan = {}
    sources = {
        str(pin(review[k])): fp(pin(review[k]))
        for k in (
            "original_config",
            "producer",
            "producer_review",
            "genuine_prepared_base",
            "fresh_seed",
            "fresh_starting_plan",
        )
    }

    sources[str(MATERIALIZER)] = fp(MATERIALIZER)
    for original in ("before.json", "after.json", "result.json", "intent.json"):
        sources[str(FULL06 / original)] = fp(FULL06 / original)

    def add(src: Path, name: str, previous: Record | None = None) -> None:
        rel(name)
        safe(src)
        need(
            not src.is_relative_to(REPO) and name not in plan,
            "external immutable source/exclusive destination required",
        )
        value = fp(src)
        sources[str(src)] = value
        item = {
            "previous": previous,
            "current": value,
            "role": "inert-evidence-copy"
            if PurePosixPath(name).suffix in CODE
            else "document-or-evidence",
            "reason": "Retain actual independently reviewed Full06-derived0467 candidate/selection evidence and filled publication documents; no dispatch.",
        }
        if item["role"] == "inert-evidence-copy":
            item["source"] = desc(src)
        plan[name] = {"source": str(src), "declaration": item}

    members = read(member_path)
    need(
        members["schema"] == "ariadna-e47-derived-candidate-members-v1",
        "candidate member schema differs",
    )
    files = members["files"]
    need(
        set(namespace(candidate)) == set(files) | {"members.json"}
        and all("/" not in rel(n) for n in files)
        and "failure.json" not in files,
        "complete successful candidate namespace differs",
    )
    for name, value in files.items():
        need(fp(candidate / name) == value, "genuine candidate member changed")
        add(candidate / name, DATA + "/derived-q-actual-01/" + name)
    add(member_path, DATA + "/derived-q-actual-01/members.json")
    review_files = c["independent_review_files"]
    need(
        type(review_files) is dict
        and {"report.json", "operands.json", "inputs.json"} <= set(review_files)
        and set(namespace(review_root)) == set(review_files),
        "actual independent review complete packet list required",
    )
    for name, value in review_files.items():
        need(
            "/" not in rel(name) and fp(review_root / name) == value,
            "independent review packet member changed",
        )
        add(
            review_root / name,
            DATA + "/reviews/derived-q-candidate-independent-01/" + name,
        )
    add(reviewer, DATA + "/reviews/derived-q-candidate-independent-01/review-source.py")
    for name, value in counter_raw.items():
        add(
            pin(value),
            DATA
            + "/reviews/derived-q-candidate-independent-01/root-review."
            + {"process": "process.json", "stdout": "stdout", "stderr": "stderr"}[name],
        )
    for name, value in raw.items():
        add(
            pin(value),
            DATA
            + "/derived-q-actual-01/root-producer."
            + {"process": "process.json", "stdout": "stdout", "stderr": "stderr"}[name],
        )
    add(qpath, QNAME)
    additional = c["additional_evidence"]
    need(type(additional) is list, "explicit additional evidence list required")
    for item in additional:
        need(
            type(item) is dict and set(item) == {"source", "target"},
            "additional evidence source/target required",
        )
        name = rel(item["target"])
        need(
            name not in ("", "."),
            "additional evidence target must be a file relative to0467",
        )
        add(pin(item["source"]), DATA + "/" + name)
    documents = c["documents"]
    need(
        type(documents) is list
        and len(documents) == 9
        and {x["target"] for x in documents} == DOCS,
        "exact nine filled document targets required",
    )
    for item in documents:
        src = pin(item["source"])
        name = item["target"]
        target = REPO / name
        need(
            not src.is_relative_to(REPO) and b"UNFILLED" not in src.read_bytes(),
            "filled external document required",
        )
        before = fp(target) if target.exists() else None
        need(
            before == item["before"] and before != fp(src),
            "explicit document before-hash/no-op mismatch",
        )
        add(src, name, before)
    need(
        git("rev-parse", "HEAD") == (head + "\n").encode()
        and git("branch", "--show-current") == b"dev\n"
        and git("status", "--porcelain=v1", "--untracked-files=all") == b"",
        "clean exact local dev x required before mutation; publication remains future",
    )
    current_sources = source_map()
    need(
        len(current_sources) == 184
        and digest(current_sources) == SOURCE
        and current_sources == q["inputs"]["sources"],
        "actual source184/a2db differs before mutation",
    )
    need(not (REPO / QNAME).exists(), "canonical0467 final Q must be absent")
    old_files = current_files()
    old_index = git("ls-files", "-s", "-z")
    need(
        candidate_before["semantic_index_hex"] == old_index.hex(),
        "candidate/local checkpoint index differs",
    )
    claims = {str(CLAIMS / name): value for name, value in namespace(CLAIMS).items()}
    need(
        claims == candidate_before["permanent_claims"]
        and not (
            CLAIMS / (c["candidate_qualification"]["sha256"] + "-run.claim")
        ).exists(),
        "permanent claims changed or future candidate claim already exists",
    )
    for name, row in plan.items():
        target = safe(REPO / name)
        previous = row["declaration"]["previous"]
        need(
            (fp(target) if target.exists() else None) == previous,
            "exclusive destination/bound document changed",
        )
    need(
        desc(config_path)["sha256"] == sys.argv[2],
        "actual config changed during precheck",
    )
    report_dir = safe(Path(c["report_directory"]))
    need(
        not report_dir.is_relative_to(REPO)
        and not report_dir.exists()
        and report_dir.parent == WORK
        and report_dir.parent.is_dir(),
        "fresh external report directory required",
    )
    need(
        not report_dir.is_relative_to(candidate)
        and not report_dir.is_relative_to(review_root)
        and not report_dir.is_relative_to(CLAIMS),
        "report must not mutate operand/claim namespace",
    )
    report_dir.mkdir()
    put(report_dir / "actual-inputs.json", c)
    put(report_dir / "copy-plan.json", plan)
    put(report_dir / "source-before.json", sources)
    put(report_dir / "checkout-before.json", old_files)
    put(report_dir / "claims-before.json", claims)
    completed = []
    try:
        for name, row in plan.items():
            target, src = REPO / name, Path(row["source"])
            previous = row["declaration"]["previous"]
            need(
                fp(src) == row["declaration"]["current"]
                and (fp(target) if target.exists() else None) == previous,
                "copy source/target changed",
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            if previous is None:
                with src.open("rb") as original, target.open("xb") as copy:
                    shutil.copyfileobj(original, copy, 1024 * 1024)
                    copy.flush()
                    os.fsync(copy.fileno())
            else:
                need(
                    name in DOCS,
                    "only nine explicitly bound publication documents may be replaced",
                )
                with tempfile.NamedTemporaryFile(
                    dir=target.parent, prefix=".e47-retain-", delete=False
                ) as copy:
                    with src.open("rb") as original:
                        shutil.copyfileobj(original, copy, 1024 * 1024)
                    copy.flush()
                    os.fsync(copy.fileno())
                    temporary = Path(copy.name)
                need(
                    fp(target) == previous, "document changed before atomic replacement"
                )
                os.chmod(temporary, target.stat().st_mode & 0o777)
                os.replace(temporary, target)
            need(
                fp(target) == row["declaration"]["current"],
                "retained copy byte mismatch",
            )
            completed.append(name)
        after = {name: fp(Path(name)) for name in sources}
        need(
            after == sources and desc(config_path)["sha256"] == sys.argv[2],
            "original external source/config changed",
        )
        need(source_map() == current_sources, "source184 changed during retention")
        expected_files = {
            **old_files,
            **{name: row["declaration"]["current"] for name, row in plan.items()},
        }
        need(
            current_files() == expected_files,
            "old canonical bytes/path set or exact new copies changed",
        )
        need(
            git("rev-parse", "HEAD") == (head + "\n").encode()
            and git("ls-files", "-s", "-z") == old_index,
            "HEAD/index changed during retention",
        )
        need(
            {str(CLAIMS / name): value for name, value in namespace(CLAIMS).items()}
            == claims,
            "permanent claims changed during retention",
        )
        visible = git("status", "--porcelain=v1", "-z", "--untracked-files=all").split(
            b"\0"
        )
        need(
            all(os.fsdecode(row[3:]) in plan for row in visible if row),
            "unexpected visible checkout change",
        )
        additions = {name: row["declaration"] for name, row in sorted(plan.items())}
        put(report_dir / "source-after.json", after)
        put(report_dir / "additions-map.json", additions)
        result = {
            "schema": "ariadna-e47-explicit0467-retention-result-v1",
            "retention_completed": True,
            "candidate_qualification": c["candidate_qualification"],
            "canonical_qualification": desc(REPO / QNAME),
            "independent_review": c["independent_review"],
            "pre_retention_head": head,
            "copy_count": len(completed),
            "document_count": 9,
            "original_absolute_dependencies_rebased": False,
            "source184_unchanged": True,
            "source_before_after_equal": True,
            "old_canonical_bytes_preserved": True,
            "semantic_index_unchanged": True,
            "claims_before_after_equal": True,
            "full06_local_qualification_only": True,
            "requires_future_final_publication_ci_preflight_native": True,
            "derived_provenance": q["derived_selection_provenance"],
            "local_qualification_checkpoint": provenance[
                "local_qualification_checkpoint"
            ],
            "additions_map": desc(report_dir / "additions-map.json"),
            "publication_performed": False,
            "hosted_ci": None,
            "preflight": None,
            "project_api_calls": 0,
            "native_calls": 0,
            "claims_written": 0,
            "scientific_dispatches": 0,
        }
        put(report_dir / "result.json", result)
        print(
            json.dumps(
                {
                    "result": desc(report_dir / "result.json"),
                    "additions_map": result["additions_map"],
                },
                sort_keys=True,
            )
        )
    except (OSError, ValueError, RuntimeError, AssertionError, KeyError) as error:
        put(
            report_dir / "failure.json",
            {
                "type": type(error).__name__,
                "message": str(error),
                "completed_destinations": completed,
                "partial_copies_preserved": True,
            },
        )
        raise


if __name__ == "__main__":
    main()
