# 0423 — Separate TNW geometry from arithmetic at the failing callback

Date: 2026-12-19 (Europe/Samara)
Decision status: accepted — use a saved-only operand diagnostic
Implementation: E31.4 archive review and design; E31.5 unstarted
Scope / milestone: M3, E31; TNW guidance diagnosis, no trajectory reconstruction
Base revision: `6c5419f19a83993736f0c0793cbdd86b5b4106d6`; E31.3 measured on `65cb205`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [TNW requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-attribute-tnw-guidance-refusal-from-same-callback-operands)
Supersedes / Superseded by: none; follows [ADR0422](0422-retain-e31-450-kg-result.md)

## Context and saved observations

[The partial E31.3 outcome](experiments/0422-e31-450-kg-outcome.json) binds
the [evidence capsule](experiments/0422-e31-450-kg-evidence.zip). The T2
probe failed during the Mars-relative arrival burn. The native stderr
identifies the mutual orthogonality guard. In the pinned code this guard
runs after the binary64 normalized-cross separation exceeded `1e-12` and
the three computed axes passed the unit-length tests. The handedness
guard was not reached. The archive identifies neither the failing axis
pair nor its dot product; it does not establish exact separation.

The callback label was `1004169094.6318852` TDB s from J2000: about
1847.970599 s after probe arrival ignition and 178.780355 s before the
scheduled cutoff. The distinct termination log label differs by
8.225441 µs (69 ULPs of the printed binary64 labels). Neither label
identifies an accepted integrator state or supplies callback operands.
Record 5 has three exact native boundary receipts, earlier arc endpoints
and arrival entry in its origin ledger, but no arrival terminal state.
No same-callback spacecraft/Mars states, their relative vectors or
constructed axes survive. The historical refusal is **unattributed**.

Two archived controls do share a certified epoch: seed T2 and seed T3
canonical spacecraft states at arrival cutoff, joined to the archived
Mars goal body state at that same cutoff (`0x1.ded341cb4c44bp+29`
TDB s, SSB/J2000, SI). Evaluating separation on the exact component
differences of those saved words gives `0.9045192232` and
`0.9045188951` respectively; every component subtraction is exactly
representable in binary64 for these two pairs. They are useful controls
for frame arithmetic, not callback readbacks. Neither is the fuel probe
or a substitute for its missing snapshot.

## Options considered

- Infer the cause from the failure line, interpolate seed states, or
  join to Mars at the scheduled cutoff. The failure line records only
  guard order, and the other states differ in role, epoch or both.
- Relax the guard, substitute a normal, or change the guidance
  construction now. None isolates the failure and each changes the
  qualified trajectory contract.
- Diagnose one verified callback offline using the original operations
  and an independent exact reference. Selected: it separates stages and
  can return insufficient evidence without touching flight dynamics.

## Decision and rationale

Use three views of **one** callback. For a future admitted snapshot, bind
candidate, command/role, profile, burn, callback ordinal, projected
binary64 TDB word and native key if available. Repeated projected times
can belong to different evaluations. Preserve the observed body-state
origin, orientation and units separately from the integration-origin /
add-back role; refuse ambiguous or mismatched provenance. Save exactly
the two getter states used once, their six rounded difference words,
the normalized input vectors, cross-product, scalar separation, T/N/W
and the evaluated guard values and first failing predicate when available.
Use binary64 hex words, including signed zero; leave unreached values
absent. Preserve the original refusal and never re-read bodies to fill it.
This is the input contract for a **separately authorized** capture, not
an instruction to add a live hook or rerun E31.3.

1. **Represented geometry and subtraction.** Use exact dyadic arithmetic
   on the captured getter words and independently on the actual rounded
   relative words. Check the original subtraction words, including the
   round-to-nearest/even behavior and signs of zero. For nonzero
   position and velocity compare
   `D = ||r × v||² - τ² ||r||² ||v||²` using the pinned binary64
   `τ = 1e-12` as an exact rational. Zero norm is invalid; `D <= 0`
   fails the separation policy. Report the exact signs, squared sine
   and sign of `r·v` without `1 - cos²` or a rounded square root.
   Both sides at/below the gate establish geometric inadmissibility for
   the represented words. A changed pass/fail verdict between stages
   establishes sensitivity at subtraction. If the rounded production
   separator passes while its exact reference does not, report this
   discrepancy too. The represented states carry no certified upstream
   physical error bound; do not identify their exact dyadics with true
   physical geometry.
2. **Axis construction and validation.** Reproduce the pinned binary64
   operation/check order and the first rejection on those same words.
   Above the exact separation gate use independent signed definitions
   `T = v/||v||`, `W = C/||C||`, `N = (C × v)/||C × v||` for
   `C = r × v`; ideal orthogonality and `T × N = W` follow analytically.
   Check the stored normalized inputs and the rounded cross against
   their exact product differences. Separately compute squared norms,
   pairwise signed dots and squared handedness residual from the stored
   axis words. On a reproduced orthogonality failure, a dot above the
   unchanged binary64 tolerance in exact arithmetic on the offending
   axis pair identifies an axis-construction defect on those words.
   A dot at/below tolerance in exact arithmetic but above in production
   identifies an evaluation-rounding defect at the guard. Use the
   original predicate order and report combined findings where warranted.
   This reference diagnoses; it does not generate a replacement command.

## Consequences and revisit conditions

A missing operand set yields insufficient evidence; a contradictory
capture or mismatched production replay yields no attribution. Near-radial
geometry can amplify rounding even when its exact recorded separation
passes. Any later conclusion about physical geometry would need
authenticated error bounds enclosing the true operands, with the whole
resulting separation interval on one side of the gate; a straddle is
unresolved. No new threshold, change to guidance, force model, commands,
E31 response acceptance, or M3/task 3.9 conclusion follows.

First implement and qualify a pure offline checker and an independent
cold audit with artificial signed frames, zero/parallel/antiparallel,
strict separation ties, subtraction-side changes, construction and
validator discrimination and evidence refusal paths. One analytic
subtraction control uses relative `r = (1,0,0)` and getter velocities
`(1,τ,0)` and `(2^-55,0,0)`: the exact difference passes separation
while its rounded difference fails. Bind the two authentic cutoff
controls under their own identity; the ADR0422 failure must remain
insufficient. Any new capture, live check or native trajectory requires
separate scope. E31.3 is consumed and will not be replayed by this design.
Automation remains paused.

## Evidence and verification

Authenticated 23 data members against the capsule manifest and the ZIP
against its outcome. Reviewed the pinned guidance guard order, record 5
and the two archived cutoff controls with standard-library arithmetic.
Checked facts, links, diff and strict OpenSpec. No source or test change,
SPICE, integration, or E31.3 repeat. Pytest was not rerun and CI is
skipped for this design commit because the workflow loads SPICE.
