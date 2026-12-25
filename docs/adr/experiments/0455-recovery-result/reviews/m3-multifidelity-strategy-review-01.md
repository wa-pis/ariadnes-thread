# Prospective M3 multifidelity continuation: saved-code review

**Updated recommendation:** after the independent E45 cold audit succeeds,
qualify a continuation recipe whose first proposal uses the saved Jacobians,
accepted secant/Broyden update and complete saved partial columns: zero new
native arcs for its predictor. Evaluate a promising correction with full-ladder
T2 and conditional full T3 before accepting it. The existing E41 short path is
an optional later proposal/sensitivity evaluator if its practical value is
demonstrated. A full ladder is not mathematically necessary for every model
sample; the complete two-profile forward baseline took 15.2 minutes inner wall
time. E45.4 completed both forward profiles; its separate cold audit
is still pending at this update. Do not begin the next design or campaign yet.

## Facts and existing mechanisms

- `research_e41/branch.py:109–146` already calls three E37 forward logical arcs
  followed by one E38 reverse arrival arc. Forward refusal returns before the
  reverse dispatch. This is the requested four-arc path; it does not require a
  new force model, integrator, optimizer or variational subsystem.
- `research_e37/flight.py:40–175` starts from the original mission initial state
  and mass, carries actual propagated state/mass, uses original origin slots
  0/1/3 and profile settings, and retains sampled environment/collision/dry-mass
  guards, TNW admission, mass law, exact native starts and exact endpoint
  receipts. `research_e38/flight.py:17–143` supplies the guarded signed reverse
  burn. Approximate-model status does not waive any of these checks.
- The short path is not guaranteed to complete. E41 case39 stopped at its day
  endpoint; E43 subsequently measured a native +2^-41 s inequality despite
  matching projected float labels. ADR0445 and ADR0449 preserve those consumed
  refusals. A fast refused row has no residual and must terminate under the
  proposed recipe; there is no automatic retry or fallback to a ladder.
- E45 success already requires fresh full-ladder T2/T3 left states to agree with
  authenticated unsplit case30/31 at the original day and ignition within
  10 m / 1e-4 m/s / 1e-6 kg, plus exact burn-prefix and saved-right mass lineage
  (`ADR0452:89–147`; `ignition_audit.py:58–149`). Thus repeating the fast anchor
  merely to obtain an initial cross-method comparison is unnecessary.
- The E41 solver/auditor consume 6x7 fine/coarse matrices and two noise values
  (`numerics.py:313–323,422,567`). Their arithmetic can serve an explicitly
  approximate model. The current campaign driver cannot be invoked unchanged:
  it requires a complete current 29-row stencil, rank admission and profile
  audit (`campaign.py:98–180,223–310`). Old rank6 is evidence about the saved
  old-center response, never a current high-fidelity rank proof.

## Smallest useful mathematical recipe

Let F_L be the signed six-component short-path seam and F_H the full-ladder
seam, using the same represented controls and each evaluator's admitted
physical/mass lineage. Start at the accepted case30 command, not the failed
case39 probe or a previous integrated endpoint. Once E45 succeeds, use its
measured F_H(u0) and the authenticated saved F_L(u0).

Use the defect-corrected proposal model

    Fhat_H(u) = F_H(uk) + F_L(u) - F_L(uk).

For affine SLSQP, this is simply the measured high-fidelity baseline plus an
approximate Jacobian times the proposed offset. First reuse the saved node0
fine/coarse Jacobians, accepted secant/Broyden update and complete saved partial
current columns with honest provenance. Do not initially buy 28 new full or
fast probes merely to reconstruct evidence already available. Invoke the fast
path selectively to screen a proposed correction or refresh a response column
when actual prediction deterioration or required closure precision justifies it.

The model error is

    F_H(u) - Fhat_H(u) = [F_H(u)-F_L(u)] - [F_H(uk)-F_L(uk)].

