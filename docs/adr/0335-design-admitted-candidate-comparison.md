# 0335 — Design a physical comparison of the admitted candidate

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted
Implementation: reuse qualified trial and result auditor; no implementation change
Verification: source and design review only; no physical trial or numerical audit
Scope / milestone: M3 exploratory nominal-model comparison; E17.14 design only
Base revision: `e345ff1e32e6f3aff807fb3739482f30c48938ba`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-compare-the-admitted-saved-candidate-in-the-fixed-physical-model), [design](../../openspec/changes/refine-physical-trajectory/design.md#admitted-candidate-physical-comparison-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed permissions remain immutable

## Context and constraints

[ADR0334](0334-retain-saved-proposal-admission.md) independently admits the exact
saved E17.11 candidate and its local prediction. It does not measure a trajectory
with those commands. The next falsifiable question is whether they reduce the
actual final-state residual in the same nominal physical model. Generic
continuation permits this scoped design; it does not remove the prior boundary
requiring a separate explicit choice before physical execution.

Reuse [ADR0322](0322-design-one-bounded-command-trial.md)'s existing experiment and
[ADR0331](0331-qualify-strict-bound-candidate.md)'s qualified v3 consumer. Do not
repeat a solve, add a candidate or revisit finite-difference/profile diagnostics.
No calculations, payload extraction, scientific imports, physical-resource reads,
SPICE, tests or integration occur in E17.14. Reserve E17.15 for a later explicitly
authorized native episode and its conditional offline result audit.

## Options considered

- Treat the admitted prediction as measured progress: reject; a local model can
  disagree with nonlinear propagation.
- Build another optimizer or physical adapter: defer; the qualified three-row
  trial and independent result auditor already answer this narrower question.
- Reuse the frozen baseline/candidate/baseline trial: select. Two baseline replays
  test reproducibility and provide a comparison on both sides in execution order.

## Decision and rationale

### Fixed data and existing entry points

[Source facts](experiments/0335-source-facts.json) pin the authenticated ADR0334
archive, all 29 qualified Python sources, two metadata files and three raw inputs.
Keep the exact raw proposal SHA
`77d4e6c2efe458b5554a0c170290906b938be91b3260b72a50921b18ba018beb`
and raw E17.13 proposal-audit SHA
`7e40a32e6617daab12ccd91b8cf59b7294d6beb12c543a29c5fa24e5a74b3bcf`.
Their future workbook names are `proposal.json` and `proposal-audit.json`.
Neither is regenerated or edited; native_authorized stays false in that receipt.
A fresh native authorization belongs to the new episode, not to an old audit flag.

Freeze mission epochs, initial/target states, frames, spacecraft, force inventory,
scenario/reference, original nominal integrator settings, kernel/runtime/package
source identities and candidate parameter/control words from the archived context.
Use SI, TDB seconds since J2000, SSB/J2000 throughout the existing contract. The
three rows have the same mission epochs; bracketing means execution order, not
new launch dates. Do not acquire or substitute kernels, change constants, shrink
steps, retune a solver or adjust tolerances to obtain success.

After a later explicit execution instruction, authenticate the immutable archive,
inputs, proposal and audit, clean pushed dev and full qualified source cohort.
Check the pinned Conda runtime, repository physical sources, scenario/reference,
all context-declared kernel/physical-resource identities and availability, absence
of pending work, fresh writable exclusive workbook/output and one-use native
authority before dispatch. Current design does not establish resource availability.
The separate preflight must stop on mismatch or unavailability before native
dispatch. The trial's own reference/source checks occur after native imports and
runtime/kernel/environment checks during its first-row environment build; those
checks alone cannot promise refusal before a SPICE call. No fallback is allowed.

Use the unchanged native chain:

```text
PYTHON -I -B WORKBOOK/watch.py
  -> PYTHON -I -B WORKBOOK/probe.py WORKBOOK/episode
  -> trial.run(WORKBOOK/episode)
```

The native child deliberately does not use the offline import blocker. The trial
must first consume the separately raw-bound v3 proposal audit before its lazy
native boundary. It reconstructs the frozen model/prediction as a consistency
check, not a new solve or command search. Reuse the unchanged 147-method
manufactured qualification by complete source identity. No new adapter or blanket
repeat of successful tests is required. Any necessary changed executable seam
must first receive its applicable qualification; do not silently patch it at launch.

### Rows, replay and resource accounting

Measure exactly baseline-first, candidate, baseline-last, using frozen parameter
and physical control words. Each objective has departure burn, coast and arrival
burn, a fresh local arc budget and the same absolute shared physical deadline.
Ceilings remain three objectives/nine attempted arcs, shared physical <120 s and
external native process <180 s including finalization. The 120 s clock starts
inside collect; initial imports, input preparation and lock acquisition are outside
it but inside the same 180 s window. The unchanged watcher
retains full stdout/stderr and the first process/guard error; observe cleanup and
returned/stored receipts. A timeout or incomplete objective is terminal, even if
partial residuals appear promising. Preserve attempted/completed counts and
available rows without resetting the budget, retrying or selecting another point.

The first baseline must replay the retained H16 baseline and the last must replay
the first within the existing 10 m position, 0.0001 m/s velocity and 0.000001 kg
mass limits. Require exact controls/parameters, original nominal settings and
runtime/environment identities, final-state/residual words, three completed arcs
per completed row, four mass handoffs, dry < mass <= initial and unchanged
1e-6 kg rocket-ledger readback. The first new baseline anchors prediction for the
same frozen candidate; no baseline-dependent change to the candidate is allowed.
If its independently checked prediction fails strict >.001, stop before candidate
propagation. Existing first-error and partial-count behavior remains unchanged.

### Independent result audit and distinct outcomes

Only after a completed timely native episode with consistent pins/receipts, run
one result-mode audit under the unchanged external 60 s guard and offline import
blocker. Its internal 60 s timer overlaps that external window; it is not another
allowance. This audit is a separate phase after the native 180 s maximum. Preserve
raw result/audit bytes, exact argv, full logs, timers, errors, cleanup and pre/post
identities; independently review saved evidence without another numerical audit.
If native execution is aborted or operationally inconsistent, retain the failure
and perform saved-evidence accounting instead of dispatching a normal complete-
result audit or another native attempt.

```text
PYTHON -I -B qualification_bootstrap.py audit_trial.py result
  prior.json nominal.json sixteenth.json proposal.json episode/result.json NEW_AUDIT.json
```

Result mode internally revalidates proposal/model admission and checks the new
three-row evidence with independent Decimal60 arithmetic. It does not consume the
E17.13 audit file or check `proposal_audit_raw_sha256`; the surrounding preflight,
trial entry and independent saved review must bind that exact receipt. Check both
raw proposal/audit references in the trial result in addition to result-mode pins.
Do not confuse canonical proposal SHA with its raw-file SHA.

| Classification | Existing decision rule |
| --- | --- |
| Evidence consistent | Completed trial and passed-result-evidence-only audit, correct raw/source/receipt/time/cleanup bindings and no independent classification disagreement. This may include improvement=false and nominal_closure=false. |
| Nominal-model improvement | Actual scaled-cost reduction against each baseline is strictly > Decimal('.001'), first-baseline predicted reduction is strictly > Decimal('.001'), and first actual reduction minus Decimal('.25') times that prediction is >=0. |
| Trade-off | Report separate position and velocity norms against both baselines and the position_worsened/velocity_worsened/trade_off flags, even when weighted cost improves. This does not silently add or remove a progress gate. |
| Nominal target closure | Candidate position norm <=1000 m and velocity norm <=the existing binary64 .01 m/s threshold. This classification alone does not establish numerical accuracy, independent physical validity or safety. |
| Failure or inconclusive evidence | Preserve operational/partial/replay/pin/deadline/readback/classification failure; no improvement or closure qualification is granted, and no retry or relaxed threshold follows. |

Use existing readback bounds only for report consistency; exact acceptance
inequalities and words remain unchanged. The physical comparison uses the two reproduced baselines within the same model.
The independent auditor checks saved arithmetic and provenance; neither baseline
replay nor that audit is an independent propagator or external validation of the
force/integration model. All scientific,
physical-accuracy, mission/M3 and continuous-safety qualification flags stay false.

## Consequences and revisit conditions

This measures the usefulness of one already admitted command change directly,
with no new optimization or diagnostic ladder. It can fail honestly or show a
position/velocity trade-off. Any result stops at documentation and a separate
next-step decision; it authorizes no adaptive backtracking, optimizer continuation,
new candidate, profile/model change, Monte Carlo, UI qualification or mission claim.
Automation stays PAUSED; E17.13 is consumed and E17.15 is not yet authorized.

## Evidence and verification

Source-only inspection authenticates the unchanged watcher/probe/trial, local
model checks, replay/mass/row/time guards and independent proposal/result auditor.
No current resource availability, native interoperability or physical result is
claimed. [Independent review](experiments/0335-design-review.json) and
[document verification](experiments/0335-design-verification.json) retain exact
source/draft pins, WHEN/THEN scenarios, links/anchors, protected history/runtime,
legacy file, diff and strict OpenSpec. Tests and prior successful science are not
rerun for this design-only stage. Only E17.14 is completed; execution remains open.
