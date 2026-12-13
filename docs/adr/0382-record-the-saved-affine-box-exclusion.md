# 0382 — Record the saved affine box exclusion

Date: 2026-12-13 (Europe/Samara)
Decision status: accepted as verified saved-model diagnostic evidence
Implementation / verification: E28.3 consumed once; separate exact audit and independent review PASS
Scope / milestone: M3; fixed rounded affine model, no physical command admission
Measured revision: `aa8c7536cd2026cd44aed50c207efc3c3677e301`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e28--diagnose-the-saved-affine-model), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-diagnose-the-saved-affine-model-without-native-work)
Supersedes / Superseded by: none; preserves [ADR0381](0381-test-the-saved-affine-command-model.md) and [ADR0380](0380-record-confirmed-native-continuation.md)

## Question and constraints

Does the saved J9 model at returned E27 row126 predict both terminal blocks
within their original limits anywhere in the original chart box? The fixed
rounded matrix, center residuals, twelve actual-offset probes, bounds, scales,
input capsules and method are those specified in ADR0381. The user authorized
one retained diagnostic on2026-12-13, after qualified correction commit/push.
No alternate matrix, command search, kernel request or physical integration ran.

## Observations

One actual bounded BVLS solve returned status2/success=true after3 iterations.
This solver stop is a numerical diagnostic; the decision below rests on the
exact independent certificate, not the success flag. Delivered original-chart
parameters are in bounds and their existing mapping/domain checks pass. The
separate checker authenticates one matrix and all12 probes. The17 retained
historical predictions stay associated with their own prior models, not J9.

For the exact recorded binary operands, `C=q^T q/2` and its supporting box bound
are approximately:

| Quantity | Decimal presentation only |
| --- | ---: |
| C at the delivered point | 94643979145.14599288170889241727790810537 |
| Exact supporting lower bound L | 94643979134.98739913037056059067300124226 |
| Normalized position block norm | 94762.83341783409207370222770800842540630 |
| Normalized velocity block norm | 424626.8522984807799224717241390210004397 |

The exact Fraction value of L is retained in the outcome and raw certificate.
**L>1 strictly.** If both normalized block norms were<=1, then C<=1. Since every
point in this fixed box has C>=L, no point in it meets both affine block gates.
Classification: **affine-box-exclusion**. The independent checker and additional
read-only Fraction review agree on the exact certificate and classification.

Producer/checker/outer processes all returned0, with no first error or veto.
The final write was observed and read back by0.555317625s,
inside the inclusive240s bound; producer/checker process times were
0.328751833s/0.139365084s,
inside120s/60s. One linear solve was consumed. Native evaluations, SPICE calls and
trajectory integrations for this diagnostic are all zero.

## Interpretation and decision

Retain this conclusive answer for the specified rounded affine box. It shows
that this particular model cannot predict closure under these fixed command
bounds. It does **not** establish infeasibility of the nonlinear trajectory,
adequacy of the force model, mission safety, or a99% success probability.
The affine delivered point is not admitted for physical propagation or adopted
as a mission command. Physical target closure remains false; no new trajectory
was computed. The last confirmed physical miss remains ADR0380's
78046376.661m/4302.204227m/s under the unchanged1000m/0.01m/s limits.

The available choices remain those considered in ADR0381: retain the diagnostic
and design a substantive response to model locality/basin dependence, rather
than consume the same diagnostic again. No automatic native successor is chosen.
Changing hardware, epochs, target, bounds or scientific tolerances still requires
an explicit revised contract and user decision. Another method must earn its
own prospective prediction/actual-result evidence; this certificate cannot
answer nonlinear reachability. M3/task3.9 remains open. Automation stays PAUSED.

## Evidence and verification

[Outcome and exact certificate](experiments/0382-outcome.json),
[closed evidence](experiments/0382-affine-evidence.zip) and
[independent review](experiments/0382-independent-review.json) preserve all20
original episode files, actual stdout/stderr, claims/receipts, fixed input/source
pins, exact launcher and preflight, without overwriting prior evidence.
The closed E27 snapshots were not decompressed for the diagnostic.

[Correction qualification](experiments/0381-admission-lifecycle-qualification.json)
records176 targeted/9195 portable/42 existing archive skips/413 live/Ruff PASS,
a frozen2083-file full check in899.993s and strict OpenSpec. It retains four failed
full checks and the unreproduced UI slider timeout; no permanent UI-failure cure
is claimed. Runtime code is unchanged after qualified commit aa8c753; the result
stage does not repeat the successful full suite. [Document checks](experiments/0382-document-verification.json)
verify the exact facts, artifact inventory/pins, links, strict OpenSpec, original44
physical source pins, old evidence, historical obligations and clean text diff.
