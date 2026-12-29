# External report v5 input contract

This renderer reports retained evidence; it runs no Git, qualification, native preflight or physical arcs. Missing stages remain pending. All descriptors are `{ "path": "/absolute/file", "sha256": "..." }`; optional `bytes` is checked. Each process JSON must retain its actual `argv` (or `args`) list and integer `returncode`.

Run `python -IB render_report.v5.py --make-results /absolute/make-report-input.json --release-results /absolute/release-report-input.json --output-version UNIQUE`. Every output uses exclusive creation; use a new suffix for every revision. Omit either optional input until actual immutable receipts exist.

The Make input retains `state` (`passed`/`failed`), matching boolean `passed`, `portable`, `live`, `wall_s`, `cpu_s`, `maximum_rss_bytes`, `receipt` descriptor, and `source_inventory_verified_after_exit`. Technical qualification cannot become complete without passed Make, a verified receipt, and true after-exit source identity.

The release input has these optional fields, supplied only when their actual artifacts exist:

```json
{
  "qualification": {"path": "/repo/docs/adr/experiments/0460-qualification.json", "sha256": "ACTUAL_SHA256"},
  "publication": {
    "head": "ACTUAL_40_HEX_HEAD",
    "remote": "origin",
    "ref": "refs/heads/dev",
    "head_stdout": {"path": "/external/rev-parse.stdout", "sha256": "ACTUAL_SHA256"},
    "head_process": {"path": "/external/rev-parse.process.json", "sha256": "ACTUAL_SHA256"},
    "remote_stdout": {"path": "/external/ls-remote.stdout", "sha256": "ACTUAL_SHA256"},
    "remote_process": {"path": "/external/ls-remote.process.json", "sha256": "ACTUAL_SHA256"},
    "committed_qualification": {"path": "/external/git-show-Q.stdout", "sha256": "ACTUAL_SHA256"},
    "committed_qualification_process": {"path": "/external/git-show-Q.process.json", "sha256": "ACTUAL_SHA256"}
  },
  "native_preflight": {
    "receipt": {"path": "/external/actual-native-preflight.json", "sha256": "ACTUAL_SHA256"},
    "process": {"path": "/external/actual-native-preflight.process.json", "sha256": "ACTUAL_SHA256"}
  }
}
```

The example is a format template, not evidence. Required command facts are successful `git ... rev-parse HEAD`, `git ... ls-remote ... origin refs/heads/dev`, and `git ... show HEAD:relative-Q-path`. Raw stdout must agree exactly with the retained HEAD/ref and Q bytes. Existing actual process receipts can be adapted into this format without rerunning commands; retain links to the originals.

Q must be canonical project JSON, have the E47 schema and all seven qualification flags, differ from prior E46 Q, and bind exact source181, final03 proposal/runtime and authentic observed input. The renderer describes this as descriptor verification until an actual maintained native-entry preflight succeeds. The preflight process must retain `preflight`, the native-entry module/path and Q path/digest in its actual argv. Its receipt must bind the published HEAD/Q/proposal, report attempted_arcs=0, lifecycle_qualified=true, runtime_owner_required_before_run=true, proposal_admitted=true and retained_execution_authorized=false.

Only all verified stages plus completed Make set `full_qualification_complete=true`. User launch authorization and physical validation remain false in every report. A separate pinned concrete plan and explicit confirmation are still required.