Agreement at the anchor does not bound this variation or its derivative in a
neighborhood. No formal convergence or uniform error bound is established by
the saved evidence. This is a guarded approximate predictor, with measured
high-fidelity acceptance furnishing the practical check. Preserve empirical
fine/coarse noise and observed model defects; do not relabel an unknown
discrepancy as zero or as a physical tolerance.

A complete, promising fast result is only a reason to consider the expensive
candidate. Reuse existing SLSQP constraints, independent frozen prediction
audit and two-block actual step rule. Evaluate that candidate freshly from the
mission initial state with the full ladder T2; compare its actual position and
velocity reductions to the high-fidelity accepted baseline and predictions.
The existing actual rule requires each open block to close or exceed five
noise units and achieve at least one quarter of its positive predicted
reduction (`numerics.py:620–648`); it preserves already closed blocks and the
mass/eligibility/reserve gates. Run fresh full T3 only for a T2 candidate passing
that rule. Its profile/checkpoint audit must pass before the candidate becomes
the new physically accepted center. Update the predictor with actual accepted
high-fidelity secants; contract or refresh it after completed poor predictions.

As closure approaches 10 m / 1e-4 m/s / 1e-6 kg, the anchor-sized method
discrepancy can itself be consequential. Use full-ladder refinements whenever
the approximate predictor cannot demonstrate useful reductions at that scale.
Final seam closure and guarded forward Mars-orbit confirmation remain strict;
neither a fast residual nor a corrected surrogate certifies them.

## Exact topology, not a runtime prediction

At the accepted hour bins, one full forward has 4,398 arcs; a new reverse adds
one. A short T2 pair has four arcs. Therefore:

| Work | Native arc constructions |
|---|---:|
| One successful short T2 model sample | 4 |
| One full-ladder T2 candidate, fresh reverse | 4,399 |
| Same candidate plus fresh full T3 | 8,798 |
| 28 short T2 probes, if justified | 112 |
| 28 full-ladder T2 pairs | 123,172 |

The per-sample topology ratio is 4,399/4 = 1,099.75. With q fast samples, p full
T2 candidates and a of those confirmed by full T3, the conservative count is
4q + 4,399p + 4,399a, in addition to the already required E45 baseline. Counts
change with endpoint hour bins; each trial needs its actual exact bound plan.

Long unsplit arcs contain more adaptive steps than hour arcs. No 1,100-fold
runtime speedup follows from arc counts. The now-observed E45.4 forward run
completed both profiles: **8,796 arcs in 911.553168458 s inner wall and
901.445552 s CPU**, with peak RSS **1,345,060,864 bytes** and **1,454,009,251
retained bytes before process.json**. These are aggregate two-profile metrics;
no per-profile time was measured. Root's outer wrapper reports 1,106.09 s wall,
1,019.72 s user and 73.35 s system; its wider scope must not be substituted for
the inner scientific-process measurement.

Authenticated E41 recorded 154 new arcs in 4,362.544916 s inner wall and
4,360.694052 s CPU; E44 recorded 50 different day-ladder arcs in 156.903 s inner
wall and 156.643 s CPU. E45 therefore completed many more arc constructions in
less aggregate time than E41's different campaign workload. This directly
rejects an arc-count-based runtime extrapolation; it does not measure a current
four-arc evaluation or a 4,399-arc full candidate including its reverse branch.

For scale only: if 28 new two-profile forward evaluations each cost exactly the
observed E45 aggregate, simple linear planning gives about **7.09 h inner wall**
and **40.7 GB retained payload**. That is a conditional estimate, not an observed
batch cost or quota. It excludes new reverse arcs, command-dependent adaptive
work, changing plan lengths, startup/audit/retention costs and throughput
variation. No exact time for 28 T2-only pairs can be derived by assigning half
the measured aggregate to each profile. The preferred first attempt avoids the
28-sample batch entirely.

## Measured E45 baseline update, pending separate audit

