# Exact report rendering commands

These commands only adapt/read retained receipts and render external reports.
They are not instructions to publish or start the experiment. Run step 1 only
after the real full Make exits and writes both result.json and after.json.
Run step 2 only after actual Q/publication/preflight evidence exists. Canonical
checkout remains frozen until the parent explicitly ends the freeze.

Use the exact pinned Python below. Bare `python` resolves to an unavailable
pyenv version in this shell. All destinations below are new exclusive files;
if a name has already been used, choose a new suffix rather than replacing it.

## 1. Actual completed full Make

```sh
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/prepare_report_inputs.v1.py make /Users/agrudin/ariadna/e47-implementation-20261229/qualification /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/make-results.actual-v9.json
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/render_report.v9.py --make-results /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/make-results.actual-v9.json --output-version make-v9-campaign-pending
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/review_report.py make-v9-campaign-pending
```

The successful output reports the real portable/live counts and resource
receipt, while absent Q/publication/preflight artifacts remain pending. The
adapter deliberately fails if only portable has completed or the checkout
changed during Make. It does not fabricate a failed-stage report for a failed
Make; retain the failure receipt and report that failure directly.

## 2. Actual Q, publication proof and zero-arc preflight

The four `ACTUAL_*_RECORD_DIRECTORY` arguments below must be replaced with the
real completed recorder directories, not directories containing copied summary
values. Their exact paths cannot be known before those processes run. The Q
path is the planned canonical path; use the actual admitted path if it differs.

```sh
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/prepare_report_inputs.v1.py release --qualification /Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460-qualification.json --head-record ACTUAL_HEAD_RECORD_DIRECTORY --remote-record ACTUAL_REMOTE_RECORD_DIRECTORY --committed-q-record ACTUAL_COMMITTED_Q_RECORD_DIRECTORY --preflight-record ACTUAL_PREFLIGHT_RECORD_DIRECTORY --output /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/release-results.actual-v9.json
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/render_report.v9.py --make-results /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/make-results.actual-v9.json --release-results /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/release-results.actual-v9.json --output-version first-proposal-qualified-v9-campaign-pending
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/first-experiment-report-final/review_report.py first-proposal-qualified-v9-campaign-pending
```

All source181 bytes must still match the retained exact proposal. Any later
production change needs a new appropriately qualified report lineage; do not
relax the source checks to reuse this first-pair report.

The resulting report has `first_proposal_preparation_complete=true` only when
all actual first-proposal gates pass. It does not mark a later continuous entry
qualified, authorize a process by itself, claim an executed arc or require an
additional user confirmation. The already given full-campaign grant and the
concrete machine-readable authority are separate facts.

## Already retained pending report

`first-experiment-report.pending-v9-campaign.md/.json` and its members/review
files were rendered without Make/release inputs. They honestly retain Make
running, Q/publication/preflight pending, no physical execution, and the new
user authorization. V7 and V8 remain unchanged. No completed adapters, Git reads,
native preflight or scientific process were run while preparing this contract.
