The existing full02 owner preparation is complete for source183 b3e. Its owner
preparer must not be rerun in this directory. Root has copied the exact retainer
48879ade2d74db1f5e3f981d3e88081f1b5068f841669fbd08c99643067152d8 and config
producer 0d04f46e1431959be59575172eae48a130b3ba1e32680915fc3a84474e1ce956
into full02. No full command below was executed by the preparation agent.

Before full, root copies the five staged input files from the external
`docs/adr/experiments/0464` subtree into a fresh canonical directory of that name,
using exclusive creation and checking exact bytes against the staging manifest
and custody originals. All canonical changes must finish before full starts.
Keep the checkout unchanged throughout full.

```sh
e47_python=/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12
e47_full=/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02
"$e47_python" -IB "$e47_full/launch-full-once.py"
```

The launcher observes absent113, bootstraps, proves loaded idle/runs0/no PID, then
kickstarts once. After the actual observer-start receipt appears, use its PID:

```sh
e47_full_observer_pid=$("$e47_python" -IB -c 'import json;from pathlib import Path;print(json.loads(Path("/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-02/supervisor/observer-start.json").read_bytes())["identity"]["pid"])')
"$e47_python" -IB "$e47_full/temporary-idle-sleep.py" start "$e47_full_observer_pid"
```

The power helper checks exact observer identity, PPID1 and argv, then records the
actual PID-bound caffeinate assertion. The earlier saved-only utility caffeinate
processes must already have exited. Observe existing output and exact identities;
do not restart or dispatch another full. After the actual observer exits:

```sh
"$e47_python" -IB "$e47_full/temporary-idle-sleep.py" finish
"$e47_python" -IB "$e47_full/validate-full-for-retention-v2.py" \
  48879ade2d74db1f5e3f981d3e88081f1b5068f841669fbd08c99643067152d8 \
  docs/adr/experiments/0464-qualification \
  docs/adr/experiments/0464-qualification.json
```

Capture actual validator stdout JSON, stderr, exit/raw status and resources in a
fresh external recorder. Its stdout JSON becomes the `owner_verdict` operand.
The validator accepts a loaded completed job with observed exit0, or exact
absent113 with durable observer exit0. It checks full freeze, exact runtime,
portable/live suites and same-generation native packages.

Select actual existing evidence in a fresh specification following
`revision-04/retention-spec.example.json`: actual assembly02, cold01, verifier01,
full02 inventory/review, actual owner verdict, and failure/focused/owner/cold/
runtime artifacts. Only after actual full0/freeze/owner PASS and power cleanup:

```sh
"$e47_python" -IB "$e47_full/prepare-retention-config.py" \
  ACTUAL_SPECIFICATION_JSON FRESH_CONFIGURATION_JSON \
  --final --root-frozen-verdict-confirmed
"$e47_python" -IB "$e47_full/retain-e47.py" FRESH_CONFIGURATION_JSON
```

The final command writes canonical qualification evidence and belongs to root.
This sequence provides pre-execution qualification; it does not physically
validate T2/T3, consume a claim, or close the unreset mission.

Read-only pins observed while preparing this recipe:

- full recorder ba096043bfa81bcdbb0d8dc7f84b44ada4e7956e12d379d7b689b3760ab08cb8;
- supervisor plan f9ede8b57bb9f9928ed608d2c599fec9e3ec51fce7a76c0803db77e772c26b59;
- inventory fc5d800aca8e5c59c179e782b094b58edcdad1364df29ab86e6f8ab8f46fc244;
- canonical lifecycle proof da880cffe15f27b6d593c2ff1f97d4dece2d05fbc0ef99b6dffd7fa5cdff42a4;
- all five full02 wrappers byte-equal final revision04 templates.
