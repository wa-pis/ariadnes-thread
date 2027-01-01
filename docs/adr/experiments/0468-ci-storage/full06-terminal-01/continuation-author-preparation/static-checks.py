"""AST/saved-small-file checks only; never import or call the retention source."""
import ast
import hashlib
import json
from pathlib import Path
import stat

HERE = Path(__file__).parent
REPO = Path("/Users/agrudin/dev/my/ariadna")
WORK = HERE.parent
source = HERE / "retain.py"
tree = ast.parse(source.read_bytes())
plan = json.loads((HERE / "copy-plan.json").read_bytes())
config = json.loads((HERE / "config.template.json").read_bytes())
checks = 0
seen = set()
for row in plan["members"]:
    path = Path(row["source"]["path"])
    assert path.is_relative_to(WORK) and stat.S_ISREG(path.lstat().st_mode)
    assert not any(p.is_symlink() for p in (path, *path.parents))
    assert path.stat().st_size == row["bytes"] < 2_000_000
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row["source"]["sha256"]
    assert row["target"] not in seen and not (REPO / row["target"]).exists()
    assert not path.name.endswith((".zip", ".tar", ".tar.gz", ".bz2", ".sqlite"))
    seen.add(row["target"])
    checks += 6
assert len(seen) == plan["file_count"] == 218
assert sum(row["bytes"] for row in plan["members"]) == plan["total_bytes"] == 1752093
checks += 2
old_path = Path(plan["existing_canonical_packet"]["path"])
assert hashlib.sha256(old_path.read_bytes()).hexdigest() == plan["existing_canonical_packet"]["sha256"]
old = json.loads(old_path.read_bytes())
assert not ({row["source"]["path"] for row in plan["members"]} & {row["source"] for row in old["members"]})
checks += 2
for name in plan["canonical_roots"]:
    assert not (REPO / name).exists()
    checks += 1
imports = {n.names[0].name for n in tree.body if isinstance(n, ast.Import)}
assert imports <= {"argparse", "hashlib", "json", "stat"}
assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr in {"unlink", "rename", "replace", "chmod", "chown", "link", "symlink", "system", "execv"}
               for n in ast.walk(tree))
checks += 2
functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
gates = functions["gates"]
first_need = gates.body[0]
assert isinstance(first_need, ast.Expr) and isinstance(first_need.value, ast.Call)
assert isinstance(first_need.value.func, ast.Name) and first_need.value.func.id == "need"
expression = compile(ast.Expression(first_need.value.args[0]), str(source), "eval")
assert eval(expression, {"config": config}) is False
assert config["root_freeze_released_after_successful_base_retainer"] is False
checks += 4
for key in ("full_result", "owner_completion", "native_terminal", "base_qualification", "base_members", "base_retainer_config"):
    assert config[key]["sha256"] is None
    checks += 1
for key in ("base_retainer_capture", "extra_actor_capture"):
    assert all(value["sha256"] is None for value in config[key].values())
    checks += 1
main = functions["main"]
gate_calls = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "gates"]
writes = [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
          and (n.func.attr == "mkdir" or n.func.attr == "open" and any(isinstance(a, ast.Constant) and a.value == "xb" for a in n.args))]
assert len(gate_calls) == 1 and writes
assert min(n.lineno for n in writes) > gate_calls[0].lineno
assert 'parser.add_argument("--copy", required=True, action="store_true")' in source.read_text()
assert 'paths.add(BASE_DATA + "/" + child)' in source.read_text()
assert 'directory_pathspecs": 0' in source.read_text()
assert 'git' not in imports
checks += 6
for suffix in ("actual-source-review-01.stderr", "actual-source-review-02.stderr"):
    assert any(row["source"]["path"].endswith("derived-full06-selection-q-auditor-independent-source-review-01/" + suffix) for row in plan["members"])
    checks += 1
assert any(row["source"]["path"].endswith("full06-handoff-source-independent-review-01/actual-source-review-01.stderr") for row in plan["members"])
checks += 1
result = {"schema": "ariadna-full06-selected-retention-static-controls-v1", "source": {"path": str(source), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()},
          "checks": checks, "static_checks_passed": True, "selected_file_count": plan["file_count"], "selected_bytes": plan["total_bytes"],
          "template_initial_gate_false": True, "gates_before_all_mkdir_and_writes": True,
          "retainer_source_imported_or_main_executed": False, "canonical_writes": 0,
          "project_native_science_calls": 0, "claims": 0, "actual_full_success_or_retention_verdict": None}
with (HERE / "static-checks-result.json").open("x") as stream:
    json.dump(result, stream, sort_keys=True, indent=2)
    stream.write("\n")
print(json.dumps(result, sort_keys=True))
