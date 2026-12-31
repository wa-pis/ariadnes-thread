"""Read-only CoW03 preparation: exact fixed old files and known process births."""
from __future__ import annotations
import ctypes as c
import datetime
import difflib
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import time

W = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
BASE = W.parent
HELPER = W / "clone-controls-02.py"

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def pin(path: Path) -> dict:
    return {"path":str(path),"bytes":path.stat().st_size,"sha256":sha(path)}

def write(path: Path, value: object) -> None:
    with path.open("x") as stream:
        json.dump(value,stream,sort_keys=True,indent=2)
        stream.write("\n")

class BSD(c.Structure):
    _fields_ = [(name,c.c_uint32) for name in ("flags","status","xstatus","pid","ppid","uid","gid","ruid","rgid","svuid","svgid","reserved")] + [("comm",c.c_char*16),("name",c.c_char*32)] + [(name,c.c_uint32) for name in ("nfiles","pgid","jobc","tdev","tpgid","nice")] + [("start_sec",c.c_uint64),("start_usec",c.c_uint64)]

lib = c.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_pidinfo.argtypes = [c.c_int,c.c_int,c.c_uint64,c.c_void_p,c.c_int]
lib.proc_pidinfo.restype = c.c_int
assert c.sizeof(BSD)==136
known=json.loads((BASE/"qualification-interruption-01/root-observation-01.json").read_bytes())["known_processes"]

def births() -> dict:
    rows=[]
    for old in known:
        pid=old["pid"];seconds=math.floor(old["expected_birth_unix_s"]); expected=[seconds,round((old["expected_birth_unix_s"]-seconds)*1_000_000)]
        value=BSD();c.set_errno(0);count=lib.proc_pidinfo(pid,3,0,c.byref(value),136);error=c.get_errno()
        if count==136:
            current=[int(value.start_sec),int(value.start_usec)]
            same=current==expected
            state="original_birth_alive" if same else "PID_reused_different_birth"
        elif count==0 and error==3:
            current=None;same=False;state="ESRCH"
        else:
            raise RuntimeError(f"unknown process query status pid={pid}, count={count}, errno={error}")
        rows.append({"pid":pid,"expected_birth":expected,"current_birth":current,"same_original_birth_alive":same,"query_returned_bytes":count,"query_errno":error,"state":state})
    assert len(rows)==7 and not any(row["same_original_birth_alive"] for row in rows)
    return {"time_ns":time.time_ns(),"rows":rows,"all_original_births_absent":True,"scope":"proc_pidinfo exact seven known PIDs only; no signals or process enumeration"}

started=time.monotonic_ns()
old=json.loads((W/"clone-plan-02.json").read_bytes())
assert sha(HELPER)==old["helper_sha256"]=="c0c84ade94a4a513f04159f12c414d1d8277097135d64795a9845e38b655565d"
before_births=births();write(OUT/"old-births-before.json",before_births)
spec=importlib.util.spec_from_file_location("cow02_readonly_pin",HELPER);assert spec and spec.loader
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
current=[helper.pin(Path(name)) for name in old["paths"]]
for row in current:helper.verify_payload(row)
prior=json.loads((W/"control-02/result.json").read_bytes())
assert prior["success"] and prior["stage"]=="control" and prior["replacements"]==1 and prior["reclaimed_bytes_observed"]==0
assert len(current)==29 and all(helper.same_identity(a,b) for a,b in zip(prior["after_pins"],current,strict=True))
assert len({r["ino"] for r in current})==29 and len({r["dev"] for r in current})==1
write(OUT/"current-29-pins.json",{"rows":current,"all_match_control02_after_full_identity":True,"expected_payload_sha256":old["expected_payload_sha256"],"expected_payload_bytes":old["expected_payload_bytes"],"all29_hashes_verified":True})
protected=[]
for row in old["protected_pins"]:
    actual=pin(Path(row["path"]));assert actual==row;protected.append(actual)
assert len(protected)==8
full=BASE/"numerical-ci-qualification-20261230-04"
for name,expected in (("intent.json","4de9bb04008847a5b73309e64959bab7eab41596e93d3f24ab0cb0657a130c5a"),("before.json","7f9354e0a3e54ba4b62f96aa89f7f9797eea07c8c81478098047a05e71ae3c54")):
    actual=pin(full/name);assert actual["sha256"]==expected;protected.append(actual)