The saved process and result under
`/private/tmp/ariadna-e45-recovery-retained-20261225/run/` report normal return,
both profiles complete with 4,398 attempted arcs each, and no first error.
The process SHA256 is
`f7e8e30beae7240504ab9c0b17f9ffef30d76bad782ecc7a811fbc2340a5c975`;
the result SHA256 is
`dee910099c511a6f61fe75d90af607398064efc05226eb112e21ee146435fcd3`.
The cold audit was still running when this supplement was prepared.

Root reports same-profile archived-reference differences of **0.210064923 m /
2.6661e-8 m/s** for T2 and **0.125190933 m / 1.6553e-8 m/s** for T3. Final
T2/T3 agreement is **2.585195633 m / 3.9530044e-7 m/s /
2.796696e-11 kg**. These are numerical baseline/reference comparisons, not
physical truth-error bounds or a neighborhood discrepancy bound.

With unchanged commands, the new T2 seam is **14,393,288,539.23319 m /
978.8658704565202 m/s** and cutoff reserve **189.25153835915376 kg**. The seam
remains far open. Its small change from the old seam is a numerical-method
baseline difference, not an accepted optimization improvement. Current physical
Jacobian rank remains unknown; saved old rank6 and these profile comparisons do
not establish it. Once the cold audit is positive, these measured signed states
can anchor the existing approximate model without a fresh fast baseline.

## Lineage, authority and actual blockers

1. **Each mass is physical.** `branch.right_plan:74–101` derives T2 cutoff mass
   from that method's actual forward mass; full T3 must freeze the full T2
   cutoff7. Do not combine a fast-derived mass with a full-derived left merely
   because their mass residuals are below tolerance. A previously completed
   reverse may be reused only after exact cutoff7, command, profile, phase,
   epoch, context and source admission. If fast/full fresh burn parity proves
   those inputs identical, conditional same-profile reverse reuse is possible;
   the conservative table assumes a fresh reverse. No automatic reuse is needed
   to obtain the major savings.
2. **Fresh physical trajectory means original initial state.** The short path's
   origin changes at its original logical boundaries are existing coordinate
   constructions. They are not permission to seed from saved day/ignition
   states. The full path retains raw local6/mass and origin bindings through
   numerical checkpoints. No reset, rebasing, interpolation or relabeling.
3. **This needs a prospective campaign authority.** E41 is consumed and its
   receipt/anchor require exact historical source bytes (`__main__.py:88–132`,
   `anchor.py:121–165`); current source compatibility is not automatic. The new
   recipe must authenticate old saved model data under its original authority,
   bind current source/runtime/physical inputs and explicitly review the narrow
   compatibility bridge. Existing source/API controls and unchanged native
   evidence can be reused only to the extent that this fresh qualification
   explicitly admits them; old Q flags do not authorize a new dispatch.
4. **E45 is also fixed.** `ignition_contract.plan:154–164` accepts only case30;
   its evaluator hard-codes that plan and its logical origin transitions. A new
   trial is not authorized by E45's fixed invocation. The minimal implementation
   is an adaptation of the existing E41 driver/model gate plus a limited shared
   plan-driven full-forward kernel, exact per-trial plan/accounting/capture and
   existing audits. Keep frozen E45 entry/claims and legacy E41 behavior intact.
   No separate optimizer, new native backend or infrastructure subsystem is
   justified.
5. **Stops are scientific.** Preserve and stop on the first native/guard/TNW,
   exact-domain, capture/custody or full-profile refusal; preserve completed
   poor predictions and apply the declared trust-region response. Revisit the
   predictor only for observed discrepancy, model/representability stall or
   precision need. Do not prescribe a research iteration, time or sample quota.

Method recommendations remain prospective analysis, not new execution authority.
The added E45 measurements distinguish directly read process/result facts from
root-reported comparison/outer-wrapper values and from conditional estimates.
Only saved files were read; no tests, project imports, scientific/native calls,
replay, repository/index writes or Git mutations were performed.
