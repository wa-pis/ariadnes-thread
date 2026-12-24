# Project Working Rules

## Start here and keep context small

- Read this file and `CURRENT_STATE.md` first, then relevant roadmap sections,
  active requirements and code. Do not repeatedly load historical logs.
- Prioritize one working end-to-end example. Add complexity only for a named
  requirement with measurable benefit; reuse existing code, tools and checks.
- Define the research question and completion criterion before starting. Respect
  the user's resource policy: do not reintroduce research quotas after the user
  removes them. Otherwise state a prospective time/compute budget. Defer work
  that does not unblock the current goal.
- Keep summaries short and detailed evidence in artifacts. Distinguish empirical
  observations, mathematical bounds and assumptions; preserve scientific caveats.
- Update `CURRENT_STATE.md` after a completed unit or material blocker with the
  verified revision/checks, next action and links. Keep it under 60 lines;
  durable rationale belongs in `docs/adr/`, not a growing status diary.
- Read the automation status from `CURRENT_STATE.md` and the latest user instruction.
  Do not reactivate an old schedule implicitly. Pause when user participation is required.
  Use subagents only when explicitly requested by the user.

## Mission and scope

- Build Ariadna, an open, extensible ground-based space-navigation platform with an open specification, reference implementation, and interoperability tests. Moon-to-Mars is the first reference use case; see `openspec/VISION.md`. Do not represent it as onboard or flight-qualified software, an adopted industry standard, or a certified CCSDS implementation.
- Follow the current priority and milestone dependencies in `openspec/ROADMAP.md`. Keep at most one active OpenSpec change and do not implement later-milestone behavior early. Reconcile a changed plan with the active specification before implementation; a roadmap edit cannot relax a scientific gate.
- Explicit user instructions override this file. Otherwise, make reasonable reversible assumptions and continue until the active task is complete.

## Coherent research workflow

- Use one falsifiable question and a complete bounded campaign as the planning unit.
  One accepted design covers its declared implementation, qualification and execution
  phases; routine reversible work within authorization needs no repeated permission.
  Explicitly reserved scientific runs still need the stated authorization.
- Keep current roadmap/proposal/design/tasks short. Replace obsolete current text;
  preserve historical snapshots and anchors instead of appending another diary entry.
  Read historical sections only for a named question. Do not requeue consumed episodes.
- Maintain a reusable research entry and tests in the repository. Archive exact evidence;
  do not make a new chain of ad-hoc adapters the only way to run each experiment.
- Qualify the actual cold-process entry before calling an implementation ready. Inject
  the evaluator/data boundary, not a separate admission path or a preloaded module table.
- Separate artifact validity, process success, predictive quality, target closure and
  physical accuracy. Recovery must preserve failure evidence and cannot repeat a consumed
  scientific phase or turn a failed process into success.
- Use one decision ADR for a consequential campaign/method and one result record for
  its completed or partial evidence. Ordinary import/wrapper fixes use tests and commit
  rationale unless they change scientific scope, acceptance or recovery semantics.
- Preserve resource accounting and all failed attempts. Honor declared budgets
  unless the user changes that policy; record a distinct executable recipe when
  research quotas are removed instead of silently patching old receipts. Integrity
  checks and scientific tolerances remain mandatory regardless of resource policy.

## Scientific contract

- Use SI internally, TDB seconds since J2000, SSB origin, and J2000 orientation.
- Label units, time scale, origin, and orientation wherever state data crosses a public boundary.
- Use TudatPy/SPICE as the authoritative source for ephemerides and gravitational parameters. Missing kernels, unsupported bodies, or uncovered epochs must fail clearly; never fabricate circular-orbit or stale-data fallbacks.
- Require launch-window dates and spacecraft physical parameters explicitly. Do not add hidden scientific defaults.
- Preserve deterministic outputs for fixed scenarios and pinned dependencies. Treat changes to kernels, constants, tolerances, reference values, or scientific baselines as reviewable changes and explain their numerical impact.

