# Ubuntu CI recovery

Base: `1cf7073780c08d917bc3d5672885e562c3d35e9a` (`origin/dev`, checked
2026-12-23). Work is isolated in `ci/restore-validation`, a full clone and
the distinct `space-nav-ci-restore-20261223` Conda environment. No research
checkout, index, environment, process or scheduler is modified. E44.2 began as
separate uncommitted work and was independently published at `238e523` while
these checks ran; this CI branch neither qualifies that checkout nor
authorizes E44.3. All production sources, historical evidence, dependency pins,
scientific gates and `moon_to_mars.py` remain unchanged in this package.

## Direct evidence and completion status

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
Repaired full Ubuntu qualification is pending; focused local passes do not
establish it.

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
preserve the complete Linux live evidence separately from pending portable/Make acceptance.

## Repairs and test mapping

Every original nodeid, including parameterizations, remains in its original
required lane. No existing test moves to archive. Seven **additional** opt-in
strict historical positive cases preserve genuine historical admission.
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
| Earth-coast and long-B mocked parent launchers | Same four parameterized nodes; explicit artificial interpreter path, asserted at the mocked child boundary | Two required exact wrong-environment-name refusals before output or dispatch |

Names in this table abbreviate the `tests/` prefix and `.py` suffix. The full
parameterized before/after inventories in CI artifacts are authoritative.
New current-runtime TNW controls reject changed runtime, profile, state and
digest through a real cold auditor. E43 negatives separately exercise altered
retained archive, unavailable Git object and altered artificial kernel bytes.
Synthetic successes are labeled and never described as A-9 or case39 replay.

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
  research-host priority. Its uncompleted cases await the separate CI runner.
- E37–E43 focused checks: 42 passes, five new historical-positive skips,
  four live deselections in 56.99 s before the final E37–E39 cold additions;
  the final eight cold checks pass in 0.50 s.
- Clocks: 155 focused audit/clock checks pass in 1.23 s. The full E23/E24
  fixture consumers had 222 passes with only two new expected-error-prefix
  assertions failing; both were corrected and the 29 clock checks then pass.
- Ruff, strict `openspec validate refine-physical-trajectory --strict` and
  `git diff --check` pass. Complete portable/live and exact `make check` remain
  pending on Ubuntu; no local full suite is claimed.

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

Both production changes affect protected `src/space_nav` hashes and cannot be
inserted into the frozen E44.2 checkout or inherit its qualification. Recheck
the affected source inventories, focused actual-entry paths, all required
portable/live lanes and scientific target-environment qualification under
fresh authority. Do not expand `ALLOWED`, rewrite saved pins, or relabel
historical evidence to admit the changed source. CI status grants no physical
dispatch authority.

The two [review-only follow-up patches and their proof/qualification plan](ci-followups/README.md)
are included as documents. They are not applied to production files in this
branch. A cheap isolated candidate proof passes 25 constructor boundaries,
four actual artificial collector/original-auditor positives and 15 negative
controls in 0.224 s, without scientific imports or installation. Both patches
pass application checks. This is separate from full source-bound qualification.
