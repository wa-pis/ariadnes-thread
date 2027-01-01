"""Read the last fully written passive Full05 observation."""
import json
from pathlib import Path
import re
root = Path(__file__).resolve().parent / "full05-observations-01"
paths = [p for p in sorted(root.glob("observation-*.json")) if (root / p.name.replace("observation-", "resources-")).exists()]
path = paths[-1]
record = json.loads(path.read_bytes())
resources = json.loads((root / path.name.replace("observation-", "resources-")).read_bytes())
raw = resources["raw_samples"][-1]
rows = bytes.fromhex(raw["stdout_hex"]).decode().splitlines() if raw["argv"][0] == "/bin/ps" else []
percent = re.findall(r"\[\s*(\d+)%\]", record["make_stdout_tail"])
print(json.dumps({"observation": path.name, "observed_time_ns": record["time_ns"], "stdout_bytes": record["make_stdout_bytes"], "last_reported_percent_in_tail": int(percent[-1]) if percent else None, "alive_by_pinned_birth": {k: v["same_birth_alive"] for k,v in record["observations"].items()}, "terminal_files": {k:v for k,v in record["files_present"].items() if k in ("result.json", "owner-completion.json", "native-owner-terminal.json")}, "resources_pid_ppid_etime_cpu_percent_rss_kib": [line.split(maxsplit=6)[:6] for line in rows], "admission_or_pass_issued": False}, sort_keys=True))