## OpenSpec workflow

- Write OpenSpec artifacts in English using the standard `proposal.md -> specs -> design.md -> tasks.md` workflow.
- Every requirement must include at least one measurable `WHEN`/`THEN` scenario. Every implementation task must name its verification.
- Fully specify and implement only the current roadmap milestone.
- Before implementation completion, run focused checks, the complete test suite, and `openspec validate <change> --strict`.
- Before archival, sync delta specs to main specs, rerun strict validation, archive the change, and update `openspec/ROADMAP.md`.

## Implementation

- Prefer the standard library and existing dependencies. Add a dependency only when the active milestone needs it, then pin and verify it.
- Keep Conda authoritative for Python and all native or scientific dependencies. Use the Conda-installed `uv` only for editable installs or pure-Python package operations inside the active environment; do not use `uv lock`, `uv sync`, `uv run`, or `uv venv` in this repository because they cannot reproduce Conda-only TudatPy.
- Install or refresh the editable package with `conda run -n space-nav uv pip install --no-deps --no-build-isolation --editable .` after environment creation or package-metadata changes.
- Keep public APIs and CLI behavior backward compatible unless an accepted OpenSpec change explicitly revises them.
- Keep `moon_to_mars.py` byte-for-byte unchanged and never import it from `space_nav`.
- Keep changes scoped. Preserve unrelated user work and avoid speculative abstractions or future-milestone scaffolding.
- When the user requests subagents, give independent work non-overlapping ownership and review integrated results. Do not delegate by default as a token-saving measure.

## Python code requirements

- Target Python 3.12.14 and the pinned Conda environment in `environment.yml`; keep production modules under `src/space_nav` and tests under `tests/test_*.py`.
- Follow PEP 8 and the existing naming and import style. Do not reformat unrelated code. Give public APIs concise docstrings that state scientific conventions where relevant.
- Give every new or changed function, method, and dataclass field explicit type annotations. Use `Any` only at untyped input, serialization, or third-party boundaries, validate it immediately, and keep each `# type: ignore[...]` narrow and justified.
- Model public scientific values as immutable `@dataclass(frozen=True, slots=True)` records. Enforce invariants at construction, reject booleans where numbers are expected, and reject NaN or infinity before computation or serialization.
- Encode physical units in scientific names, such as `*_m`, `*_m_s`, `*_kg`, `*_rad`, and `*_tdb_s`. Convert once at input boundaries and never silently mix units, frames, origins, orientations, or time scales.
- Keep domain modules free of printing and process exits. `cli.py` renders CLI output and maps expected user errors to exit codes; `explorer_ui.py` renders the explicitly requested Streamlit UI. Raise project-specific errors with field, body, epoch, or candidate context and chain the original exception.
- Catch broad `Exception` only directly around untyped TudatPy/SPICE boundaries that must be translated into domain errors. Never use a bare `except` or silently substitute scientific data.
- Keep TudatPy/SPICE imports and kernel loading lazy so `import space_nav`, CLI help, and scenario validation remain lightweight and deterministic.
- Make results reproducible for identical normalized inputs and the pinned environment: use stable ordering and identifiers, explicit seeds, and injectable clocks or scientific adapters only when tests require them.
- Every behavioral change requires pytest coverage for its success path and relevant boundary or error path. Every new scientific formula or adapter requires an independent oracle, analytic invariant, or direct TudatPy/SPICE parity test with an explicit tolerance and physical units; never loosen a tolerance only to make a test pass.

## Verification

- Before expensive qualification of an epoch-dependent numerical domain, run its
  cheap static checks against authenticated saved retained inputs as well as
  independent artificial cases. Do not invoke SPICE, propagation or an optimizer
  for this static check; synthetic success alone cannot establish retained-domain validity.

- Freeze checkout mutations throughout the full test suite, including docs,
  generated evidence, staging and commits: provenance tests include Git status.
  Save live logs outside the repository and update artifacts after tests exit.

