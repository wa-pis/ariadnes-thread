# Independent saved-matrix frontier study

This study uses only saved numerical operands. It performs no physical integration, consumes no campaign claim, changes no canonical repository file and imports no Moon-to-Mars module. The independently implemented frontier/selector oracles import no production module. A separate cold comparison invokes pure numerical production methods from an external pinned snapshot under native/physical-entry import guards.

## Current scope, provenance and formulation

The current signed baseline is 8,847,136,868.446993 m / 15.090393837281411 m/s. All thirteen retained rows and twelve original scoped observations were authenticated and the fine/coarse words reconstructed exactly, as in [review03](../published-step-independent-check-03/report.md). Only axes 3/4/6 move, each scaled by one degree; complementary physical derivatives remain undefined and their controls stay frozen. SI conversion occurs once. The infinity box is at most 0.125; global controller radius 1.5 does not enlarge it. The entire box satisfies the angular, epoch and fuel domain because the duration/mass coordinates are frozen. Both residual blocks are open.

For each beta the independent solver maximizes worst fine/coarse positional gain, with both speed gains at least beta, the original fine/coarse caps/progress, fixed controls, and the original physical domain. Every selected nominal point passes an exact rational check of the original gate-unit affine caps as well as direct SI progress. Study-only strict interiors are 0.001 m position and 1e-12 m/s speed, and the plotted speed endpoint is 1e-8 m/s below its certified feasible ideal. These tighten numerical discovery without relaxing any gate.

The attainable worst-speed maximum is bracketed by 0.408228747852516 and 0.408228748318 m/s. At the minimum required speed progress the worst positional gain is 15787.321572859 m.

## Numerical and mathematical verification

The current frontier has 44 adaptive points. Each point has an exact feasible lower witness and an independent convex norm-support upper bound with a gap at most 0.05 m. Whole intervals are bounded: endpoint dual support lines provide an upper envelope, and convex combinations of feasible endpoint controls provide a lower chord. Refinement stops only when their uniform separation is at most 5 m. No research quota was substituted for this numerical resolution. The smaller-box sensitivity frontiers use the same criterion.

Support vectors are rational and their squared norms are checked at most one. Nonnegative dual weights are explicit. Norm square roots are enclosed by integer-square-root rational intervals; the LP merely discovers a valid weak-bound witness. Every exact support bound concerns the finite saved affine model, with no nonlinear physical interpretation.

The independent analytic bounds from review03 also remain valid: without any speed constraint, fine position gain is at most 35,932.090118364 m and coarse at most 35,931.876901948 m. With speed nonworsening, coarse position gain is at most 15,787.349096410 m and fine at most 15,787.543341912 m. The coarse bound alone conservatively bounds a joint worst-case position objective subject to both speed constraints. The supplied support witness z0=(0.125,-0.00396519,-0.08986387), lambda=6585.1752468 s already gives 15,787.357603385 m; its tightened exact support gives the bound above.

For a signed position baseline r, velocity baseline v, response matrices A/B, norm-upper enclosures P/V, rational unit-ball supports a/b and lambda>=0, speed nonworsening implies `Delta_position <= P-a.r + lambda*(V-b.v) + R*||A^T*a+lambda*B^T*b||_1`. The support vectors need not be exact floating unit vectors: exact squared norms at most one and rational square-root upper enclosures suffice. All terms are exact Fractions. The independent epsilon dual generalizes this inequality to convex position weights and nonnegative fine/coarse speed multipliers.

The final frontier study used 714 numerical returns, including 374 unsuccessful solver statuses, and 221 dual returns. All raw returns remain retained. A solver failure flag is not promoted into success: exact primal/dual checks determine which discovered points enter the frontier. Final study resources were 4.059439 monotonic s / 3.954223 CPU s; peak RSS 341,966,848 B. Earlier completed attempts and their streams remain in attempt-01 and attempt-02.

## Choice comparisons on attainable scales

| Choice | Worst position gain, m | Worst speed gain, m/s | Original caps |
|---|---:|---:|---|
| E46-objective-current-scope-counterfactual | -16160.059320951 | 0.459615938786 | False |
| old-E47-published | 18.515978747 | 0.408225930918 | True |
| repaired-E47-unpublished | 17.640111816 | 0.408228722811 | True |
| P2 | 2595.871755285 | 0.400010017065 | True |
| P5 | 11833.648855859 | 0.360247654844 | True |
| new five-stage E47 default | 12635.777150447 | 0.326804392544 | True |

