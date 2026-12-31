"""Seal an actual original-generation, nonclaiming E47 cold check before edits.

The logical repository is never relocated. Later generations verify the retained
process bytes and source snapshot; they do not reinterpret an old Q as current.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time
from typing import Any

Record = dict[str, Any]
SCHEMA = "ariadna-e47-old-generation-cold-check-v2"
OUTPUT = "ariadna-e47-old-generation-cold-output-v1"
FIRST = "ariadna-e47-first-experiment-qualification-v1"
CONTINUOUS = "ariadna-e47-continuous-qualification-v1"
FIRST_SOURCES = "5cf7123d737fd45e293f722a1b57cba6349876753cfeefbee50239e09565569e"

# Fixed program, not caller-supplied code or a preloaded replacement module.
DRIVER = '''from importlib.abc import MetaPathFinder
import contextlib,io,json,sys
from pathlib import Path
class Guard(MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'tudatpy','spiceypy'}: raise ImportError(fullname)
sys.meta_path.insert(0,Guard())
sys.dont_write_bytecode=True
repo,parent=map(Path,sys.argv[1:])
sys.path.insert(0,str(repo/'src'))
from space_nav.research_e47 import native_entry as entry
assert Path(entry.__file__).resolve()==repo/'src/space_nav/research_e47/native_entry.py'
adapter=entry.NativeBoundary()
before=adapter.inputs(repo)
raw=io.BytesIO()
stream=io.TextIOWrapper(raw,encoding='ascii',write_through=True)
with contextlib.redirect_stdout(stream):
 entry.main(['check',str(parent),str(repo)])
main_raw=raw.getvalue()
main=json.loads(main_raw)
prefix=main if main.get('schema')=='ariadna-e47-progress-v1' else entry.audit(parent,repo,adapter,prefix=True)
assert adapter.inputs(repo)==before
assert not any(n.split('.')[0] in {'tudatpy','spiceypy'} for n in sys.modules)
value={'schema':'ariadna-e47-old-generation-cold-output-v1','entry_path':str(Path(entry.__file__).resolve()),'inputs':before,'main_argv':['check',str(parent),str(repo)],'main_stdout_hex':main_raw.hex(),'prefix':prefix}
sys.stdout.buffer.write(entry.encode(value))
'''


def require(value: bool, message: str) -> None:
    if not value:
        raise ValueError(message)


def encode(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value: object) -> str:
    return hashlib.sha256(encode(value)).hexdigest()


def safe(path: Path) -> Path:
    require(path.is_absolute() and ".." not in path.parts
            and not any(p.is_symlink() for p in (path, *path.parents)), "unsafe old-check path")
    return path


def read(path: Path, *, sha256: str | None = None) -> Record:
    raw = safe(path).read_bytes()
    require(sha256 is None or hashlib.sha256(raw).hexdigest() == sha256,
            "old-check JSON changed during read")
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw, "noncanonical old-check JSON")
    return value


def descriptor(path: Path) -> Record:
    return {"path": str(safe(path)), "sha256": sha(path)}


def pin(raw: Record) -> Path:
    require(type(raw) is dict and set(raw) == {"path", "sha256"}, "old-check descriptor differs")
    path = safe(Path(raw["path"]))
    require(path.is_file() and sha(path) == raw["sha256"], "old-check retained bytes changed")
    return path


def load(raw: Record) -> Record:
    return read(pin(raw), sha256=raw["sha256"])


def files(root: Path) -> Record:
    """Bind every regular parent byte, including tails without promoting them."""
    safe(root)
    require(root.is_dir(), "missing old-check directory")
    result = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink() and (path.is_file() or path.is_dir()),
                "nonregular old-check evidence")
        if path.is_file():
            result[str(path.relative_to(root))] = sha(path)
    return result


def sources(repo: Path) -> Record:
    return {"src/space_nav/" + name: value
            for name, value in files(repo / "src/space_nav").items() if name.endswith(".py")}


def runtime(expected: Record) -> Record:
    """Read exact interpreter and Conda records without scientific imports."""
    packages = {}
    for name, item in expected["packages"].items():
        build = item["build"]
        require(type(build) is str and Path(build).name == build, "unsafe old runtime build")
        path = Path(sys.prefix) / "conda-meta" / (build + ".json")
        packages[name] = {"build": build, "sha256": sha(safe(path))}
    identity = f"CPython {platform.python_version()} ({sys.platform}; {platform.machine()})"
    return {"id": identity, "packages": packages, "python_sha256": sha(Path(sys.executable))}


def custody(root: Path) -> Record:
    """An ordered committed namespace plus all original bytes and seal presence."""
    mapping = files(root)
    events = sorted(name for name in mapping if name.startswith("events/"))
    return {"files": mapping, "ordered_events": events,
            "process_sha256": mapping.get("process.json"),
            "request_sha256": mapping.get("request.json"),
            "base_sha256": mapping.get("base.json"),
            "qualification_sha256": mapping.get("qualification.json")}


def logical_authority(request: Record, repo: Path, parent: Path) -> None:
    """A preserved clone cannot acquire the observed original launch identity."""
    plan = request["ownership"]["plan"]
    native = plan["argv"]
    require(plan["cwd"] == str(repo) and len(native) == 11
            and native[1:5] == ["-IB", "-m", "space_nav.research_e47.native_entry", "run"]
            and native[5:9] == [str(parent), str(repo), str(repo / request["qualification_path"]),
                               request["qualification_sha256"]]
            and native[9] == "--confirmation", "original logical launch identity differs")


def snapshot(repo: Path, parent: Path) -> Record:
    """Only the original, still-unmodified logical repository may produce proof."""
    safe(repo), safe(parent)
    request, base, q = (read(parent / name) for name in ("request.json", "base.json", "qualification.json"))
    qualification = safe(repo / request["qualification_path"])
    logical_authority(request, repo, parent)
    require(q["schema"] in (FIRST, CONTINUOUS)
            and sha(qualification) == sha(parent / "qualification.json") == request["qualification_sha256"]
            and base["manifest"]["qualification_sha256"] == request["qualification_sha256"]
            and {key: base["manifest"][key] for key in ("sources", "runtime")} == q["inputs"],
            "old logical authority differs")
    current = {"sources": sources(repo), "runtime": runtime(q["inputs"]["runtime"])}
    require(current == q["inputs"], "old generation changed before cold check")
    if q["schema"] == FIRST:
        require(len(current["sources"]) == 181 and digest(current["sources"]) == FIRST_SOURCES,
                "first181 generation differs")
    return {"logical_repo": str(repo), "parent_root": str(parent), "inputs": current,
            "qualified_head": request["qualified_head"], "qualification": descriptor(qualification),
            "parent_custody": custody(parent)}


def argv(repo: Path, parent: Path) -> list[str]:
    return [str(Path(sys.executable)), "-IB", "-c", DRIVER, str(repo), str(parent)]


def _write(path: Path, value: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())
    for directory in (path.parent, *path.parent.parents):
        descriptor = os.open(safe(directory), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def produce(repo: Path, parent: Path, output: Path) -> Record:
    """Run real old main(check), with no injectable admission or native dispatch."""
    before = snapshot(repo, parent)
    require(not output.exists() and not output.is_relative_to(repo)
            and not output.is_relative_to(parent), "old-check output must be fresh and external")
    safe(output)
    output.mkdir()
    _write(output / "before.json", encode(before))
    for name, value in before["inputs"]["sources"].items():
        target = output / "old-source" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (repo / name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == value, "old source changed during preservation")
        _write(target, raw)
    _write(output / "qualification.json", (parent / "qualification.json").read_bytes())
    started, usage = time.monotonic(), resource.getrusage(resource.RUSAGE_CHILDREN)
    result = subprocess.run(argv(repo, parent), cwd=repo, capture_output=True, check=False)
    finished = resource.getrusage(resource.RUSAGE_CHILDREN)
    _write(output / "stdout", result.stdout)
    _write(output / "stderr", result.stderr)
    process = {"argv": result.args, "cwd": str(repo), "returncode": result.returncode,
               "executable": descriptor(Path(sys.executable)),
               "elapsed_s": time.monotonic() - started,
               "child_cpu_s": finished.ru_utime + finished.ru_stime - usage.ru_utime - usage.ru_stime,
               "stdout": descriptor(output / "stdout"), "stderr": descriptor(output / "stderr")}
    _write(output / "process.json", encode(process))
    # Failures remain durable, and cannot produce an admitted receipt.
    after = snapshot(repo, parent)
    _write(output / "after.json", encode(after))
    require(result.returncode == 0 and before == after, "old cold process failed or mutated its inputs")
    receipt = {"schema": SCHEMA, "producer_source": descriptor(Path(__file__).resolve()),
        "driver_sha256": hashlib.sha256(DRIVER.encode("ascii")).hexdigest(),
        "before": descriptor(output / "before.json"), "after": descriptor(output / "after.json"),
        "process": descriptor(output / "process.json"),
        "source_root": str(output / "old-source"), "qualification": descriptor(output / "qualification.json")}
    validate(receipt, parent=parent)
    _write(output / "receipt.json", encode(receipt))
    return receipt


def validate(receipt: Record, *, parent: Path, prefix: Record | None = None) -> Record:
    """Verify raw process/tree/Q/custody, never a caller's passed flag."""
    require(receipt.get("schema") == SCHEMA
            and receipt["producer_source"]["sha256"] == sha(Path(__file__).resolve())
            and receipt["driver_sha256"] == hashlib.sha256(DRIVER.encode("ascii")).hexdigest(),
            "unrecognized old cold producer")
    pin(receipt["producer_source"])
    before, after, process = (load(receipt[key]) for key in ("before", "after", "process"))
    require(before == after and before["parent_root"] == str(parent)
            and before["parent_custody"] == custody(parent), "checked parent custody changed")
    q = load(receipt["qualification"])
    source_root = safe(Path(receipt["source_root"]))
    require(sources(source_root) == q["inputs"]["sources"] == before["inputs"]["sources"]
            and q["inputs"]["runtime"] == before["inputs"]["runtime"]
            and runtime(q["inputs"]["runtime"]) == before["inputs"]["runtime"]
            and sha(parent / "qualification.json") == receipt["qualification"]["sha256"]
                == before["parent_custody"]["qualification_sha256"], "old source/runtime/Q identity differs")
    if q["schema"] == FIRST:
        require(len(q["inputs"]["sources"]) == 181
                and digest(q["inputs"]["sources"]) == FIRST_SOURCES, "old first181 snapshot differs")
    else:
        require(q["schema"] == CONTINUOUS, "unsupported old authority scope")
    executable = pin(process["executable"])
    expected_argv = [str(executable), "-IB", "-c", DRIVER, before["logical_repo"], str(parent)]
    require(process["argv"] == expected_argv and process["cwd"] == before["logical_repo"]
            and type(process["returncode"]) is int and process["returncode"] == 0
            and process["executable"]["sha256"] == q["inputs"]["runtime"]["python_sha256"],
            "old cold process operands or return differ")
    value = load(process["stdout"])
    pin(process["stderr"])
    require(value.get("schema") == OUTPUT and value["inputs"] == q["inputs"]
            and value["entry_path"] == str(Path(before["logical_repo"]) /
                                         "src/space_nav/research_e47/native_entry.py")
            and value["main_argv"] == ["check", str(parent), before["logical_repo"]],
            "old cold output identity differs")
    main_raw = bytes.fromhex(value["main_stdout_hex"])
    main = json.loads(main_raw)
    checked = value["prefix"]
    require(encode(main) == main_raw and checked.get("schema") == "ariadna-e47-progress-v1"
            and checked.get("prefix_valid") is True and checked.get("complete") is False
            and checked.get("resume_authorized") is False
            and checked["last_state_sha256"] == digest(checked["last_state"]),
            "old native main/prefix output differs")
    if main.get("schema") == "ariadna-e47-progress-v1":
        require(main == checked, "old main and prefix disagree")
    else:
        require(main.get("artifact_valid") is True
                and all(main.get(key) == item for key, item in checked["summary"].items()),
                "old complete main and prefix disagree")
    events = before["parent_custody"]["ordered_events"]
    committed = [name for name in events if not (Path(name).name.startswith(".tnw-refusal-")
                                                 and name.endswith(".tmp"))]
    require(type(checked["committed_events"]) is int
            and checked["committed_events"] == len(committed), "old committed event count differs")
    request, base = (bound_json(receipt, parent, parent / name)
                     for name in ("request.json", "base.json"))
    logical_authority(request, Path(before["logical_repo"]), parent)
    require(request["qualification_sha256"] == receipt["qualification"]["sha256"]
            == base["manifest"]["qualification_sha256"]
            and {key: base["manifest"][key] for key in ("sources", "runtime")} == q["inputs"]
            and before["qualified_head"] == request["qualified_head"]
            and before["qualification"]["path"] == str(Path(before["logical_repo"]) /
                                                       request["qualification_path"])
            and before["qualification"]["sha256"] == receipt["qualification"]["sha256"],
            "old logical request/base/Q binding differs")
    pin(before["qualification"])
    if prefix is not None:
        require(encode(checked) == encode(prefix), "seed differs from actual old cold stdout")
    return checked


