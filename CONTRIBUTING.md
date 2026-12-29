# Contributing

Read `AGENTS.md` and `openspec/ROADMAP.md` before changing behavior. This is a
ground-based engineering prototype, not flight-qualified software.

## Environment and checks

Conda is authoritative for Python and all scientific/native dependencies.
Install Miniforge, then follow the environment setup in `README.md`.
`environment.yml` pins direct dependencies; it is not a complete platform-specific
lock file. Do not generate a competing uv or pip dependency lock.

Run `make setup` to create or refresh the environment and editable installation.
Run `make check` before committing. It runs Ruff and both required regression
lanes, using the same pytest options as CI:

```sh
make test-unit     # portable tests, including saved-data arithmetic; no live native access
make test-live     # existing TudatPy/SPICE and native-resource regression
make test-archive  # opt-in exact replay in its historical environment and checkout
```

Override `CONDA` or `ENV` when necessary, for example `make CONDA=/path/to/conda check`.
Without Make, use the pinned environment:

```sh
conda run -n space-nav ruff check src tests
conda run -n space-nav python -m pytest -q -ra --offline
conda run -n space-nav python -m pytest -q -ra -m live
```

The two required lanes together cover all non-archive tests. Plain `pytest -q`
applies no live exclusion and skips `archive` checks by default; existing
platform/dependency skips still apply. Archive
checks authenticate historical machine/build and protected-checkout identities or
require exact old floating-point replay. Use `--run-archive -m archive` in the
matching historical environment and checkout; this maintenance checkout is not
claimed to satisfy those old identities.
They must not be relabeled as passing on another operating system or silently
weakened to make a build green. Portable saved-data validators remain in the
required suite; reading a historical file alone does not make a test archival.

`live` marks existing tests that need TudatPy/SPICE, CSPICE or native resources.
`--offline` excludes them before execution and fails unexpected in-process native
imports/loads instead of silently skipping unclassified tests. This guard is not
a sandbox for arbitrary isolated Python child processes; classify subprocess tests
explicitly. The maintained test policy replaces archival ad-hoc skip scripts.

For focused development, pass a test path to pytest. A focused run does not replace
the required lanes. Test exclusivity on temporary paths and use injected clocks
for artificial deadline checks; repository output history and test order must not
determine whether ordinary regression passes. CI installs the pinned environment
on Ubuntu, checks real TudatPy/SPICE kernel loading and the installed CLI, and runs
both required lanes. It retains separate JUnit reports and the resolved Conda
package list for 14 days. A skipped archive test is not a verified scientific result.

Ruff checks syntax, undefined names, unused imports, and related basic errors.
EditorConfig establishes whitespace conventions. Keep formatting changes limited
to touched code; `moon_to_mars.py` is excluded and must remain byte-for-byte intact.
Static type checking and automatic whole-repository formatting are not enforced.

## Changes and review

CI recovery and concurrent research use a separate full clone and a uniquely
named environment created from the unchanged `environment.yml`. Never refresh
an editable install in the researcher's `space-nav` environment from another
clone. The pinned `tudat-resources2.4` post-link writes under `$HOME/.tudat`,
shared between Conda prefixes. Provision these environments on an independent
runner while research is active; a distinct environment name alone does not
isolate that resource installation. See the observed incident in the recovery
evidence. For example, on an independent runner:

```sh
ENV_CI=space-nav-ci-your-name
conda env create -n "$ENV_CI" -f environment.yml
conda run -n "$ENV_CI" uv pip install --no-deps --no-build-isolation --editable .
conda run -n "$ENV_CI" python -IB -c 'from pathlib import Path; import space_nav; assert Path(space_nav.__file__).resolve().is_relative_to(Path("src").resolve())'
make ENV="$ENV_CI" check
```

CI runs Ruff and independent portable/live jobs. The required final check is
`Python quality and scientific tests`; every required job must explicitly
succeed. Push runs serialize by branch without cancelling a running push;
a newer pending push may replace an older pending one. PR updates cancel stale
PR checks. Manual control runs use their own run ID and are independent of
pushes. CI infrastructure timeouts do not change scientific deadlines.

