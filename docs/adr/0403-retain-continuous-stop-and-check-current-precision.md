# 0403 — Retain the continuous stop and check current-point precision

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted within the user's fixed-problem compute authority
Implementation / verification: continuous calculation/diagnosis complete; fixed-point result retained in [ADR0404](0404-qualify-fixed-point-integration-precision.md)
Scope / milestone: M3; unchanged finite-burn Moon-to-Mars problem
Measured revision: `0abb9c205cbe2dc2baca333c1a085fd6a4d10c19`, clean frozen dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes: no historical result; follows [ADR0402](0402-run-one-continuous-centered-shooting-solve.md)

## Context and constraints

The requested calculation now ran continuously without allocated research time,
objective, native, arc or archive quotas. Its actual pinned SciPy solver ended
on `xtol`, not a quota. More iterations alone cannot change commands after their
binary64 words and actual phase have collapsed to the same physical point.
Keep the candidate, epochs, lunar state, vehicle, dry mass, forces, kernels,
orbit, six command parameters plus delivered phase, bounds and every gate fixed.
Automation remains paused; no further user permission is pending for ordinary
same-problem numerical work. No paid external computation is authorized.

## Measured result

[Outcome](experiments/0403-continuous-outcome.json) and
[exact evidence](experiments/0403-continuous-retained-evidence.zip) retain the
only actual continuous dispatch, all283 immutable records, raw return, process
receipts/stderr, frozen inventories,69 runtime/seven SciPy snapshots and reviews.
The2,509,106-byte/401-member ZIP SHA256 is
8f4cb7467eab4c9773c6cd3d2974beacbca9706375437e8300102cf6d0421df3.

One solver performed45 objective requests,5 Jacobians and107 complete native
evaluations/321 arcs; producer256.057085209s, owner260.595309041s. Startup Delta=1,
not the former~316227. Five callbacks reference four distinct accepted points.
Genuine returned row77/record200 is repeated exactly by row106/record281
(parent77). Factual correction: earlier prose named row105; archived record281
has row.id=index106. This corrects prose only; immutable capsule bytes and
record hashes remain unchanged.
Position miss7353676.863056161m, velocity miss20.456855496040404m/s,
mass500.00204677163845kg: no nominal closure, no tighter attempt or agreement
claim. Original1000m/0.01m/s closure and10m/0.0001m/s/1e-6kg all-four gates stand.
SciPy status3/success=true means its step criterion, not target success or KKT
qualification; reported optimality55776849.8603842 is not a true-map certificate.

Relative to the exact first adjusted optimizer center, exact weighted cost falls
only0.06625839803033944 (2.2745215905e-9 relative); position worsens17.113114767m
while velocity improves0.000615483323m/s. Relative to the incoming seed at the
newly frozen phase, weighted cost is worse. This is not useful mission progress.

Process/resource/frozen checks and maintained saved audit pass. A separate
review passes5327 checks plus76 supplemental checks, independently reconstructs
all five6x7 matrices and verifies2261 frozen files/85 input pins. All current
69runtime/seven SciPy hashes and original44 physical/15 resource/four Conda
records match qualification. All global science/model/safety flags remain false.

## Numerical observations and their limits

Saved-only independent analysis finds local defects before representation
collapse: e.g. record114 at max|dq/h|~6.09e-4 changes the physical endpoint by
~460m/0.0111m/s against a~14.7m/0.000165m/s control-linear forecast. Subtracting
the exact saved target-state change leaves analytic phase curvature negligible.
Departure-cutoff differences already appear, then are amplified through the
coast; these data do not isolate error in one arc. Final tiny trials map to the
same six q words and actual phase. Smaller xtol alone is unsupported.

An independent exact rational verification of all five saved affine-model dual
certificates gives scaled residual-norm floors>7618 in the saved box (>7621 for the
last two). The final minimum-norm affine root requests dq2~+0.0222622, or about
33.4kg beyond current propellant use; available saved q2 headroom is~1e-10.
Holding fuel fixed gives a near-singular weak direction. This proves an
obstruction only for the stored affine maps. It neither proves that the
nonlinear mission is impossible nor that adding33.4kg would solve it. Recorded
gradients have strong cancellation and are not certified physical derivatives.
Do not silently remove a fuel bound or adopt a different spacecraft.

