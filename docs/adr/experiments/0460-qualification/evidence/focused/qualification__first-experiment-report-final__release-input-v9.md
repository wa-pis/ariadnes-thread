# E47 report inputs after actual qualification

This is the current external contract. The original v7 renderer and all v7
outputs remain unchanged. `release-input-v5.md` and the last paragraph of
`../record-process.md` describe the superseded extra user-confirmation workflow.
The new user grant authorizes the full campaign after qualification without
another user confirmation. Technical admission and exact authority still have
to bind the final Q, proposal and launch plan.

At preparation time, portable had completed with 12606 passed, 53 skipped,
532 deselected in 8699.23 seconds, as reported by the parent agent. Live was
still running; neither `../result.json` nor `../after.json` existed. No full
Make pass, final resource total, Q/publication/preflight success is inferred
from that partial status.

`prepare_report_inputs.v1.py` reads retained files and writes one new external
JSON file exclusively. It never launches Make, Git, native preflight, science
or services. It refuses an incomplete/failed Make or missing/nonzero process
receipt rather than synthesizing a passed stage.

The `make` mode requires the actual completed `result.json`, `before.json`,
`after.json`, `started.json`, and hashed Make stdout/stderr. It checks exit 0,
identical frozen before/after state, all 181 proposal source pins, and exactly
two completed pytest summaries. It derives portable/live counts, wrapper wall
time, wait4 CPU and RSS from those files. The elapsed time includes the wrapper's
after-snapshot work; CPU/RSS are child OS accounting, not an independently
sampled process-tree sum or a resource quota.

The `release` mode consumes the actual final Q file and four completed output
directories from `../record-process.py`: HEAD read, origin/dev read, committed-Q
read, and native preflight. Each directory must contain its successful
`process.json` and pinned request/start/stdout/stderr. The adapter checks exact
HEAD/remote agreement, exact committed-Q bytes, and the actual preflight argv
and separate native receipt. `render_report.v9.py` then verifies canonical Q,
all seven qualification flags, exact source181/runtime/proposal/input bindings,
distinct prior-Q identity, actual publication HEAD, and the actual zero-arc
native preflight result. A Q descriptor alone remains pending common admission.

The recorder's allowed committed-Q command uses `git show HEAD:...Q`; v7
expected a literal commit hash in that argv. V9 accepts either spelling and
still requires exact Q bytes, successful HEAD/remote reads and native preflight
bound to that same retained HEAD and Q digest. This is a receipt-format fix,
not an inferred publication success. V8 is preserved as an intermediate renderer.

The release JSON produced by the adapter has these fields:

```text
qualification: {path, bytes, sha256}
publication:
  head, remote="origin", ref="refs/heads/dev"
  head_stdout, head_process, remote_stdout, remote_process
  committed_qualification, committed_qualification_process
native_preflight:
  receipt, process
```

Each evidence value is a descriptor to actual bytes. The separate preflight
receipt is the file named by actual native preflight argv[5], not process.json.
The current expected native command is exactly the pinned Python `-IB -m
space_nav.research_e47.native_entry preflight OUTPUT REPO Q QSHA` command.

`first_proposal_preparation_complete` becomes true only after actual completed
Make and all three release stages pass. `full_qualification_complete` and
`continuous_campaign_qualification_complete` remain false for this source181
first-pair snapshot: later continuous execution still needs its own technical
qualification. User authorization is already true and no further user approval
is required. All report variants continue to state no physical E47 execution,
zero report-time native dispatches and no claimed physical success.

Every input/output path must be a fresh external path. Existing results are
never overwritten. The command sequence is in `final-render-commands-v9.md`.