The adapted E46 row is a counterfactual replay of its balanced objective on the current three measured coordinates. It is not a historical E46 physical run, and its worsened position fails the original progress caps. Actual measured E46 coverage is reported separately below. The old and repaired E47 numerical repairs remain near the speed endpoint. They preserve meaningful speed progress while assigning negligible positional utility.

Original caps passing in the table does not imply a certified production proposal. The published original gap was 1.816236565887532e-7, exceeding 1e-7, so event1 retained candidate=None and confirmed=False with numerical-error/stop and no T3. The unpublished repaired proposal gap is 1.8173116526387276e-9. Its approximately 17.6401 m position forecast is only about 8.85 mm above the empirical five-noise position floor. Neither proposal has acquired physical progress through this review.

No fixed 98% retention is selected as policy. The 99/98/95/90% samples are diagnostic coordinates on the frontier. Three continuous criteria were independently compared using attainable position/speed ranges (ideal minus the opposite endpoint value):

| Diagnostic criterion | Worst position gain, m | Worst speed gain, m/s | Regret |
|---|---:|---:|---:|
| ideal_distance | 12185.685295 | 0.348097401838 | 0.228389851 |
| knee_chord_distance | 11739.780269 | 0.362819583820 | 0.256665939 |
| minmax_regret | 12637.744258 | 0.326697185940 | 0.199723525 |

Bisection evaluates the actual epsilon frontier for equal worst regret; bounded one-dimensional searches evaluate distance to the attainable ideal and distance from the endpoint chord. The selected controls, exact point certificates and all returns are saved. These criteria select different tradeoffs, so the final production rule must state its normalization and tie rule explicitly.

A separate independently implemented four-utility convex selector verifies minmax solutions directly, without using the frontier grid. Its exact supporting-plane box dual bounds pass the unchanged 1e-7 dimensionless gap test for both ideal-gain and attainable-range normalizations and all empirical-envelope sensitivity scenarios.

| Independent minmax oracle | Worst nominal position gain, m | Worst nominal speed gain, m/s | Exact theta gap upper |
|---|---:|---:|---:|
| ideal-gain-envelope-0 | 12636.627608 | 0.326758058056 | 0.000000000000099 |
| attainable-range-envelope-0 | 12637.750529 | 0.326696844020 | 0.000000000030553 |
| ideal-gain-envelope-1 | 12635.279564 | 0.326831478716 | 0.000000000663966 |
| attainable-range-envelope-4 | 12632.371743 | 0.326989494153 | 0.000000001565763 |

The independent selector sensitivity uses envelope multipliers 0/1/2/4. The controlled shifts are modest on the declared column-penalty model, while the much larger unmeasured nonlinear uncertainty remains unresolved. A column penalty is conditional mathematical robustness, not a physical uncertainty guarantee.

## Empirical and nonlinear sensitivity

The existing closed-block column-envelope screen has no active rows because both blocks are open. Fine/coarse first-derivative agreement therefore cannot certify the nonlinear forecast. Saved even responses yield only a diagonal proxy, omitting cross terms: original about 6.538 m / 0.004020 m/s, P2 about 15.311 m / 0.009302 m/s, P5 about 79.978 m / 0.048739 m/s in residual-vector norm. These are not scalar-gain error bounds, confidence intervals, or physical predictions. In particular P2's diagonal speed scale exceeds its approximately 0.00821 m/s affine sacrifice from the original point.

All current trust sensitivity remains inside the measured 0.125 box:

| Radius | Position ideal at minimum speed progress, m | Worst-speed plotting maximum, m/s | Adaptive points |
|---|---:|---:|---:|
| 0.03125 | 5581.810638 | 0.407911983252 | 41 |
| 0.06250 | 9150.940305 | 0.408228737852 | 46 |
| 0.09375 | 12469.630513 | 0.408228737852 | 43 |
| 0.12500 | 15787.321573 | 0.408228737853 | 44 |

## Actual historical measured E46 comparison

The mandatory measured input is docs/adr/experiments/0460/observed-e46.json, SHA256 88288ba6d7719e9d6db0c2e7c1e45521ed645328caf4de90c3325d7b8e4f6b63. Structured conversion preserves its fine/coarse/noise exactly. This is a different physical center with all seven coordinates measured: baseline 8,918,743,382.35913 m / 47.483507719436666 m/s. All tested radii are verified joint-open; closed flags are [false,false], rather than being forced by the new recipe.

