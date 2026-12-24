# Ubuntu CI recovery

This is the historical recovery report for measured revision `65f476e`.
The separate runtime adoption changes four source files and needs its own
[fresh qualification](ci-followups/adoption.md); the unchanged-source and green
CI claims below apply to the original measured recovery revision.

Integration base: `684f8f5a97c3ad73d42d0c178634a27d6c39f77e` (`origin/dev`,
checked 2026-12-23). This independent full clone uses
`ci/restore-validation-dev-684f8f5`. The original `ci/restore-validation`
branch and its evidence remain based on `1cf7073`; its results are distinguished
below. E44.2 was independently published at `238e523` during those checks; `684f8f5`
adds only research documentation/evidence, with identical source/tests/pins.
Its independently retained E44.3 outcome is not a CI result. This package
preserves its new requirements and all 156 runtime source files, historical
evidence, dependency pins, scientific gates and `moon_to_mars.py`. It neither
changes the research checkout/index/environment/processes/scheduler nor
grants any native-phase authority. Scientific status in `CURRENT_STATE.md` remains upstream's.

Latest checked `origin/dev` is `f78e1ef4ab3d77a6c9d65244a49dd88256b2321e`:
only research documentation/evidence and E45 design/OpenSpec planning changed.
Source, tests, `environment.yml`, workflow and developer instructions are identical
to `684f8f5`. `CURRENT_STATE.md` labels its measured-base research snapshot and
links the [current E45 design-only status](https://github.com/wa-pis/ariadnes-thread/blob/f78e1ef4ab3d77a6c9d65244a49dd88256b2321e/CURRENT_STATE.md).
The new scientific design is not implemented or qualified by this CI package.
[Read-only compatibility](ci-recovery-compatibility.json) checks the complete CI
delta through documentation revision `4db4bb9` in a separate clean full clone of
`f78e1ef`, excluding only the scientific status snapshot. All 590 code entries
match measured `65e2aa3`; all 3,285 upstream research/OpenSpec entries and all 30
upstream changed paths remain preserved. No patch is applied or native test run
in that clone. Strict OpenSpec validation passes there and in the actual CI
checkout; this projection is not an executed integrated qualification.

Heavy and native qualification runs use separate GitHub runners. Local checks
on this integration clone use only bounded pure tests and collection. Creating
a second distinct Conda environment exposed the upstream `tudat-resources`
post-link script's shared `$HOME/.tudat` download. Only this task's own Conda,
shell and download processes were stopped before its sequential extraction
step; no extraction was started or research process stopped. The partial prefix
is used only for pure checks, with its editable import verified against this
clone. It is not claimed to be a complete native environment. No shared kernel
file or partial download is deleted or adopted as qualification evidence.

## Direct evidence and completion status

Linux CI is restored on `65f476e858035df1aef0f2e1c2d58736a951082d`:
[Full acceptance manifest](ci-recovery-current-full-65f4.json) ties the same-SHA
workflow, artifacts, frozen checkout and per-runner environments together.
[24-group / 58-case diagnostics](https://github.com/wa-pis/ariadnes-thread/actions/runs/51435210422)
passed all 24 diagnostic groups / 58 actual cases with zero skips,
failures or errors. [Diagnostic receipt](ci-recovery-candidate-diagnostic-65f4.json).
The new E23 timer target passes; the actual cold continuous positive takes
145.18 s. All 3,897 files/HEAD/status stay frozen, all 156 sources equal the
base and all inventories equal the independent diagnostic runner. Diagnostic
mode remains deliberately red/incomplete. Full live passes all 531 selected
cases: 484 passed / 47 unchanged skips / no failures or errors, in 662.27 s.
JUnit, phase events and exact order agree; all 3,897 files/HEAD/status stay frozen
and all 156 sources equal the baseline. Its job is success, with real native/CLI/
import and history checks passing. [Full live receipt](ci-recovery-live-65f4.json).
Full portable also passes all 11,689 selected cases: 11,636 passed / 53 unchanged
skips (52 archive + one SPK), no failures/errors, in 6,240.76 s (104.01 min).
All selected/start/JUnit/order and all 35,015 unique phase events agree; all
3,897 files/HEAD/status stay frozen and all 156 source bytes authenticate against
both base and measured65f4 Git. [Portable receipt](ci-recovery-current-portable-65f4.json).
[The complete full run](https://github.com/wa-pis/ariadnes-thread/actions/runs/51435138436)
is successful on that same SHA. Exact `make ENV=space-nav-ci-quality check`
returns zero in 7,157.85 s (119.30 min): genuine Ruff, portable 11,636 passed /
53 skipped (6,326.69 s), then genuine live 484 passed / 47 skipped (824.52 s).
CLI, isolated editable import and real standard Tudat/SpiceyPy kernels pass.
All 3,897 files/HEAD/clean status remain frozen; every path and all 156 source
bytes authenticate against the immutable measured Git tree. Its ZIP digest,
CRC and all extracted bytes pass. [Exact Make receipt](ci-recovery-quality-65f4.json).
All four mandatory jobs explicitly succeed; the exact required
`Python quality and scientific tests` gate succeeds as job159014407285.
[Direct gate/API receipt](ci-recovery-gate-65f4.json).
Both diagnostic runners resolved 389 Conda packages rather than c73's 399;
the unchanged `environment.yml` gives the same 12 recorded direct versions and
builds, while transitives such as Matplotlib/PyArrow/Qt changed. The receipt
retains the complete actual build differences. Their explicit lists match each
other (SHA256 `9e3edac094c7279e5d7869945ba2c4d3d53ce4cbde1c938a672c30c2c88a0122`);
older environments are not byte-identical. Full live independently resolved
399 packages (explicit SHA256 `b8493295b32201a5ac66c2703a2a108be3bb50fdfdaf4a91fd96ac002dd59452`),
so even these same-SHA jobs have different transitive resolutions. Its actual
build list/differences and the [diagnostic preflight](ci-recovery-diagnostic-live-65f4.json)
are preserved. Full portable independently has the same 399 builds and byte-identical
explicit list as full live. Exact Make's own measured quality environment is
389 packages with the byte-identical diagnostic explicit list (`9e3edac...`);
both actual resolutions pass complete required tests. The recorded direct
versions/builds are unchanged; full package lists and differences remain separate.
[Current status](ci-recovery-current-validation.json) records complete verified
Linux acceptance. This timer repair changes no nodeid, marker, production
source, cap or clock.
All 156 runtime sources remain unchanged. Later evidence-only commits are not
a new scientific qualification. [Exact-SHA OpenSpec/diff validation](ci-recovery-static-65f4.json)
passes with all 3,897 files/HEAD/status/index frozen in a new full independent
clone. [Current read-only compatibility](ci-recovery-compatibility-65f4.json)
checks the entire base-to-65f4 patch except the scientific status snapshot against
latest dev `f78e1ef`: all 590 code entries equal the measured candidate, all 156
source entries equal base/dev, and all 3,285 upstream research/OpenSpec entries
plus CURRENT_STATE and all 30 changed upstream paths are preserved. No patch
is applied; this projection is not an executed integrated qualification.
[Independent final candidate audit](ci-recovery-independent-audit-65f4.json)
confirms every original node and all 150 supplied failure positions remain in
their required lanes, with original positive ABI guards and protected inputs
preserved. The subsequent complete lane/macro/gate receipts above close Linux
acceptance independently of that earlier static audit.

The preceding `c73ef7a425c5f14e03d75b72dd5ca759aac3ca80` measurements remain separate:
[full portable/live/exact Make](https://github.com/wa-pis/ariadnes-thread/actions/runs/51418447545)
is now completely successful, with all four mandatory jobs and the exact
`Python quality and scientific tests` gate green. Its full portable selected
all 11,689 cases: 11,636 passed / 53 unchanged skips (52 archive + one SPK), no
failures or errors, in 8,137.40 s (135.62 min). All start IDs, JUnit, phases,
selection/order and completion checks agree; all 3,883 files/HEAD/status stay
frozen, all 156 sources equal the baseline. Its actual resolution is 399
packages; all three inventories match its other runners byte for byte.
[Portable and gate receipt](ci-recovery-current-portable-c73e.json).
All 23 diagnostic groups / 57 cases also passed without skips, with the
diagnostic contract deliberately red/incomplete.
[Diagnostic receipt](ci-recovery-candidate-diagnostic-c73e.json). Full live passed
all 531 selected cases: 484 passed / 47 unchanged skips / no failures or errors,
in 839.08 s. JUnit, phases and exact node order agree; all 3,883 files, clean status
and HEAD remained frozen, and all 156 runtime sources equal the baseline. Its real
native smoke, installed CLI, import and four-revision/21-path history checks passed.
[Live receipt](ci-recovery-live-c73e.json), [archived status](ci-recovery-c73e-status.json).
Its exact `make ENV=space-nav-ci-quality check` now passes completely:
Ruff, portable 11,636 passed / 53 skipped (5,537.83 s), then genuine live
484 passed / 47 skipped (684.37 s). Total macro 6,230.65 s, return code zero;
all 3,883 files/HEAD/clean status remain frozen and all 156 sources match c73.
[Exact Make receipt](ci-recovery-quality-c73e.json). This positive belongs to
c73; its independent mandatory portable/gate receipts above establish that
revision's full Linux result. It does not qualify the new65f4 test revision.
[Read-only compatibility proof](ci-recovery-compatibility-current.json) checks the
complete c73 patch against `f78e1ef` in an untouched full clone.
[Exact-SHA static acceptance](ci-recovery-static-c73e.json) passed strict OpenSpec
and `git diff --check` at detached c73, with all 3,883 files, HEAD, clean status
and index unchanged. [Independent requirement audit](ci-recovery-independent-audit-c73e.json)
and [node preservation](ci-recovery-node-preservation-c73e.json) confirmed all 150
positions from the supplied failed-run index remain required portable. They
establish no unexecuted historical/native qualification.

Completed e6 exact Make exposed one new timer-test failure alongside the two
already repaired infrastructure tests: 11,631 passed / three failed / 53 skipped,
in 6,646.62 s; Make returned 2 after 6,651.29 s and did not run live. CLI/native
smoke/Ruff passed and all 3,880 files/status/HEAD remained frozen.
[Complete failed receipt and first traces](ci-recovery-quality-e6c2.json).
The E23 test caught its expected TimeoutError and found the claim, then failed
reading the absent completion. Its original caught traceback, source-entry
state and host load were not recorded; the actual interruption site is unknown.

A controlled original-writer experiment with a declared two-second post-claim
tail reproduces that exact missing-completion pattern under the real 30 ms
guard, with zero source entries. This establishes a reachable fixture boundary,
not the original remote interruption site. Only that test's manufactured claim
metadata now uses canonical bytes and exclusive real file creation without
fsync; every other write retains the original durable writer. The actual source
read is explicitly reached with an active one-shot SIGALRM. The real watchdog,
30 ms cap, 0.5 s wall assertion, two-second block and all six original assertions
remain; all other test functions are unchanged. Both timer tests pass in 0.15 s,
and all 26 infrastructure tests pass in 3.70 s. [Bounded proof](ci-recovery-claimed-source-timer.json).
This repair requires fresh complete remote acceptance.

Completed `65e2aa3` portable selected all 11,683 cases: 11,603 passed,
27 failed, 53 skipped, zero errors, in 5,116.55 s. All phases/JUnit/order and
the 3,866-file snapshot are complete/unchanged. Its 27 failures have the already
repaired isolation, exact-source-refusal, stale-timeout and first-traceback
synchronization causes. [Exact receipt](ci-recovery-current-portable-65e2.json).
The [aggregate completed-run receipt](ci-recovery-portable.json) now preserves eight
complete required portable and nine complete Make-portable attempts: 48 distinct
failed nodes in required runs, 72 including Make. Two earlier diagnostic first
failures remain separately scoped. Every failed group has a focused repair; the original derived child exception remains unavailable.

The preceding e6 revision passed all 19 diagnostic groups / 51 cases and full
live (484 passed / 47 unchanged skips; 838.46 s), with 3,880 files frozen and
all 156 runtime sources unchanged. [Diagnostic receipt](ci-recovery-candidate-diagnostic-e6c2.json),
[live receipt](ci-recovery-live-e6c2.json). Its full required portable selected
all 11,687 cases: 11,633 passed / one failed / 53 skipped, zero errors, in
5,974.93 s. Its sole failure is the infrastructure selftest's stale literal
120-minute expectation against the measured 150-minute workflow budget, now
fixed in c73. There is no derived-clock or first-traceback failure in this
attempt. All phases/JUnit/order and the 3,880-file checkout are complete/frozen;
all 156 runtime sources still equal the base. [Portable receipt](ci-recovery-current-portable-e6c2.json).
Its full acceptance is not claimed. The following earlier attempts are retained
as evidence before later repairs.

The current candidate also repairs two infrastructure selftests and manufactured
failed-audit clocks exposed by completed full runs. The timeout guard now
expects the actual measured 150-minute portable budget. The first-traceback
test waits for, and explicitly asserts, the real later-test start in console;
its original running-process, traceback, phase and nonzero-exit assertions
remain. All 26 infrastructure tests pass after the change. The synchronization
race is observed both locally and in the completed `65e2aa3` full portable run.
[Infrastructure proof](ci-recovery-observability-repair.json).

The cd90 exact Make run exposed 19 sensitivity-derived failures. Its original
child stderr was not retained. A separate controlled cold run at manufactured
seed `8185.385673828` reproduces the genuine reader's exact refusal:
`E22: original failed audit evidence required`. Both manufactured 60-second
spans overflowed to `60.00000000000091`. Constructing each synthetic deadline
inward from its own start gives `59.99999999999909`; the actual cold derive and
audit then pass all original assertions. All 36 tests in that module pass,
including two strict-consumer boundary cases. All 90 original assertions and
all nonfixture test bodies remain. Real parent/child clocks, limits, archived
runtime sources and strict readers are unchanged. This controlled reproduction
does not recover the missing original child exception.
[Fixture proof](ci-recovery-derived-clock-repair.json).

New collections contain 11,689 portable / 531 live / 52 archive. Existing nodes
retain their lanes and order. The current diagnostic recipe has 24 groups / 58
cases, including the actual derived cold positive, boundary negatives and the
two repaired infrastructure tests. Focused diagnostics alone cannot establish full acceptance.

An earlier completed diagnostic/live measurement is
`65e2aa3d3ab38130bf724fe92693b9878e815a6c`; the new checkpoint test-boundary
fixes below required fresh complete acceptance, recorded separately above. The same-SHA
[diagnostic run](https://github.com/wa-pis/ariadnes-thread/actions/runs/51395946236)
passed all eleven target groups (22 executed cases, no skips or failures),
including the actual cold continuous positive (158.979 s), all five E23 cases,
both E24 cases, the restored terminal case and all four checkpoint groups.
Its inventories are 11,683 portable / 531 live / 52 archive; all original nodes
retain relative order. All 156 runtime source files equal the `684f8f5` baseline;
all 3,866 files, HEAD and clean status stay frozen. Four historical revisions
and all 21 required `SHA:path` objects pass preflight.
[Passing diagnostic receipt](ci-recovery-candidate-diagnostic-65e2.json).
Diagnostic mode is deliberately red/incomplete and cannot establish full acceptance.

The preceding [88b2 diagnostic](https://github.com/wa-pis/ariadnes-thread/actions/runs/51391425481)
retains two real failures: E23 `[zero]` producer-audit admission and E24 `[None]`
on-time E23 receipt admission. Its other nine groups passed. The unprinted
producer clock words remain unknown; the independently controlled reproduction
is distinguished from that observation.
[Earlier failure receipt](ci-recovery-candidate-diagnostic-88b2.json).
The repaired artificial callers now end before every original phase cap;
the actual cold commands, source/hash joins, strict consumers and clocks remain.
The original overflowing producer receipt is still explicitly refused by the
unchanged auditor. The separate [0003 patch and proof](ci-followups/0003-parent-phase-deadlines.md)
address production constructors without applying any protected source changes.

The [full 65e2 run](https://github.com/wa-pis/ariadnes-thread/actions/runs/51395928114)
completed with failure. Its quality job passed Ruff, editable import and installed CLI,
then the real native smoke aborted before `make check`: the official Tudat
resource download reset (curl 56), extraction reported unexpected EOF, and
`gaussianNodes.txt` was missing. Conda had returned success; native preflight
correctly failed closed with return code -6. No Make or scientific tests ran
in that job. Its [failed setup receipt](ci-recovery-current-quality.json) and
artifact remain preserved. GitHub rejected one targeted job rerun while the
workflow was active; no new attempt was created. That attempt did not establish
full acceptance. [Current acceptance status](ci-recovery-current-validation.json).

The full live job in that same `65e2aa3` run now passes: all 531 selected cases
finish in 791.56 s, with 484 passes / 47 unchanged skips / zero failures or
errors. Actual selected order, every phase report and JUnit agree. All 3,866
files, HEAD and clean status remain identical; all 156 protected source hashes
match `684f8f5`. Installed CLI, isolated import, actual standard Tudat kernels,
SpiceyPy and all historical objects pass. The 47 skip reasons, guards and
checkpoint-native body are unchanged from the current upstream base.
[Final measured live receipt](ci-recovery-final-live.json) preserves the exact
selected nodes, skip reasons, artifact digest and verification. That live-only
result did not establish full acceptance.

The earlier [current-base full portable run at cd90abf](https://github.com/wa-pis/ariadnes-thread/actions/runs/51381769636)
completed all 11,676 selected/JUnit cases in 5,389.74 s: 11,581 passed,
42 failed, 53 skipped (52 archive plus the unchanged SPK skip), no errors.
All phases/order and the 3,862-file snapshot are complete/unchanged; all 156
runtime sources equal `684f8f5`. Seventeen failures have the structural causes
already repaired after that revision. Twenty-five additional failures expose
two test-boundary problems still present in `65e2aa3`:

- Twenty-four direct-main cleanup/cancellation cases fail at the real
  `ladder_entry.main` isolation guard, before the intended fault. They now run
  the exact same parameterized body in genuine `-IB` Python. All five bodies,
  parameters, exception-identity assertions and 28 original assertions remain
  unchanged. Each child must report exactly one passing JUnit case, with no
  skip/error, and its reporting/cache/temp paths cannot overwrite the outer
  lane. A real ordinary-Python negative still requires exit 2 before admission.
- The cancellation collector's byte assertion is rewritten by pytest, which
  appends hash-comparison detail to the otherwise exact refusal. An explicit
  `if`/`raise AssertionError(name)` preserves the identical byte predicate,
  exception type and intended message. Three artificial-prefix cases verify
  matching/changed/missing behavior without changing the global prefix. The
  original cancellation body and all eight assertions remain unchanged.

[Exact cd90 receipt and first tracebacks](ci-recovery-current-portable-cd90.json)
preserve the distinction. All 25 isolation controls have passing focused
reports across bounded groups; four ordinary-outer representatives also pass
with intact outer reporting. The first 25-second aggregate check was interrupted
by its own supervisor and remains incomplete; its interrupted body is never
counted as a pass. The remaining cases were checked independently in two bounded
groups. [Pure proof and collection receipt](ci-recovery-checkpoint-pure.json)
records those limits and the source-cancellation proof. No native qualification
is claimed from them.

The checkpoint-only collections were 11,687 portable / 531 live / 52 archive, with no lost old
nodeids or order changes versus measured `65e2aa3`. Four required controls are
added: one matching positive and three explicit refusals. Diagnostics retain
the original groups and append these
eight newly relevant groups only where actually collected: 19 groups / 51
cases at the e6 checkpoint revision. Those groups subsequently passed; its
failed full attempts are preserved above. The failed preflight job at `65e2aa3`
was not rerun: subsequent test/tooling revisions received their own full runs.

The original [689](https://github.com/wa-pis/ariadnes-thread/actions/runs/51284593569)
and [690](https://github.com/wa-pis/ariadnes-thread/actions/runs/51288837653)
logs stop inside portable tests and retain no first traceback or JUnit.
The supplied 150-position reconstruction is a search index, not direct
exception evidence. The [629 job](https://github.com/wa-pis/ariadnes-thread/actions/runs/49672645195/job/153000614680)
has direct `FileNotFoundError` evidence for test writes under `/private/tmp`.

[Fresh Linux baseline](https://github.com/wa-pis/ariadnes-thread/actions/runs/51360699395)
uses unchanged `1cf7073` plus external reporting tools. Both Ubuntu runners
record identical genuine collections: 11,283 portable, 530 live and 42 archive.
All seven independent diagnostic groups completed; before/after checkout
snapshots are identical. Its diagnostic mode is deliberately incomplete/red.
The earlier baseline and initial workflow syntax rejection at `b47cabd` remain
preserved; `e8b13c5` moves runner path initialization into a step.
Those focused local passes did not establish full Ubuntu qualification;
subsequent full measurements are recorded separately above.

The [complete old-base portable run at `e2ebe1d`](https://github.com/wa-pis/ariadnes-thread/actions/runs/51367709574)
finished all 11,383 selected/JUnit cases in 5,077.15 s: 11,314 passed,
19 failed and 50 skipped (49 archive plus the unchanged static-SPK-reader
platform skip). All phases/order were complete and all 3,812 checkout files,
status and HEAD stayed identical. The [durable portable receipt](ci-recovery-portable.json)
also preserves all complete failed developer-Make portable attempts and the
other full required portable run at `1d63724`. Failed Make jobs stopped at
nonzero portable, while the passing macros above separately executed live. Its first
unresolved failure is the archived loader's pinned old test-file hash; the
other failures are six mocked interpreter cases, seven synthetic continuous
lock paths, one old absolute qualification-data path and two stale synthetic
elapsed records. These are direct full-suite results beyond the old 61% gap.
The other full required run has 19 failures with two different actual alarm
failures in place of the two retiming failures: E24 construct's 0.5 s cap
expires before parent readback; orbit's 0.15 s alarm interrupts metadata fsync
before mocked worker startup. There are 21 unique failed nodeids across the two
required portable runs, and 25 across the six original-base complete records.
The additional four are the already repaired initial interpreter-prefix
assertions in `earth_coast_study` and `long_b_study` (both parameterizations).
Different timing outcomes are preserved separately. The later cd90 run adds
25 distinct cases: the current totals are 46 across all completed required
portable runs and 50 including the completed developer-Make portable attempts.

Measured complete Ubuntu portable runs span 5,077–8,078.18 s (about 85–135 min)
before the restored continuous positives. Portable infrastructure timeout is
therefore 150 min with a 180 min job (preparation/upload margin); exact Make
remains 180 min on its independent 210 min quality job. Live stays 60/90 min.
No scientific or test alarm/deadline cap changes.

The [untouched current-dev baseline](https://github.com/wa-pis/ariadnes-thread/actions/runs/51381788082)
records 11,557 portable / 531 live / 43 archive, all four checkpoint groups,
all 156 unchanged source hashes and frozen 3,840-file snapshots. Of its eleven
independent groups, eight fail, two pass and the old terminal node is skipped
under upstream's archive marker; that skip is not a historical positive.
[Current baseline receipt](ci-recovery-current-baseline.json) preserves exact
commands, first tracebacks, package builds and actual collection comparisons.

The [current-base full live job at `cd90abf`](https://github.com/wa-pis/ariadnes-thread/actions/runs/51381769636)
completes all 531 selected cases in 839.67 s: 484 passed / 47 skipped / zero
failures, errors or incomplete nodes. JUnit and actual selected order match;
all 3,862 files/status/HEAD stay frozen and all 156 source hashes match `684f8f5`.
CLI, native smoke, import isolation and historical object checks pass.
The original 46 live skips are unchanged; the additional upstream checkpoint
ABI skip and its complete native body/marker remain unchanged.
[Earlier current-base live receipt](ci-recovery-current-live.json) is separate
from the subsequent complete qualification receipts above.

| Baseline group | Direct first result |
| --- | --- |
| A-9 | `ValueError: unexpected fixed-origin admission schema or runtime` |
| E43 | History checks pass; `ValueError: E37: E43 installed source or binary changed` |
| Orbit | `FileNotFoundError` opening the production `/private/tmp` lock |
| Common entry | Setup refuses `precision campaign explicit new runtime inventory` |
| Continuous | Setup cannot write the artificial basis marker under `/private/tmp` |
| E23 | All five actual parameterizations pass in this baseline |
| E24 | Both actual parameterizations pass in this baseline |

The clock defect was reproduced separately under controlled fractional clocks;
it was not observed in this particular Linux baseline. Environment/import,
installed CLI and real native smoke checks pass before these diagnostics.
The [durable baseline receipt](ci-recovery-baseline.json) records exact commands,
first tracebacks, package builds, inventory hashes and unchanged snapshots.
The [live failures, success and unchanged existing skip inventory](ci-recovery-live.json)
preserve that complete Linux live evidence separately from subsequent portable/Make acceptance.

## Repairs and test mapping

Every original nodeid from `1cf7073`, including parameterizations, remains in
its original required lane; no existing test moves to archive. The integration
also retains every new `238e523` nodeid, its actual assertions and genuine
native controller/coast body. The original terminal saved-data node is restored
to the required portable lane from the later upstream archive classification;
its strict positive is preserved separately. Additional opt-in strict
historical positive cases preserve genuine historical admission.
Conditional assertions compare the authenticated recorded runtime or actual
installed bytes, and demand the exact original rejection on incompatibility;
they do not skip a platform or replace the runtime identifier.

| Original nodeid or family | Required checks after repair | Additional positive path |
| --- | --- | --- |
| `test_e37_a9_transfer::test_cold_saved_entry_and_unqualified_run` | Same node: actual admission or precise runtime refusal, pinned A-9 arithmetic, unqualified-run refusal | `test_historical_ci_admission::test_actual_cold_saved_entry_accepts_fresh_artificial_data_boundary[E37]`; strict historical positive `[E37]` |
| `test_e38_mars_approach::test_archive_tangent_and_cold_unqualified_dispatch`, `test_archive_phase_mass_and_resource_drift` | Same nodes: immutable context/tangent/phase/mass/resource assertions and strict real admission | Artificial cold saved `[E38]`; strict historical positive `[E38]` |
| `test_e39_mars_capture::test_archive_and_cold_unqualified_entry`, `test_bounded_order_same_cutoff_and_no_fallback[...]` | Same nodes and all four variants: authenticated state links, order/cutoff and original negative paths | Artificial cold saved `[E39]`; strict historical positive `[E39]` |
| `test_e40_seam::test_cold_saved_domain_and_unqualified_run`, `test_duration_changes_actual_epoch_and_carried_mass`, `test_cold_gate_audits_first_refusal_and_denies_an_extra_pair` | Same nodes: original seam, epochs, mass and actual gate/audit; explicitly named artificial data boundary when historical admission is incompatible | Required artificial cold gate; strict historical positive `[E40]` |
| `test_native_terminal_workflow::test_retained_terminal_saved_admission_is_cold_and_native_free` | Same node: pinned archive/history, current source compatibility, original plan, actual cold installed-byte admission or exact first refusal | Required actual cold artificial terminal saved entry; `test_strict_historical_terminal_saved_positive` |
| `test_native_epoch_workflow::test_saved_admission_keeps_case39_and_historical_center_separate`, `test_manufactured_native_two_arc_entry_and_independent_audit` | Same two **live** nodes: authenticated E42 custody, original plan, genuine unarmed native two-arc propagation, exact actual clock/CaptureSession admission or refusal; no publication after refusal | Original complete positive automatically runs on a genuinely qualified backend; two additional strict historical positives force it. Existing required `test_native_epoch_entry::test_actual_cold_entry_two_arcs_preflight_and_saved_only_audit` separately proves the cold artificial data/evaluator path |
| Precision → step → common-entry → cutoff → departure fixture chain | Same nodes and assertions; newly generated artificial ancestry, full current paths/hashes and artificial prior qualification | Two roots, duplicate basenames, changed/missing/duplicate/escaping/linked source negatives |
| Orbit/continuous/span/epoch/continuation/padded/locality families | Same nodes; per-fixture marker/output paths; actual synthetic cold CLI with only lock directory relocated | Real cross-process same-key/different-`TMPDIR` conflict, independent keys, release and `O_NOFOLLOW` symlink refusal |
| E23/E24 fixture consumers | Same nodes; representable artificial request deadline rounded inward; exact binary clock ticks for artificial audit records | Limits 60/120/150/180/420, exact cap and both adjacent floats, expiry and original overflowing request refusal |
| Earth-coast, long-B, post-cutoff and split-coast mocked parent launchers | Same ten parameterized nodes; explicit artificial interpreter path, asserted at the mocked child boundary | Four required exact wrong-environment-name refusals before output or dispatch |
| E44 checkpoint contract/native/terminal saved admission | Original new nodes: authenticated design, pinned base/history, retained 25 segments and exact actual installed-prefix refusal or success; original source-domain denial for consumed E43 | Three strict checkpoint positives require the real historical installed prefix; the artificial cancellation retains its actual entry/control flow with only its named installed-data boundary injected |
| Extension/post-cutoff archived metadata and preparation | Same three nodes: exact current-root old-test-pin refusal plus original positive loaders/arithmetic on authenticated historical temporary input view | Only the old `test_long_b_study.py` operand comes from immutable `1cf7073`, checked against its unchanged archived SHA; missing Git object and altered blob refuse |
| Published SSB data-domain join | Same node/qualification-file digest; decoded temporary prior path points to byte-identical tracked 0404 data | No retained file or historical qualification pin rewritten; current qualification still not granted |
| Artificial E29 delayed-tail recovery | Same two nodes and recovery/first-error assertions; recompute stored elapsed values from retimed endpoints | Original stale row duration still triggers the unchanged exact auditor refusal; no cap or tolerance relaxed |
| E24 parent readback / orbit worker-start alarm | Same five parameterized nodes and original assertions; explicit artificial worker receipt boundary or nondurable temporary protocol metadata writer removes unrelated startup/fsync latency | Real SIGALRM, 0.5/0.15 s caps, parent hash/receipt joins, alarm restoration and untouched full cold positives remain; no later phase dispatch |

Names in this table abbreviate the `tests/` prefix and `.py` suffix. The full
parameterized before/after inventories in CI artifacts are authoritative.
New current-runtime TNW controls reject changed runtime, profile, state and
digest through a real cold auditor. E43 negatives separately exercise altered
retained archive, unavailable Git object and altered artificial kernel bytes.
Synthetic successes are labeled and never described as A-9 or case39 replay.

The E44 helper returns authenticated `historical_clock` data, never native clock
authority. Current E41 source compatibility is still actually checked. Current
E43's extra checkpoint source paths remain explicitly ineligible under its
unchanged source-domain rule; they are not added to `ALLOWED` or passed to a
production admission path. The required cold child first executes unchanged
admission and checks its exact first refusal when the recorded installed
prefix/binary is unavailable. The original complete positive automatically
executes when those genuine requirements hold; separate archive positives force
that expectation. No recorded prefix, hash, qualification or `runtime_id` is
rewritten. The new native live body retains its manufactured nonzero thrust,
mass law and analytic force-free coast; its original platform guard is unchanged.

The candidate preflight adds the E44 base `c51cfc7` and its five
`base_source_sha256` paths to the original two Git revisions and 15 paths.
The follow-up additionally checks `1cf7073:tests/test_long_b_study.py` explicitly:
four revisions / 21 paths, with no invented design pin field. Its archived hash
is `6577193b2f68a83c18bad6aa194ca0b93f59c4bfb7202a5670d0bd5a9bed3544`.
Baseline diagnostics keep the seven core groups and add up to four checkpoint
groups only when present in the measured real collection; optional absence is
recorded, never substituted for completion of either mandatory full lane.

## Verified local observations

- Reporting: 19 artificial checks pass, including first call/setup traceback
  before a later test finishes, collection failure, interruption, unchanged
  collection/order, exact nonzero exit preservation, fail-closed reports,
  real miniature Makefile acceptance/mutation controls and structured artifact
  redaction, including JUnit. A real collected nodeid is 2,000,063 bytes; bounded
  URL matching and quiet console collection avoid quadratic reporting cost.
  All three real collections then complete in 8.759 s without losing nodeids.
  Long runtime console lines are additionally encoded into numbered parts of
  at most 4,096 characters; concatenating payloads and JSON decoding recovers
  every original character. Raw artifact streams stay unchanged. Actual 2 MB
  nodeid and four-byte Unicode/error controls pass; the final three collections
  take 8.96 s (11,363 portable / 530 live / 47 archive).
- Integration-only pure checks: 25 reporting/history controls pass in 3.41 s;
  92 checkpoint controls pass in 0.93 s (six deliberately deselected); eight
  terminal checks pass in 3.20 s (three deliberately deselected). Deselected
  actual historical-prefix admissions were not executed on the research host.
  These focused results do not replace either complete Linux lane.
  Follow-up checks: 26 reporting/history controls pass in 4.18 s; thirteen
  launcher/historical-input cases pass in 2.93 s; ten fixture checks pass in
  0.63 s. Two constructed lock/retiming controls pass in 0.075 s. All original
  129 assertion conditions in continuous/precision/restart remain. Their heavy
  full cold chains are deliberately deferred to independent GitHub runners.
  The four original E24 parent-readback phase cases pass in 3.02 s, with real
  SIGALRM interrupting the original 0.7 s read. The original orbit worker-start
  alarm case passes in 0.26 s. Both independent reviews preserve every original
  assertion and the real parent alarm path; only named artificial boundaries
  change. Follow-up genuine collections add five required controls to `cd90abf`:
  11,681 portable / 531 live / 52 archive, all return zero, no removed node or
  order changes. The two alarm edits keep all nodeids and markers unchanged.
  Genuine candidate collections at base `684f8f5` return zero for all three
  commands: 11,676 portable / 531 live / 52 archive, about 6.04 s each. A local
  reduced baseline snapshot omitted retained inputs and produced collection
  errors; it is explicitly unusable. The complete untouched baseline and final
  comparison are therefore measured on the independent Linux runners.
- Four artificial launcher cases directly reproduced `pinned space-nav Python
  required` in the unique environment. Their corrected data boundaries plus
  two exact refusal controls pass in 0.06 s; historical launcher bytes stay fixed.
- The [full Ubuntu live run at `346cde2`](https://github.com/wa-pis/ariadnes-thread/actions/runs/51360687630)
  completed all 530 cases in 1,019.66 s: 482 passed, 46 existing skips and two E42 tests failed at the
  exact `TimeContractError: unresolved-time-contract: unsupported Python or
  osx-arm64 binary64 ABI`. Checkout snapshots were identical and JUnit complete.
  The saved test had already authenticated its historical inputs; the native
  test had already completed its genuine unarmed two-arc propagation. Their
  test-only assertion split preserves both original live nodeids and every
  qualified positive assertion. Twenty cheap custody/guard/refusal checks pass
  in 3.12 s; no genuine native test was rerun on the busy research host.
  Existing skips are three pinned-Time-ABI, seven constructed-Time-build,
  one fenv-ABI, one static-arithmetic-platform and 34 inspected-CSPICE-ABI
  checks. They were not introduced or expanded by this CI patch.
- Portable fixtures/real locks/common-entry: 22 focused passes in 26.91 s;
  legacy source refusal passes separately. A larger synthetic continuation
  check was intentionally interrupted after one pass in 210.82 s to preserve
  research-host priority. Its uncompleted local cases were not counted as passes;
  subsequent complete GitHub coverage is recorded separately above.
- E37–E43 focused checks: 42 passes, five new historical-positive skips,
  four live deselections in 56.99 s before the final E37–E39 cold additions;
  the final eight cold checks pass in 0.50 s.
- Clocks: 155 focused audit/clock checks pass in 1.23 s. The full E23/E24
  fixture consumers had 222 passes with only two new expected-error-prefix
  assertions failing; both were corrected and the 29 clock checks then pass.
- Ruff, strict `openspec validate refine-physical-trajectory --strict` and
  `git diff --check` pass. These focused local checks are not a full suite;
  complete Ubuntu receipts are separate above. No local full suite is claimed.

The older `e8b13c5` baseline stalled with unbounded console lines. Its original
redactor handles the actual 2 MB nodeid in 0.0081 s, so the later quadratic
generic-URL regex does not explain that older attempt. A
[runner report of the same long-line symptom](https://github.com/actions/runner/issues/3582)
motivates bounded transport; that report alone does not establish this run's
exact cause. The replacement quiet baseline completed all diagnostics. Earlier
cancelled full runs remain incomplete evidence rather than qualification.

The four strict historical E37–E40 positive admissions pass in the isolated
Mac environment. Strict E43 correctly refuses its changed installed kernel:

```text
expected 4b36447713fef9a6ec23a73bd5642833381a0645ee573573144ed492f88b1f12
actual   ede460dae274a6391651cdda59ba702283caa86365db85c7747c1d9f07fe8359
```

This demonstrates preserved strictness, not E43 historical reproduction.
That positive remains mandatory on its matching historical binary/checkout.
Two strict checkpoint saved-data positives (static admission and frozen native
fixture metadata) pass with scientific imports forbidden, using the authentic
recorded prefix read-only. The full strict checkpoint cold CLI refuses later
with `ValueError: unique pinned Conda record required for python=3.12.14` in the
explicitly incomplete local environment. The bounded check finishes in 3.07 s;
no scientific imports or native execution occur ([bounded receipt](ci-recovery-local-static.json)). This is not a successful cold
CLI replay, and the environment is not repaired or adopted as qualification.
Likewise, Ubuntu cannot establish the E42 armed binary64-clock positive:
the actual qualifier explicitly rejects its ABI. Both complete original E42
positives remain mandatory on a matching clock backend and have not yet been
executed on this CI branch in that environment. No manufactured clock record is
passed to a real unqualified native capture. The existing cold artificial E42
positive proves sequencing/custody only and cannot replace native qualification.

## Separately identified production follow-ups

The production campaign lock still names `/private/tmp`; the first package
relocates only explicitly synthetic test boundaries. A production repair must
use a shared path independent of `TMPDIR` and preserve real locking and symlink
refusal. It belongs in a separate patch and qualification.

The original E24 collector also exposes a genuine clock-accounting mismatch:
with controlled `start = 500.000000014`, its `start + cap` receipt can exceed
the original exact 60/120/180 cap, and the unchanged independent auditor
correctly refuses it. Required
`test_fractional_clock_collector_receipt_keeps_original_audit_refusal` preserves
this direct evidence. Stable artificial audit fixtures use declared exact
ticks; they do not repair or hide that production mismatch. An inward-rounded
production deadline patch must be separate, retain all old schemas and strict
thresholds, and demonstrate compatible old-record readback.

All three production patches affect protected `src/space_nav` hashes and cannot be
inserted into the frozen E44.2 checkout or inherit its qualification. Recheck
the affected source inventories, focused actual-entry paths, all required
portable/live lanes and scientific target-environment qualification under
fresh authority. Do not expand `ALLOWED`, rewrite saved pins, or relabel
historical evidence to admit the changed source. CI status grants no physical
dispatch authority.

The three [review-only follow-up patches and their proof/qualification plan](ci-followups/README.md)
are included as documents and are not applied to production files in this
branch. Patches 0001/0002 have a cheap isolated candidate proof covering 25
constructor boundaries, four actual artificial collector/original-auditor
positives and 15 negative controls in 0.224 s. Patch 0003 additionally repairs
six E23/E24 parent/phase deadline constructors; its separate pure proof covers
28 constructor and six invalid boundaries, original refusal, repaired actual
artificial E23 positive, outward negative and the E24 guard. These proofs use
no scientific imports or installation. All three patches pass application
checks. Full source-bound qualification remains required after application.