## Options considered, decision and rationale

- Restart unchanged or lower xtol: rejected; the run already consumed natural
  numerical termination and ended at identical physical command/phase words.
- Relax closure, fuel, candidate or dates: outside this numerical question.
- Launch another long optimizer or a finite-difference sweep immediately:
  premature before checking the known forward-map consistency issue at this point.
- Compare the exact returned command with the already-qualified tighter profile
  and repeat it: selected as the smallest useful discriminator.

E29.26 uses maintained `research_sensitivity_native.prepare_trial/evaluate` and
`research_native_closure._validate_row`, not a new dynamics implementation or
an altered historical admission clock. Authenticate the completed source/audit,
record200 SHA2560f89c185c0df5be22d8d8fba893d4d7e8e3c63c827957edf571709b6c57a0210,
its six exact q/control words and phase0x1.4c3cec0ed1b89p+1, the qualification
maps, original physical/resources and clean measured checkout before dispatch.
The input bundle stays literal; no phase initializer, optimizer, derivative
sweep or nominal replay is needed because returned nominal replay is bitwise exact.

The finite plan is one existing tighter evaluation followed by one exact tighter
repeat in fresh native environments. Two planned observations define the
repeatability question; they are not an allocated research resource quota.
There is no research timeout or evaluation/archive budget. Use the explicitly
recorded finite-platform maximum deadline adapter, count every attempt/arc and
preserve first failure, stderr, output rows and pre/post resources/checkout.
Check orchestration on independent artificial data before actual API invocation;
no retained dispatch before this prospective record is committed and pushed.
The full runtime qualification remains ADR0402; no production code is changed.

[Invocation checks](experiments/0403-profile-pair-invocation-qualification.json)
retain13 cold artificial cases/152 assertions, nine artificial evaluator calls
and zero retained calls/scientific imports. Success with a valid negative
comparison and preparation/evaluation/verification/invalid-row/nonfinite/input/
factory/source/qualification failures pass. Exact harness source, fixture/checker
and partial outputs are in the [invocation evidence](experiments/0403-profile-pair-invocation-evidence.zip).
The generic invocation calls the already-maintained API; it adds no dynamics,
derivative, optimizer or numerical-profile implementation. Its SHA256 is
1cf04e22b6b62e3282bae0b26a6e6ccf10f7cc31332981f54f1adb0dcded3184.


Independently compare all four saved nominal/tighter boundaries and the two
tighter outputs using the unchanged10m/0.0001m/s/1e-6kg gates. Report exact words,
settings, command/phase identity, mass/event/counter ledgers and repeatability.
A comparison failure is a diagnostic result, not a process failure; collection
or integrity failures remain failures and are not automatically retried.

## Consequences and revisit conditions

Tighter agreement/repeatability would establish only numerical consistency at
this command, not true accuracy, derivative adequacy, local smoothness, closure,
feasibility or safety. A failed comparison prioritizes same-candidate integration
precision qualification before more fitting. Finite feasible directional
curvature may later test escape from the affine obstruction only with reliable
forward response and unchanged physical variables. User choices are needed for
physical input changes, not routine authorized numerical investigation.

## Evidence and verification

Archive contains exact cold invocation/preparation, all actual records,69+seven
qualified sources, maintained audit and separate5327+76-check review, saved-model
diagnosis/source, all-five affine certificates/source and an independent exact
Fraction verifier. No SPICE, integration or optimizer is replayed by packaging
or saved-only analysis. Prior failed/capped outcomes and moon_to_mars.py remain
unchanged. Evidence-only claims/links/diff/strict validation are checked; the
unchanged runtime's10218portable/42existing skips/413live full qualification is
not rerun merely for this result record. M3/task3.9 remain open.