The original retained comparison was authenticated against published Git blobs, and all sixteen E46/E47 saved points were recomputed independently; all eight original E47 exact gap fractions/lower bounds/feasibility checks reproduce. A separate cold guarded external-snapshot run calls E46 n.solve(balance_blocks=True) and repaired optimization.solve_legacy on the same unchanged input at all eight required radii plus 1.5. All eighteen proposals replay identically. These numerical recipe radii do not grant current three-axis coverage or a nonlinear physical validity radius.

| Radius | E46 position gain, m | E46 speed gain, m/s | E46 admitted | Original E47 position gain, m | Repaired E47 position gain, m | Repaired speed gain, m/s |
|---|---:|---:|---|---:|---:|---:|
| 8 | 1182049573.775202 | 46.213784010 | True | 1182049573.777813 | 1182049573.760664 | 46.213784012 |
| 4 | 593672821.811055 | 46.175217150 | True | 593672817.595001 | 593672818.070869 | 46.175217825 |
| 2 | 251968064.671941 | 46.268905978 | True | 251968064.679183 | 251968064.680506 | 46.268905976 |
| 1.5 | 146711015.816034 | 45.591212210 | True | 146711015.867510 | 146711015.906689 | 45.591212198 |
| 1 | 10694306.649214 | 45.561654385 | True | 10694305.646405 | 10694305.646405 | 45.561654517 |
| 0.5 | -133587138.241636 | 45.532097443 | False | 3911.660628 | 3910.777639 | 27.966086586 |
| 0.03125 | -16169165.105869 | 6.297417687 | False | 247.269416 | 246.386460 | 4.780467294 |
| 0.000976562 | -505155.082816 | 0.216763753 | False | 24.588660 | 23.705666 | 0.172287716 |
| 0.000488281 | -252576.480432 | 0.108520796 | False | 21.556220 | 20.673226 | 0.086316475 |

The radius-1.5 original row comes from the authenticated retained first proposal. Its exact gap and prediction words were independently recomputed, as were every historical comparison point. The 1.5 radius is included in addition to the eight declared historical comparison radii. All observed E46 baselines are joint-open; the conversion preserves that regime and every fine/coarse/noise word.

## Landed five-stage default: independent result

The new comparison uses external snapshot03, with pareto.py SHA-256 `79b668bf1c251f876881c4adad90b44a198ac8be5a64d8383c079d9af83631d2`. It is a numerical review of those bytes, not a claim that the concurrently edited canonical source has passed full source/native qualification. Its five-stage scoped proposal is admitted by the unchanged exact 1e-7 gap rule, and a separate cold process that blocks NumPy, SciPy and native/physical-entry imports reproduces the proposal exactly.

| Resolution | Position gain, m | Speed gain, m/s |
|---|---:|---:|
| coarse | 12635.777150447 | 0.326804392544 |
| fine | 12635.838790739 | 0.326831887855 |

Inactive control words, local and represented boxes, epoch words/order, angular limits, both original prediction caps and both fuel calculations independently pass. The physically accepted baseline reserve remains 159.93371319719733 kg; it must not be replaced by the domain arithmetic estimate. The new nominal control is `['0x1.ffffffffffff2p-4', '-0x1.6ce2ef3d7e23fp-6', '-0x1.53de2ecf2d63ep-4']` on axes 3/4/6.

The new rule subtracts the fixed whole-box empirical column envelopes 15.925125791 m / 0.000568953350 m/s from worst fine/coarse gains. These strengthen the old open-block caps. Its independently certified attainable-gain scales are 15767.648411082 m / 0.407609034921 m/s. The two selected conservative utilities are [0.8003636113414936, 0.80036361131532]. This explicit zero-nadir attainable-gain rule differs from the diagnostic attainable-range normalization and from the pointwise column penalty in the independent sensitivity oracle.

All serialized exact conic certificates were independently recomputed using only stdlib Fraction arithmetic: 20 proposals, 85 stages and 122 candidate proofs across old failed and new snapshots. The scoped five-stage maximum gap is 8.311301408537753e-11. The proof minimizes a convex objective tangent plus nonnegative affine/conic support terms over the exact rational box; support vectors lie in the unit ball. A second semantic audit binds those cone operands to the actual measured baseline/matrices, original domain/caps and the fixed-box envelope. The mathematical claim is confined to the saved affine program.

The tie rule is ordered position then velocity polish, using the first certified numerical return and then a separately certified seed fallback. Every rejected raw polish point and every attempted proof remains in the proposal. The previous six-stage minimum-offset attempt refused; that source snapshot and its raw receipts remain preserved. A certified seed fallback satisfies the same exact stage problem and tolerance, rather than relabeling an infeasible raw optimizer return.