- Group related changes into coherent verifiable units. Use focused checks during
  iteration and the full suite at implementation completion, not every prose edit.
  Documentation-only changes require accurate claims, working local links and a
  clean diff, plus strict validation when OpenSpec is touched. Report explicitly
  when runtime tests were not rerun.
- Run focused tests while iterating and `make test` (both required portable and live lanes, as in CI) before completing implementation work. Exact historical runtime/checkout replay is opt-in; see `CONTRIBUTING.md`.
- Use real SPICE/TudatPy parity checks for scientific boundaries and pure injected tests for deterministic error paths.
- Do not mark an OpenSpec task complete until its stated check passes.
- Report numerical tolerances, scientific limitations, test results, and any unverified assumptions.

## Architecture Decision Records (ADR)

- `docs/adr/` is the sole decision-record directory; do not recreate `docs/decisions/` or a parallel journal. Follow [the ADR workflow](docs/adr/README.md). Write new records in English as `NNNN-short-title.md`, using the next unused number in the existing sequence; never renumber historical records.
- Before changing an architectural choice, read the relevant records in `docs/adr/`; search by topic rather than loading the entire journal. For consequential changes to module boundaries, interfaces, dependencies, data contracts or scientific architecture, create an ADR using `docs/adr/ADR_TEMPLATE.md` in the same change. Record alternatives, trade-offs and revisit conditions; do not invent historical rationale. Routine fixes need no ADR.
- New ADRs must include context and constraints, options considered, decision and rationale, consequences and revisit conditions, and evidence and verification. Include date, scope, measured/base revision, related OpenSpec links, decision status (`proposed`, `accepted`, `rejected`, `superseded`) and separate implementation/verification status. Add each new ADR to `docs/adr/README.md`.
- Keep ADRs and experiment records in the same numbered journal. Decision acceptance is not implementation completion or scientific validation. ADRs cannot override OpenSpec gates or authorize deferred work; reconcile requirements first. Supersede choices with linked new records, preserving original evidence.
- When replacing a decision, create a new ADR with `Supersedes` and mark the old record `superseded` with `Superseded by`. Preserve the old rationale and results. Historical records 0001–0086 may retain their original structures and status wording; do not retroactively label experiments accepted or invent missing alternatives. Retained evidence files are immutable: new results require new artifacts, not overwritten JSON or rewritten provenance.
- Record consequential scientific, performance and architectural decisions in `docs/adr/` using its lightweight record structure. Separate observations, hypotheses and conditional mathematical arguments; link evidence and the measured code revision, including failures and unresolved checks.
- Evidence-only/documentation commits may preserve failed experiments after checking accuracy, links and artifact syntax. Explicitly label incomplete implementation; exclude unverified code and do not treat such commits as satisfying implementation test or milestone gates. Preserve earlier evidence when a later decision supersedes it.

## Git

- Before expensive qualification, query the actual remote branch read-only and record its hash; cached `origin/dev` alone is not evidence that the remote is current. Recheck before publication. If it advanced, preserve both histories and qualify the integrated executable tree rather than carrying an old receipt across changed source pins.
- Work on `dev` unless the user specifies another branch.
- After each completed, verified project stage (implementation, documentation or bounded experiment), create a separate logical Conventional Commit and push it to `origin/dev`; do not accumulate completed stages awaiting another user prompt. Include the stage's relevant tests, OpenSpec/status updates and ADR/evidence when applicable. Do not bundle unrelated or unfinished work.
- Never commit secrets, caches, virtual environments, editable-install metadata, or generated build artifacts.
- The user authorizes stage-by-stage commits and pushes for the whole project. Verify push success and report the commit hash and checks at handoff. If checks fail or push is blocked, report the exact limitation; do not claim completion or bypass checks. Negative experimental evidence may be committed under the ADR rules without claiming scientific success. Do not force-push, rewrite history, delete branches or change remotes without further explicit authorization.
- Leave the working tree clean at handoff, or clearly identify remaining user-owned changes.
