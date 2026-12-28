"""Run the added cold monitor/check regression on the existing focused fixture."""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, "/Users/agrudin/dev/my/ariadna/tests")
from test_e46_entry import test_actual_cold_inspect_and_nonclaiming_check_preserve_consumed_audit

base = Path(sys.argv[1])
assert (base / "run-audit.json").is_file(), "The original cold audit must finish first"
started = time.monotonic()
test_actual_cold_inspect_and_nonclaiming_check_preserve_consumed_audit(
    (base / "repo", base / "cold.py", base / "run", base))
print(json.dumps({"passed": True, "elapsed_s": time.monotonic() - started,
                  "reused_fixture": str(base), "new_package_collection": False,
                  "retained_native_dispatch": False}, sort_keys=True))