write(OUT/"protected-current-pins.json",{"original_eight_exact":True,"rows":protected})
failed=Path(old["preserved_failed_attempt"]["temporary"])
assert failed.is_file() and not failed.is_symlink()
write(OUT/"failed01-temp-still-present.json",{"path":str(failed),"size":failed.stat().st_size,"inode":failed.stat().st_ino,"not_opened_for_write_or_deleted":True})
plan=json.loads((W/"clone-plan-02.json").read_bytes())
plan["paths"][1],plan["paths"][2]=plan["paths"][2],plan["paths"][1]
plan["control_target"]=plan["paths"][1]
plan["prepared_time_ns"]=time.time_ns()
plan["protected_pins"]=protected
plan["maximum_candidate_allocated_saving_bytes"]=sum(row["blocks"]*512 for i,row in enumerate(current) if i not in (0,1))
plan["root_review_preconditions"][-1]="Full04 is already active/frozen: never touch its pytest/logs/source/Q. Root must run fresh inspect03/control03 outside sandbox with actual df/Foundation capacity observations; helper control reclaimed_bytes_observed must itself be >=268435456 before bulk03. Zero or insufficient counter forbids bulk without reinterpretation."
plan["prospective_generation"]={"name":"CoW03","preparation_scope":"External preparation only; no clone/control/bulk/fixture mutation executed.","previous_plan":pin(W/"clone-plan-02.json"),"previous_control":pin(W/"control-02/result.json"),"helper_byte_identical_02":True,"exact_path_set_unchanged":True,"ordering_change":"Only original indices1 and2 swapped; anchor index0 unchanged. Previously cloned row1 is now index2, so fresh control uses previously unreplaced row2. Bulk27 includes one already-cloned harmless redundant replacement and26 new operands.","readiness_current_metadata":pin(OUT/"current-29-pins.json"),"old_births_before":pin(OUT/"old-births-before.json"),"minimum_control_reclaim_bytes_unchanged":268435456,"fresh_output_direct_children":[str(W/name) for name in ("inspect-03","control-03","bulk-03")],"never_reuse_02_receipts_for03":True}
assert set(plan["paths"])==set(old["paths"]) and len(plan["paths"])==29 and plan["anchor"]==old["anchor"]==plan["paths"][0]
assert plan["minimum_control_reclaim_bytes"]==old["minimum_control_reclaim_bytes"]==268435456
assert all(not (W/name).exists() for name in ("clone-plan-03.json","inspect-03","control-03","bulk-03"))
write(W/"clone-plan-03.json",plan)
(W/"clone-plan-03-vs02.diff").write_text("".join(difflib.unified_diff((W/"clone-plan-02.json").read_text().splitlines(keepends=True),(W/"clone-plan-03.json").read_text().splitlines(keepends=True),fromfile="clone-plan-02.json",tofile="clone-plan-03.json")))
after_births=births();write(OUT/"old-births-after.json",after_births)
write(OUT/"readiness.json",{"schema":"ariadna-full02-cow03-readonly-preparation-v1","time_ns":time.time_ns(),"elapsed_monotonic_s":(time.monotonic_ns()-started)/1e9,"helper":pin(HELPER),"plan":pin(W/"clone-plan-03.json"),"plan_delta":pin(W/"clone-plan-03-vs02.diff"),"current_29_pins":pin(OUT/"current-29-pins.json"),"protected_pins":pin(OUT/"protected-current-pins.json"),"old_births_before":pin(OUT/"old-births-before.json"),"old_births_after":pin(OUT/"old-births-after.json"),"all29_full_identities_equal_control02_after":True,"all_original_seven_births_absent_before_after":True,"fresh_control_target_is_previously_unreplaced":True,"no_control_bulk_or_clone_execution":True,"no_fixture_canonical_index_Q_raw_payload_writes":True,"outputs03_absent":True,"minimum_control_reclaim_bytes":268435456,"allowed_provenance_change":"Only OS-assigned value change on replaced new inode; no provenance write/restore/removal/disable; all other xattrs/ACL/mode/mtime/flags exact and all unreplaced full identities exact."})
print(json.dumps(json.loads((OUT/"readiness.json").read_bytes()),sort_keys=True))