After changing the workflow, reporting tools or their tests, run the complete
small infrastructure module before dispatching full qualification:

```sh
python -m pytest --offline -q tests/test_ci_observability.py
```

Full history and the historical source objects are checked before testing.
Each lane uploads separate evidence under `RUNNER_TEMP` for 14 days, including
all four real nodeid inventories (all, portable, live and archive), exact SHA/environment/builds, installed CLI
and real native smoke, streamed stdout/stderr, flushed setup/call/teardown and
collection failures, JUnit, result JSON and before/after checkout hashes.
Logs are redacted before publication. Hard cancellation can prevent upload.
The CI collection step verifies that portable and live are disjoint and together
cover the complete inventory. Missing, empty or duplicate inventories, omitted
tests and extra nodes stop the workflow before its lane runs. The archive collection remains
opt-in and is preserved separately; this check does not execute historical tests.
Missing, empty or incomplete mandatory reports fail validation.
Console lines longer than 4,096 characters use numbered `CI console part i/n`
records to keep the runner responsive. Concatenate their payloads and JSON
decode once to recover the exact original line. Artifact streams retain the
complete original nodeids and logs without this transport encoding.

For local observable checks, activate the isolated environment and use an
output directory outside the clone:

```sh
OUT="$(mktemp -d /tmp/ariadna-ci.XXXXXXXX)"
python scripts/ci_runner.py prepare --output "$OUT"
python scripts/ci_runner.py smoke --output "$OUT"
python scripts/ci_runner.py collect --output "$OUT"
python scripts/ci_runner.py lane --lane portable --output "$OUT"
```

Use a distinct `OUT` for each lane. Freeze all checkout files, index and HEAD
until a full lane exits, including documentation edits. On a busy research
host, perform full qualification on a separate runner.
The manual `baseline_ref` input authenticates a historical checkout, collects
all three inventories and runs seven independent first-failure groups, plus
up to seventeen additional groups when their actual nodeids exist
in that checkout.
Optional absence is recorded. This mode is diagnostic-only and deliberately
cannot produce a green qualification.
The optional `verify_make_check` input additionally runs the exact developer
`make ENV=... check` command on the independent quality runner, with its own
frozen-checkout evidence; ordinary runs avoid duplicating the full suites.
See [CI recovery evidence and test mapping](docs/ci-recovery.md).

Use `dev` unless the user specifies another branch. Make small Conventional
Commits (for example `ci: run the pinned scientific test suite`). Do not push
without explicit authorization; the owner has standing authorization for verified
Ariadna stage commits/pushes on dev (see AGENTS.md). Submit a pull request with
the problem, behavior,
and actual verification results; use the repository PR template.

Behavior changes follow the active OpenSpec milestone. Keep at most one active
change and run `openspec validate <change> --strict` before marking it complete.
Repository tooling and documentation changes do not advance scientific milestones
or complete their tasks. Do not modify scientific baselines, tolerances, kernels,
or constants merely to get a green check.

Dependency upgrades must update compatible pins together and run the scientific
parity tests. Explain any numerical impact. Dependabot proposes GitHub Actions
updates weekly; maintain Conda and build-tool pins manually. Actions are pinned
to commit SHAs and CI has read-only repository permissions.

## Maintainer settings

After CI has run successfully on GitHub, configure a branch ruleset for `main`
requiring pull requests and the `Python quality and scientific tests` status check,
blocking force pushes and branch deletion. Require an independent review when
another maintainer is available. These server-side settings are not installed by
committing this repository configuration.

## Research campaigns and process tests

Follow the current OpenSpec campaign and AGENTS.md. Keep executable research
code and regression tests maintained; evidence capsules preserve exact versions
and raw results. A successful synthetic helper test does not qualify the actual
launcher. Exercise the real isolated entry and process chain with artificial
data, including missing imports and post-save failures, before native execution.
Report evidence integrity, prediction quality and target closure separately.
Use one coherent qualification stage and the required test lanes; documentation
reorganization alone needs links, facts, diff and OpenSpec checks, not a new
scientific experiment or repeated successful runtime suite.
