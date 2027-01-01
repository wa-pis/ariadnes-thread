"""Finite manufactured selection/path controls; never call retention main or Git."""

from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
SOURCE = HERE / "retain-0467.py"
spec = importlib.util.spec_from_file_location("retention_pure_controls", SOURCE)
assert spec is not None and spec.loader is not None
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def fixture() -> list[Any]:
    producer = {"path": str(m.PRODUCER), "sha256": m.PRODUCER_SHA}
    producer_review = {"path": str(m.PRODUCER_REVIEW), "sha256": m.PRODUCER_REVIEW_SHA}
    q = {"proposal_input": m.SEED, "lineage": {"seed": m.SEED}, "proposal": m.PLAN}
    provenance = {
        "historical_local_head": "a" * 40,
        "scope": m.SCOPE,
        "producer": producer,
        "producer_review": producer_review,
        "historical_qualification": {
            "path": str(m.REPO / "docs/adr/experiments/0467-base-qualification.json"),
            "sha256": "b" * 64,
        },
        "original_parent_published_head": m.PARENT_HEAD,
    }
    checkpoint = {"local_head": "a" * 40, "published_or_physical_authority": False}
    review = {
        "pre_retention_head": "a" * 40,
        "fresh_seed": m.SEED,
        "fresh_starting_plan": m.PLAN,
        "producer": producer,
        "producer_review": producer_review,
    }
    return copy.deepcopy([q, provenance, checkpoint, "a" * 40, review])


def main() -> None:
    checks = 0
    m.selection_contract(*fixture())
    checks += 1
    negative = [
        (1, ("historical_local_head",), m.PARENT_HEAD),
        (2, ("local_head",), "c" * 40),
        (4, ("pre_retention_head",), "c" * 40),
        (1, ("scope",), "unchanged184-open-unresolved-model-validation"),
        (1, ("producer", "sha256"), "c" * 64),
        (1, ("producer_review", "sha256"), "c" * 64),
        (
            1,
            ("historical_qualification", "path"),
            str(m.REPO / "docs/adr/experiments/0465-qualification.json"),
        ),
        (1, ("original_parent_published_head",), "c" * 40),
        (2, ("published_or_physical_authority",), True),
        (0, ("proposal_input", "sha256"), "c" * 64),
        (0, ("proposal", "sha256"), "c" * 64),
    ]
    for index, keys, value in negative:
        args = fixture()
        row = args[index]
        for key in keys[:-1]:
            row = row[key]
        row[keys[-1]] = value
        try:
            m.selection_contract(*args)
        except ValueError:
            checks += 1
        else:
            raise AssertionError((index, keys))
    for value in (None, "", "not-a-head", True):
        args = fixture()
        args[3] = value
        try:
            m.selection_contract(*args)
        except ValueError:
            checks += 1
        else:
            raise AssertionError(value)
    for value in ("a.json", "nested/raw.stdout", ".gitattributes"):
        assert m.rel(value) == value
        checks += 1
    for value in ("", ".", "..", "../a", "a/../b", "/absolute", "a//b", "./a", "a/"):
        try:
            m.rel(value)
        except ValueError:
            checks += 1
        else:
            raise AssertionError(value)
    tree = ast.parse(SOURCE.read_bytes())
    assert all(
        n.returns is not None and all(a.annotation is not None for a in n.args.args)
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef)
    )
    checks += 1
    assert (
        len(m.DOCS) == 9 and m.QNAME == "docs/adr/experiments/0467-qualification.json"
    )
    assert m.CANDIDATE.name == "derived-full06-selection-q-actual-01"
    checks += 2
    # Compile only the actual held preflight whitelist expression. No retention main.
    whitelists = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "need"
        and len(n.args) == 2 and isinstance(n.args[1], ast.Constant)
        and n.args[1].value == "exact nine filled document targets required"
    ]
    assert len(whitelists) == 1
    predicate = compile(ast.Expression(whitelists[0].args[0]), str(SOURCE), "eval")
    def whitelist(documents: object) -> object:
        return eval(predicate, {"__builtins__": {"type": type, "list": list, "len": len},
                                "DOCS": m.DOCS, "documents": documents})
    documents = [{"target": name} for name in sorted(m.DOCS)]
    assert whitelist(documents) is True
    checks += 1
    adr0468 = "docs/adr/0468-preserve-independent-test-archives-with-cow.md"
    assert adr0468 in m.DOCS
    old_eight = [row for row in documents if row["target"] != adr0468]
    for invalid in (old_eight, documents + [{"target": "arbitrary.md"}],
                    documents[:-1] + [{"target": "arbitrary.md"}],
                    documents[:-1] + [documents[0]], None, tuple(documents)):
        assert whitelist(invalid) is False
        checks += 1
    imports = {n.names[0].name for n in tree.body if isinstance(n, ast.Import)}
    assert not (imports & {"space_nav", "numpy", "scipy", "spiceypy", "tudatpy"})
    checks += 1
    assert "git('rev-parse','origin/dev')" not in SOURCE.read_text()
    checks += 1
    assert "report_dir.parent == WORK" in SOURCE.read_text()
    checks += 1
    print(
        json.dumps(
            {
                "schema": "ariadna-e47-retention-source-pure-controls-v1",
                "source": {
                    "path": str(SOURCE),
                    "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                },
                "passed": True,
                "checks_count": checks,
                "manufactured_operands_only": True,
                "retention_main_executed": False,
                "canonical_writes": 0,
                "project_api_imports": 0,
                "git_or_network_called": False,
                "candidate_or_qualification_outputs": 0,
                "native_or_science_dispatches": 0,
                "claims": 0,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
