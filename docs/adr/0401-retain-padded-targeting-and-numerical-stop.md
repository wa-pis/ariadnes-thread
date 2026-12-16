# 0401 — Retain padded targeting and its natural numerical stop

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted as empirical evidence, not target success
Implementation / verification: E29.22 completed; two complete blocks and saved-only review PASS; target unmet
Scope / milestone: M3; fixed Moon-to-Mars problem under ADR0388
Measured revision: `60697293d78e3e11b8ff362964fc4af90cd16f09`, frozen clean dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [design](../../openspec/changes/refine-physical-trajectory/design.md)
Supersedes / Superseded by: none; completes the retained campaign in [ADR0400](0400-qualify-padded-dense-trf-on-the-fixed-problem.md)

## Context and observations

The maintained orbit-campaign entry ran the qualified padded-exact method from
published ADR0399 block6, without a global time or block-count cap. Both owners,
native/audit processes, exact seed/return replays, protected44 physical sources,
15 resources, four Conda records and frozen checkout checks passed. Both solver
returns are status0/successfalse after18 objectives, not convergence.

| Block | Genuine / repeat | Position miss (m) | Velocity miss (m/s) | Mass margin (kg) | Owner seconds | Research eligibility |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | 99 / 115 | 7353658.298292629 | 20.457522194279885 | 0.002046663585247188 | 341.0607242919941 | true |
| 2 | 1 / 31 | 7353659.749941395 | 20.457470979363396 | 0.0020467716383336665 | 104.78251741699933 | false; exact cost reduction0 |

Block1's exact within-block weighted cost decreases from29150632.602154028
to29130696.2556713, approximately0.068390785%. Block2's baseline and genuine
return have identical exact cost4507756938977872990415109811098137/
154742504910672534362390528. All17 later objective proposals worsen it. The
campaign correctly stops with nonpositive-weighted-cost-reduction. Its literal
passed=true describes successful process completion, not a scientific result.
Nominal closure is false; tighter closure/agreement were not attempted. The
1000m/0.01m/s target and all four numerical gates remain unchanged.

## Saved-data diagnosis and alternatives

The two retained diagnostic notes reconstruct exact costs and compare stored
predictions, gradients, steps and bounds, without new native work or an optimizer.
Block1 accepts seven updates, block2 none. Both stored6x7 Jacobians have full row
rank; spot exact J-transpose-residual checks agree with recorded gradients to
roundoff. Their large remaining optimalities are dominated by departure angles,
not the nearly active total-duration coordinate. Neither fuel exhaustion nor
constrained stationarity nor physical infeasibility follows from these records.

Pinned SciPy's absolute-coordinate initial trust-radius formula gives about
316227 for block2, dominated by q2 near1 and its1e-10 upper distance. The first
proposal changes arrival azimuth by6.0145rad and phase by-3.985rad and grossly
increases cost. At the final tiny proposal the predicted/actual residual-vector
discrepancy is90.144m/0.002115m/s. Thus oversized startup/globalization and local
model/precision fidelity are separate concerns; neither uniquely explains every
rejected step. ADR0393's profile disagreement remains unresolved.

Continue unchanged was considered and rejected: the actual eligibility stop is
consumed. A numerical-coordinate change or fixed-command precision diagnosis is
within continued fixed-problem authority, but requires an explicit qualified
recipe. Physical vehicle/target/epoch changes are not justified by this evidence.
Block2 cannot be an eligible continuation seed; block1 remains eligible. Do not
adopt probes, reinterpret failures or claim a successful mission.

## Evidence and verification

[Publication metadata](experiments/0401-serial-campaign-outcome.json),
[common evidence](experiments/0401-serial-campaign-evidence.zip),
[original block1 ZIP](experiments/0401-serial-block-000001-evidence.zip) and
[original block2 ZIP](experiments/0401-serial-block-000002-evidence.zip) retain
requests, actual raw returns/ledgers, process/frozen/source receipts, direct-parent
lineage and all scientific flags. The two closed ZIPs are copied byte for byte,
SHA2568f29564f1804ecbb6f2401944b410f21029bbe7239e3aea4aa99bbf45714a160
and4908b03b4a36c9fd37443027114c6f854d27759d2e63575b8bf224605d1d6d86.
Common ZIP645491bytes, SHA256ff538a859ca182582687bb93c31a3e7d27500b90446bebb69568db54c15adf65.

The supplemental review first refused after1527 checks because its helper
incorrectly ordered independently started parent/child audit deadlines. Actual
finishes met both original60-second budgets. Version2 separately checks each
clock, passes34 artificial regressions, and completes2935 saved-only integrity
checks. Original failed review/source, repair diff/tests, v2 source/result and
both diagnostic notes are retained unchanged in common evidence. This repair
performed no propagation, optimization, SPICE or scientific retry.

All66 qualified runtime hashes still match ADR0400. Its10139portable/413live full
qualification is not repeated for this evidence/documentation-only stage. ZIP
inventory/CRC/hashes, facts, local links, protected sources, diff and strict
OpenSpec are checked. Saved-checker agreement is not a second dynamics model or
a physical-error bound. M3/task3.9, physical accuracy and mission safety stay open.