def events(receipt: Record, parent: Path) -> list[Record]:
    """Read only the exact event bytes authenticated by the old cold check."""
    validate(receipt, parent=parent)
    mapping = load(receipt["before"])["parent_custody"]
    result = []
    for name in mapping["ordered_events"]:
        if Path(name).name.startswith(".tnw-refusal-") and name.endswith(".tmp"):
            continue
        raw = (parent / name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == mapping["files"][name],
                "checked event changed during read")
        event = json.loads(raw)
        require(encode(event) == raw, "noncanonical checked event")
        result.append(event)
    return result


def bound_json(receipt: Record, parent: Path, path: Path) -> Record:
    """Authenticate exactly the bytes being decoded, closing a second-read gap."""
    mapping = load(receipt["before"])["parent_custody"]["files"]
    name = str(safe(path).relative_to(parent))
    raw = path.read_bytes()
    require(name in mapping and hashlib.sha256(raw).hexdigest() == mapping[name],
            "checked parent record changed during read")
    value = json.loads(raw)
    require(type(value) is dict and encode(value) == raw, "noncanonical checked parent record")
    return value


def main(argv_input: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv_input)
    require(bool(sys.flags.isolated), "old-check producer requires isolated Python")
    produce(args.repo, args.parent, args.output)


if __name__ == "__main__":
    main()
