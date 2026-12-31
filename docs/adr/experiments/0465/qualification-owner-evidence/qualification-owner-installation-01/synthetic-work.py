"""Finite diagnostic workload, no scientific imports or authority."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def publish(path: Path, value: object) -> None:
    """Publish one synthetic observation without replacing prior evidence."""
    with path.open("x") as h:
        json.dump(value, h, sort_keys=True)
        h.write("\n")
        h.flush()
        os.fsync(h.fileno())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--chain-child", action="store_true")
    parser.add_argument("--grandchild", action="store_true")
    args = parser.parse_args()
    out: Path = args.output
    child: subprocess.Popen[bytes] | None = None
    prefix = "heartbeat"
    if args.chain_child or args.grandchild:
        role = "grandchild" if args.grandchild else "leaf"
        publish(
            out / ("chain-" + role + "-ready.json"),
            {"pid": os.getpid(), "ppid": os.getppid()},
        )
        prefix = role + "-heartbeat"
    if args.chain_child:
        child = subprocess.Popen(
            [sys.executable, "-IB", __file__, str(out), "--grandchild"],
            stdin=subprocess.DEVNULL,
        )
    start = time.monotonic()
    index = 0
    while time.monotonic() - start < 45:
        publish(
            out / (prefix + "-%05d.json" % index),
            {"index": index, "pid": os.getpid(), "time_ns": time.time_ns()},
        )
        index += 1
        time.sleep(0.2)
    if child is not None:
        child.wait()


if __name__ == "__main__":
    main()