At the new selector worst speed, an independent nominal epsilon solve and support certificate bound any positional improvement above the selected point by 2.36818815421e-08 m. Thus the new point also lies on the independently certified nominal finite-model frontier to that resolution. Its attainable-range regret is 0.199848265; the diagnostic range-normalized minmax oracle has regret about 0.1997235. Their small difference follows the declared normalization and empirical penalty.

Absolute 99/98/95/90% attainable speed-retention coordinates are diagnostic only. They are computed as a fraction of the certified attainable worst speed gain; they are not a selected policy or an execution quota.

| Absolute speed retention | Worst position gain, m | Worst speed gain, m/s | Position certificate gap upper, m |
|---|---:|---:|---:|
| 99% | 1298.318738 | 0.404146460374 | 0.000004249822 |
| 98% | 2578.999077 | 0.400064172902 | 0.007297591813 |
| 95% | 6421.036296 | 0.387817310460 | 0.000000295197 |
| 90% | 11537.264421 | 0.367405875627 | 0.001053427496 |

## New default on the actual historical full measured E46 matrix

The same nine radii were replayed against the unchanged measured E46 matrix, using its different physical center and full seven-control scope. Fine/coarse/noise words remain identical. Every pure numerical call replayed exactly; snapshots stayed unchanged and native/physical entry guards recorded no attempts. Uncertified endpoints remain refusals and provide no admissible correction.

| Radius | New default admitted | Worst position gain, m | Worst speed gain, m/s | Refusal |
|---|---|---:|---:|---|
| 8 | False | — | — | uncertified-endpoint |
| 4 | False | — | — | uncertified-endpoint |
| 2 | False | — | — | uncertified-endpoint |
| 1.5 | True | 232566666.537400 | 29.884422823983 | — |
| 1 | True | 145491588.726326 | 26.164644936388 | — |
| 0.5 | True | 82674268.747442 | 15.561882534285 | — |
| 0.03125 | True | 10126686.393740 | 2.992891136318 | — |
| 0.000976562 | True | 337616.215224 | 0.115044587514 | — |
| 0.000488281 | True | 168958.906646 | 0.057688799058 | — |

The new selector admits radii 1.5/1/.5/.03125/.0009765625/.00048828125 and refuses at 8/4/2. Those failures are material numerical coverage limits, even though refusal is correct gate behavior. They must be assessed by the production qualification owner before treating the new method as qualified across the full declared radius set. The current scoped result passing does not erase the full-matrix refusals.

At radii 8 and 2, the endpoint-0 fine-speed core cone fails exact squared primal feasibility, despite small gaps of 6.89215e-10 and 8.16568e-9. At radius 4, endpoint-1 is primal feasible but its 2.13218e-7 gap exceeds the unchanged 1e-7 threshold. These are separate causes and all candidate proofs/raw returns are retained.

The 27-call historical new-source comparison used 5.254699 monotonic s / 5.286496 CPU s, peak RSS 98,467,840 B. The scoped cold propose used 0.910972 s / 0.952461 CPU s, and the separate optimizer-free replay used 0.057918 s / 0.057918 CPU s. These saved-matrix costs do not predict integration costs.

## Empirical uncertainty and nonlinear limits

At the new selected point the pointwise empirical column envelope is 9.805106114 m / 0.000361825055 m/s. The fine diagonal even-response residual-vector proxy is 81.433234947 m / 0.049349480290 m/s. Coarse is 81.432478025 m / 0.049348990383 m/s. These are large relative to fine/coarse disagreement, particularly for speed, and require explicit attention before physical validation.

Both column envelopes and diagonal even proxies are empirical diagnostics. A fixed whole-box column envelope is conservative for its declared linear column-perturbation model, but it does not bound physical curvature. The diagonal even proxy omits unmeasured cross terms and higher orders; it cannot establish a quadratic remainder or a nonlinear physical gain. None of the position/speed numbers here establishes T2/T3 progress, physical equivalence or mission closure.

A second independent selector sensitivity directly matches the new fixed-box envelope form, recalculating the attainable endpoint scales at multipliers 0/1/2/4. It retains the stricter study interiors and independently proves each global four-utility optimum within 1e-7. The multiplier-1 point differs from the production position gain by only about 27 micrometres and speed gain by about 1.5e-9 m/s; exact bitwise equality is not asserted.

| Fixed-box envelope multiplier | Worst nominal position gain, m | Worst nominal speed gain, m/s | Exact utility gap upper |
|---|---:|---:|---:|
| 0 | 12636.627509 | 0.326758063448 | 0.000000000452008 |
| 1 | 12635.777177 | 0.326804391079 | 0.000000000109353 |
| 2 | 12634.925672 | 0.326850759653 | 0.000000001892753 |
| 4 | 12633.219118 | 0.326943620364 | 0.000000005088976 |

