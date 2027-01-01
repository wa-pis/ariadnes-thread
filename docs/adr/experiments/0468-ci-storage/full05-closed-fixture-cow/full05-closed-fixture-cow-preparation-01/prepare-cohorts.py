"""Prepare exact-cohort CoW helpers/plans without running any helper stage."""
from __future__ import annotations

import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OLD = BASE / "full02-temp-archive-assessment-01"
PYTHON = "/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12"
RECORDER = BASE / "hosted-ci-status-20261230-01/record-command.py"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def desc(path: Path) -> dict:
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def functions(tree: ast.Module) -> dict:
    return {node.name: ast.dump(node, include_attributes=False)
        for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def main() -> None:
    original_path = OLD / "clone-controls-02.py"
    original = original_path.read_text()
    assert sha(original_path) == "c0c84ade94a4a513f04159f12c414d1d8277097135d64795a9845e38b655565d"
    old_plan_path = OLD / "clone-plan-03.json"
    old_plan = json.loads(old_plan_path.read_bytes())
    preflight_path = HERE / "hash-preflight.json"
    preflight = json.loads(preflight_path.read_bytes())
    raw_path = HERE / "hash-preflight-process.process.json"
    raw = json.loads(raw_path.read_bytes())
    assert raw["raw_wait_status"] == raw["returncode"] == 0
    assert raw["stderr_sha256"] == hashlib.sha256(b"").hexdigest()
    rows = json.loads((HERE / "current-29-pins.json").read_bytes())["rows"]
    protected = json.loads((HERE / "protected-before.json").read_bytes())["rows"]
    after = json.loads((HERE / "protected-after.json").read_bytes())
    assert after["exactly_equal_before"] and after["rows"] == protected
    assert len(rows) == 29 and len(preflight["metadata_cohorts"]) >= 1
    original_ast = ast.parse(original)
    original_functions = functions(original_ast)
    cards = []
    global_indices = []
    for number, cohort in enumerate(preflight["metadata_cohorts"], 1):
        indices = cohort["indices"]
        values = [rows[index] for index in indices]
        count = len(values)
        assert count >= 3
        digests = {value["sha256"] for value in values}
        sizes = {value["size"] for value in values}
        assert len(digests) == len(sizes) == 1
        expected, size = next(iter(digests)), next(iter(sizes))
        directory = HERE / f"cohort-{number:02d}"
        directory.mkdir()
        helper_path = directory / "clone-controls.py"
        root = str(Path(values[0]["path"]).parents[2])
        substitutions = [
            ("Bounded, reviewable CoW replacement of 29 inactive Full02 fixture copies.",
             f"Bounded, reviewable CoW replacement of {count} inactive Full05 cohort{number} fixture copies."),
            (str(Path(old_plan["root"])), root),
            ('EXPECTED = "' + old_plan["expected_payload_sha256"] + '"',
             'EXPECTED = "' + expected + '"'),
            ("SIZE = 558594219", f"SIZE = {size}"),
            ("if len(paths) != 29 or len(set(paths)) != 29:",
             f"if len(paths) != {count} or len(set(paths)) != {count}:"),
            ('raise ValueError("expected exact29 distinct operands")',
             f'raise ValueError("expected exact{count} distinct operands")'),
            ('len({value["ino"] for value in values}) != 29',
             f'len({{value["ino"] for value in values}}) != {count}'),
            ("for number in range(2, 29):", f"for number in range(2, {count}):"),
            ('"ariadna-full02-private-portable-cow-v2"',
             f'"ariadna-full05-cohort{number}-private-portable-cow-v2"'),
        ]
        source = original
        for old, new in substitutions:
            assert source.count(old) == 1, (old, source.count(old))
            source = source.replace(old, new, 1)
        reverse = source
        for old, new in reversed(substitutions):
            assert reverse.count(new) == 1
            reverse = reverse.replace(new, old, 1)
        assert reverse == original
        tree = ast.parse(source)
        new_functions = functions(tree)
        unchanged = [name for name in original_functions if name != "main"]
        assert set(new_functions) == set(original_functions)
        assert all(new_functions[name] == original_functions[name] for name in unchanged)
        old_main = next(node for node in original_ast.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        new_main = copy.deepcopy(next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"))
        changed_count = 0
        for node in ast.walk(new_main):
            if isinstance(node, ast.Constant):
                if type(node.value) is int and node.value == count:
                    node.value = 29
                    changed_count += 1
                elif node.value == f"expected exact{count} distinct operands":
                    node.value = "expected exact29 distinct operands"
                elif node.value == f"ariadna-full05-cohort{number}-private-portable-cow-v2":
                    node.value = "ariadna-full02-private-portable-cow-v2"
        assert changed_count == 4
        assert ast.dump(new_main, include_attributes=False) == ast.dump(old_main, include_attributes=False)
        with helper_path.open("x") as stream:
            stream.write(source)
        delta = directory / "helper-vs-reviewed02.diff"
        with delta.open("x") as stream:
            stream.write("".join(difflib.unified_diff(original.splitlines(keepends=True),
                source.splitlines(keepends=True), fromfile=str(original_path), tofile=str(helper_path))))
        scope_path = directory / "full-before-cards.json"
        write(scope_path, {"original29_indices": indices, "rows": values,
            "exact_clone_metadata": cohort["clone_metadata"], "all_payloads_same_sha_size": True,
            "no_cross_cohort_anchor_or_operation": True})
        plan = {"schema": "ariadna-full05-closed-cohort-private-portable-clone-v1",
            "prepared_time_ns": time.time_ns(), "root": root,
            "paths": [value["path"] for value in values], "anchor": values[0]["path"],
            "control_target": values[1]["path"], "control_replacements": 1,
            "bulk_replacements": count - 2, "expected_payload_sha256": expected,
            "expected_payload_bytes": size, "helper_sha256": sha(helper_path),
            "minimum_control_reclaim_bytes": 268435456,
            "maximum_candidate_allocated_saving_bytes": sum(value["blocks"] * 512 for value in values[2:]),
            "maximum_duplicate_logical_bytes": (count - 1) * size,
            "maximum_duplicate_logical_bytes_is_not_measured_reclaim": True,
            "allowed_new_inode_xattr_value_change": old_plan["allowed_new_inode_xattr_value_change"],
            "protected_pins": protected,
            "preserved_fields": [field.replace("all558594219", f"all{size}") for field in old_plan["preserved_fields"]],
            "intentional_identity_changes": old_plan["intentional_identity_changes"],
            "excluded": ["other Full05 cohort", "all other Full05 files/pytest fixtures/raw/support",
                "Full02/Full03/Full04 and all active workloads", "canonical/source/claims/Q/scientific runs",
                "all pytest-current/test-current symlinks", "every unlisted pathname"],
            "root_review_preconditions": ["Root independently reviews exact source/count substitutions and this fixed cohort.",
                "Fresh exact Full05 birth absence and protected pins before execution; preserve all outputs/failures.",
                "Fresh inspect then fresh control from its exact receipt; no old Full02 receipts reused.",
                "Bulk only if this cohort's actual control receipt observes >=268435456 net free bytes; no reinterpretation.",
                "No metadata normalization, cross-cohort cloning, provenance writing/removal, deletion or hardlinks."],
            "original_plan": desc(old_plan_path), "original_helper": desc(original_path),
            "actual_hash_preflight": desc(preflight_path), "actual_hash_capture": desc(raw_path),
            "original29_indices": indices, "full_before_cards": desc(scope_path),
            "no_mutation_executed_by_preparer": True,
            "fresh_output_direct_children": [str(directory / name) for name in ("inspect-01", "control-01", "bulk-01")]}
        plan_path = directory / "clone-plan.json"
        write(plan_path, plan)
        commands = []
        for stage, predecessor in (("inspect", None), ("control", "inspect"), ("bulk", "control")):
            argv = [PYTHON, "-IB", str(helper_path), stage, str(plan_path), sha(plan_path), str(directory / f"{stage}-01")]
            missing = []
            if predecessor:
                argv += ["--receipt", str(directory / f"{predecessor}-01/result.json"),
                    "--receipt-sha256", f"UNFILLED_ACTUAL_{predecessor.upper()}_RESULT_SHA256"]
                missing.append(f"actual successful {predecessor} receipt SHA; no prior generation reuse")
            commands.append({"stage": stage, "argv": argv,
                "recorded_argv": [PYTHON, "-IB", str(RECORDER), str(directory / f"{stage}-process-01"), *argv],
                "pending": missing, "not_executed": True})
        commands_path = directory / "commands.pending.json"
        write(commands_path, {"requires_root_review_and_execution_authorization": True, "commands": commands})
        proof_path = directory / "source-substitution-proof.json"
        write(proof_path, {"schema": "ariadna-full05-cohort-helper-source-substitution-proof-v1",
            "original": desc(original_path), "helper": desc(helper_path), "diff": desc(delta),
            "substitutions": [{"before": old, "after": new} for old, new in substitutions],
            "exact_reverse_bytes_equal_original": True, "all_nonmain_functions_ast_identical": unchanged,
            "main_ast_identical_after_four_count_and_two_label_restorations": True,
            "main_count_constants_changed": changed_count,
            "metadata_custody_reclaim_guards_unchanged": True,
            "no_helper_main_stage_or_clone_execution": True})
        cards.append({"cohort": number, "count": count, "original29_indices": indices,
            "sha256": expected, "size": size, "mtime_ns": cohort["clone_metadata"]["mtime_ns"],
            "plan": desc(plan_path), "helper": desc(helper_path), "source_proof": desc(proof_path),
            "full_before_cards": desc(scope_path), "commands": desc(commands_path),
            "logical_duplicate_bytes": (count - 1) * size, "bulk_replacements": count - 2})
        global_indices += indices
    assert sorted(global_indices) == list(range(29))
    assert len(global_indices) == len(set(global_indices)) == 29
    write(HERE / "cohort-proposal.json", {"schema": "ariadna-full05-closed-cohort-cow-prospective-proposal-v1",
        "time_ns": time.time_ns(), "actual_hash_preflight": desc(preflight_path),
        "exact_global29_partition": True, "cohorts": cards,
        "logical_duplicate_bytes_total": sum(card["logical_duplicate_bytes"] for card in cards),
        "physical_reclaim_measured": False, "metadata_normalization_permitted": False,
        "clone_control_bulk_executed": False, "physical_execution_authorized": False,
        "root_review_required_before_any_transformation": True,
        "source_relation": {"fixture_class": "artificial native-entry/persisted recursive stores",
            "known_copy_paths": ["tests/test_e47_native_entry.py:native_fixture -> copy_template",
                "tests/test_e47_validation_entry.py:persisted_fixture -> copy_template -> _persisted_case",
                "tests/ignition_entry_data.py:build_pack -> repo/controls.tar.gz"],
            "historical_factory_sources_bound_by_full05_before_json": True,
            "note": "Full05 before.json pins the actual historical manufactured fixture source. Current mutable fixture helpers are not operational protected pins. No production/native/scientific observations or Q authority are replaced."},
        "limitations": ["Reported st_blocks may include shared extents; no advance physical saving promise.",
            "Each cohort requires its own fresh inspect/control; insufficient control netfree blocks its bulk.",
            "Only OS-assigned provenance VALUE on a replaced new inode may differ; all other held metadata stays exact.",
            "These files are retained closed artificial portable fixture archives; no deletion/disposability claim."]})
    print(json.dumps({"proposal": desc(HERE / "cohort-proposal.json"),
        "cohort_counts": [card["count"] for card in cards],
        "logical_duplicate_bytes": sum(card["logical_duplicate_bytes"] for card in cards),
        "helpers_executed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
