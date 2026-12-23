# 0445 — Retain adaptive seam progress and its first native epoch refusal

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted; preserve completed and partial evidence without replay.
- Implementation: E41.2 qualified; E41.3 consumed and independently audited.
- Scope: E41.3, M3/task 3.9, fixed `d0004-t0001`, 2000/500 kg and two burns.
- Measured revision: `c00fe578b1a0510c07b5375537f0cd809caa823e`.
- Related: [ADR0444](0444-design-adaptive-seam-correction.md), [E41 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e41--continue-the-verified-seam-correction).
- Supersedes: none. Prior scientific results remain immutable.

## Context and constraints

The qualified adaptive method continued E40's exact accepted endpoint with
unchanged vehicle, epochs, forces, kernels, guidance and scientific gates.
[Preflight](experiments/0445/execution/preflight.json) admitted exact inputs
and resources before the sole native dispatch. No campaign quota applied.

## Observations

The [process](experiments/0445/campaign/process.json) returned normally;
the separate optimizer-free [audit](experiments/0445/campaign/audit.json)
also exited zero. Scientific disposition is **`native-refused`**, not closure.
It retained 40 observations across two centers: 39 complete pairs and one
partial pair. There were **154 new native arc attempts**, plus four exact
archived T2 arcs reused. No forward confirmation was dispatched.

One local correction was accepted. States are SI, SSB/J2000, with TDB
seconds since J2000; both sides share the selected Mars ignition epoch.

| Ignition seam measurement | Initial T2 | Accepted T2 | Accepted T3 |
| --- | ---: | ---: | ---: |
| Position difference (m) | 15663230377.587221 | 14393288539.423601 | 14393288536.86498 |
| Velocity difference (m/s) | 1239.5425136584613 | 978.8658704760733 | 978.8658700196405 |
| Mass difference (kg) | 1.6416379367001355e-10 | 1.6484591469634324e-10 | 1.9258550310041755e-10 |

Position improved **8.107790%**, velocity **21.030069%**
from the E41 anchor. Measured gains were 94.923847% and 100.721665% of
fine-model prediction. Both blocks remain open. The accepted cutoff
reserve is 189.25153835915376 kg, with passing mass and incoming
hyperbolic approach checks. The trust radius increased from one to two.
The current-center T2/T3 profile audit passes all available boundaries;
left ignition differences are 2.660033898 m / 4.053812238e-7 m/s /
2.796696208e-11 kg; right ignition differences are 0.000381546013 m /
2.556710234e-7 m/s / 2.273736754e-13 kg.

The first response used resolved rank six, shared widths 0.25/0.125 and
one SLSQP return (39 iterations, status zero). The raw return, gate,
separate byte-identical frozen prediction and actual step decision are
retained in [attempt 0](experiments/0445/campaign/nodes/node-00000000/attempts/attempt-00000000/decision.json).
No second optimization or correction was attempted.

### First native refusal

The next center's stencil stopped at
[case 39](experiments/0445/campaign/observations/case-00000039/observation.json),
the fine negative lunar-elevation probe. Departure completed, but the
one-day coast refused exact native epoch custody with `ValueError`:
`actual native boundary differs from the scheduled constructor`.
Its two attempted arcs, partial history and last admissible sample were
published; no right branch or fabricated residual exists for this probe.
This is an epoch-admission refusal, not a recorded TNW or collision refusal.
The projected saved endpoint is the scheduled day epoch, but projection
cannot establish exact native Time equality. The rejected native operands
and offset magnitude were not retained, so the specific subcondition and
size/cause of the mismatch remain unknown. Do not infer harmless rounding
or mission infeasibility from this evidence.

## Options considered

- Repeat the failed probe or relax epoch equality: rejected; neither is
  supported by the consumed method or the retained evidence.
- Preserve the last accepted point and diagnose the boundary check first:
  selected; this is the specified native-refusal stop.

## Decision and rationale

Retain the complete raw campaign, failed prefix, solver ledger, stderr,
qualification and separate audit without overwriting prior evidence.
E41.3 is consumed. The last accepted command remains `case-00000030`;
partial stencil observations are not an accepted trajectory. A prospective
follow-up must diagnose exact native epoch operands before a changed
continuation recipe is qualified. Do not repeat E41 or change scientific
thresholds. No user change to the mission contract is implied.

## Consequences and revisit conditions

This confirms another locally improving correction, with current T3
agreement, while identifying an execution boundary that prevents the next
Jacobian from completing. It does not establish strict seam closure,
Mars orbit closure, global feasibility, external physical accuracy or
mission safety. M3/task 3.9 and other incomplete scientific gates stay open.
A new justified diagnostic/continuation design can revisit the boundary;
the force model, native epoch integrity and tolerances remain authoritative.

## Evidence and verification

The campaign process measured 4362.544916 s wall time and
4360.694052 s CPU, retaining 288,736,209 bytes in
386 pinned files before its process/audit receipts. The execution
wrapper measured 4367.491928 s for native dispatch and 47.082474 s for the
separate audit. [Retention inventory](experiments/0445/retention.json)
binds every archived campaign and execution file by SHA256. The native
stderr contains one deprecation warning, with no exception traceback;
the first handled refusal lives in the case/profile records.

The cold audit reconstructed transitions, every raw observation and
profile, exact reuse, commands, coupled mass, predictions and resources
without optimizer, SPICE or propagation. A separate read-only numerical
review independently reconstructed both response matrices and all 23
linear constraints for the selected proposal. A separate raw-native review checks accepted profile joins, sampled guards and the first handled refusal; [review record](experiments/0445-review.json). Raw bytes, local links,
diff and strict OpenSpec are checked for this evidence-only stage.
The successful E41.2 software suites are not repeated on unchanged code.