These conditional envelope changes move the selected nominal position by metres, whereas the unmeasured nonlinear diagonal speed scale remains about 0.04935 m/s. The sensitivity therefore supports stability within the declared empirical linear-column model and cannot establish nonlinear physical robustness.


## Physical utility and measurement cost

The first E47 forward endpoint defect was independently re-authenticated and reconstructed as 130,124,601.383435 m / 17.720391137 m/s; reverse was 5,337.481015 m / 0.814204940 m/s. It came from one mixed direction and does not identify individual defective columns or bound current curvature. Forward support includes 0/1/2/5, so arrival duration 5 is part of that caveat.

Arrival-only refresh was actually measured at 4,410 new arcs, twelve signed probes, and 48,378 reused dependencies. With F=4,398 forward arcs, conditional two-width costs are F+12=4,410 for arrival3/4/6; 12F+12=52,788 for departure0/1/2; 4F+4=17,596 for one forward-affecting direction; and 17F+28=74,794 for all seven. Duration changes may change F. Directional measurement needs a prospectively qualified contract. A fresh independent T2/T3 pair cost 2(F+1)=8,798 in the first E47; future reuse requires its actual lineage/admission contract.

Arrival-only is cheap per refresh, but its approximately 15.8 km local speed-preserving reach is tiny against the 8.847e9 m seam residual and the roughly 585,158 km historical comparison gap. A changed center can require another response measurement and every correction still needs physical T2/T3 gates. No linear extrapolation of iteration count or promised savings follows.

Partial departure or informative forward directions can test the endpoint with the dominant prior forecast defect. Their current derivatives and benefit are unknown until measured. A full seven-control refresh can reveal coupled opportunities at higher one-time cost; it does not establish full rank or improved convergence in advance. The historical full measured matrix is not reused as current response. If broader measurement is justified by inefficiency rather than certified subspace refusal, that is a prospective protocol decision requiring the proper OpenSpec/ADR/qualification path. A numerical failure cannot serve as physical evidence of subspace insufficiency.

## Standalone figures

![Position versus speed](01-position-vs-speed.png)

![Maximum speed zoom](02-speed-maximum-zoom.png)

![Original point and normalized frontier](03-original-point-and-normalized-front.png)

![Fine/coarse disagreement](04-fine-coarse-disagreement.png)

![Trust cap sensitivity](05-trust-cap-sensitivity.png)

![Active constraints and empirical diagnostics](06-active-constraints-and-uncertainty.png)

## Reproduction and retained evidence

Run study.py with the pinned space-nav Python to reproduce the frontier, selector_oracle.py and fixed_box_selector_sensitivity.py for independent minmax certificates, and audit_original_comparison.py plus audit_first_e46_proposal.py for retained original E46/E47 arithmetic checks. compare_measured_e46.py runs only against an explicit external source snapshot and writes a new named output. run_scoped_default.py has separate propose and optimizer-free check modes. extend_new_default.py independently evaluates the pinned new point and absolute retention coordinates; figures_new_default.py generates the six final standalone figures. audit_new_conic.py and audit_saved_input_binding.py independently check exact serialized certificates and their saved-input binding. The production snapshots, source inventories and every numerical refusal remain separate.

Preserved failures also include a Python-version mismatch during cold import, and the first independent extension using the wrong low-speed interpolation anchor. Its driver and failure streams remain in extension-attempt-01; it admitted no result. That first extension failure path did not serialize its transient numerical returns, which is an evidence limitation. The corrected extension saves all returns even if it fails. No failed return is promoted into a physical or certified correction.

Machine-readable evidence: [frontier SI CSV](frontier-SI.csv), [algorithm comparison SI CSV](algorithm-comparison-SI.csv), [study result](report.json), [interval certificates](interpolation-certificates.json), [all numerical returns](all-numerical-returns.json), [all dual returns](all-dual-returns.json), [selector oracles](independent-selector-oracles.json), [fixed-box sensitivity](independent-fixed-box-selector-sensitivity.json), [new default comparison](new-default-independent-extension.json), [exact conic audit](new-conic-independent-fraction-audit-02.json), [input binding audit](new-conic-saved-input-binding-audit-01.json), [original comparison audit](retained-original-comparison-independent-audit.json), [historical new-source comparison](measured-e46-new-default-comparison-03.json), and [pins](pins.json). No full source/native qualification, physical validation, mission closure or new execution authorization is asserted.
