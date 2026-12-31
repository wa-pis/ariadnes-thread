# 0465 — Select E47 Pareto gains with conic certificates

Date: 2026-12-31 (Europe/Samara)
Decision status: accepted under the explicit prospective plan correction
Implementation / verification status: selector and finite owners verified; Full03 failure and completed Full04/Q0465 retained below. Published184-source execution now has a controller-accepted Pareto T2/T3 pair in [ADR0466](0466-retain-pareto-pair-and-select-full-response-validation.md); its genuine cold/countersign and actual all-seven starting plan passed; distinct derived Q0466, final-Q cold admission and independent candidate review now pass; canonical retention completed; publication/CI/preflight and next execution remain pending in that result record. The checkpoint below preserves its recorded historical status.
Scope / milestone: E47.7 / M3 task3.9, unchanged d0004-t0001
Measured base: published `ea9676c41b8e8c8bee094aca5467e86aaec9e5b4`; prior uncommitted183-source repair `b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e`
Supersedes: [ADR0460](0460-constrain-closure-aware-trajectory-corrections.md) and [ADR0464](0464-refine-open-block-solver-cushion-and-analytic-ci-oracle.md), prospective joint-open selection/discovery only
Related: [active requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md), [ADR0463](0463-retain-scoped-e47-response-and-certificate-refusal.md), [ADR0464](0464-refine-open-block-solver-cushion-and-analytic-ci-oracle.md)

## Context and constraints

The [user's plan correction](experiments/0465/baseline-evidence/qualification-interruption-01/user-plan-correction.txt) requires independent reproduction before another
physical proposal, a Pareto-aware selector, completed CI repair, fresh integrated
qualification/publication and automatic continued science under the standing
grant. Preserve all completed and interrupted calculations. Do not replay
consumed scoped01 or change its accepted pair, measured scope or receipts.

Independent saved-data checks reproduce P1–P5. P2 predicts position gain
2595.877806857m and speed gain0.400023553317m/s (coarse2595.871755285m and
0.400010017065m/s). The published failed-certificate proposal predicted
18.515978747m and0.408234398031m/s using independently enclosed SI norms
(the recorded gate-unit subtraction gives18.515979052m). The position-gain ratio140.196629
and retained speed gain97.988694% describe this affine comparison only.
The relative-quadratic objective prefers its original point consistently with
its declared normalization; the new question is how to share attainable gains.

Rational supporting inequalities bound unrestricted local position gain by
35932.090119m fine /35931.876902m coarse. With coarse speed nonworsening,
the supplied dual support gives15787.357604m. This bounds the current measured
box, not the physical mission or successive refreshed centers. Fine/coarse
agreement does not bound curvature. Saved symmetric probes show larger even
responses than derivative discrepancies, and unmeasured cross terms remain.

The prior full qualification's portable lane passed12711 tests with53 historical
skips. Live was terminated before its terminal verdict. Targeted launchd evidence
establishes loginwindow removal, launchd SIGTERM to observer7349 and forwarded
termination of worker7354; the cause of loginwindow's request is unknown.
No complete full/Q receipt exists. A quiescent snapshot matched all9804 checkout
files, index, sources, runtime, inputs and permanent claims before new edits.
The interrupted attempt and temporary power cleanup are preserved externally;
its portable result cannot qualify changed algorithm bytes.

## Options considered

- Keep equal relative squared residuals: reproducible, but sacrifices almost
  all available position gain for a small additional velocity gain here.
- Fix a weight or retain98% of speed gain: arbitrary and tied to one matrix.
- Choose a plotted knee: sensitive to parameterization and sampling.
- Minimize maximum regret normalized by certified attainable gains: explicit,
  symmetric in the two physical norm gains, convex and independently auditable.

## Decision and rationale

Introduce a versioned joint-open selector within the existing E47 optimization
entry and durable controller. Keep historical recipes/auditors and the existing
one-open/closed-block quadratic path. Reuse the physical Domain, scopes, trust
boxes, measured models and unchanged physical acceptance.

For each block, solve its robust endpoint problem over the same useful-progress
feasible set. Let B_b be a rigorous lower enclosure of the baseline norm and
U_b an attainable upper enclosure of the worst fine/coarse screened norm.
Require H_b=B_b-U_b>0. Independently certify the endpoint optimality interval.
Minimize tau subject to each screened norm at most U_b+tau H_b,
0<=tau<=1 and all original constraints. This minimizes worst normalized regret
in attained norm gain, without interpreting represented endpoint approximations
as exact ideal points. Retain the effect of their certified uncertainty.

Use a documented epsilon-constrained polish preserving the compromise's gains
and a deterministic tie rule. The minimal implementation has five stages:
position endpoint, velocity endpoint, minimax regret, position polish and
velocity polish. Within each stage, use the first independently certified
represented solver point, then the separately certified preceding-stage seed.
A seed must pass the CURRENT objective and original caps. This rule does not
claim unique null-space controls across platforms. The optional sixth
minimum-control-norm objective was rejected after its separate certificate
refused; it was unnecessary to the declared compromise and no primary cap
was widened to admit it. Do not square a variable affine norm cap and
mislabel the resulting indefinite expression convex. Certify the actual conic
problem: norm support witnesses of norm at most one, nonnegative multipliers,
exact rational primal feasibility and a box-supported weak-duality lower bound.
The gap threshold remains1e-7*max(1,abs(dimensionless objective)). Every stage's
raw returns precede derived work and survive refusal; cold audit imports no
scientific/optimizer modules and reconstructs the selection.

Expose each variable cone's already implied affine cap-nonnegativity row.
It gives a direction-independent gain bound near zero residual, where a radial
support alone can make dual recovery unreliable. Numerical discovery may refine
individual cone cushions after a failed exact certificate: increase a cushion
for its measured primal excess, or limit its dual-weighted share of the unchanged
gap. Keep every attempted raw return, guard and proof. Continue only while the
exact numerical merit strictly decreases and the guard has not repeated; stop
on unchanged guards, malformed/nonfinite results or stagnation. These are
discovery diagnostics and equivalent constraints, never physical evidence or
an alternative admission rule. The mathematical five-stage feasible sets and
the original exact certificate gate stay fixed.

Column-envelope/noise screening is empirical, including for open blocks; it
cannot certify nonlinear physical gain. Report physical SI gains, robust
fine/coarse forecasts, model disagreement, constraint margins, numerical error,
probe even responses and missing cross-term information separately.

Before a new physical correction, compare saved E46/original E47/numerically
repaired E47/new selector where mathematically comparable. Reproduce the
epsilon-constraint frontier adaptively and examine endpoints, knees, normalized
distance, regret, trust radius and uncertainty sensitivity. The production
selector uses one explicit criterion, not a combination of plotting heuristics.

Complete the independent CI fixture repair without weakening production runtime
identity. Inspect both remaining performance-branch commits rather than merging
old scientific/status files. Group final implementation before one necessary
fresh frozen portable/live/source/native qualification and required hosted CI.
An owner proof must cover actual launchd service attribution and client-lifetime
cleanup; PPID1 and different coalitions alone did not prevent this interruption.

Use one explicitly built finite native application with separately pinned full
qualification and scientific controllers. Distinct intent schemas retain their
actual purposes; a full or artificial diagnostic intent grants no scientific
authority. The scientific controller must observe its actual native parent,
match that executable/hash to Q's lifecycle proof, then construct the existing
native-entry plan and confirmation with that actual birth. Registration and
kickstart run from that controller, not the interactive requester. Keep the
maintained `owner.py` and `one_shot.py` admission unchanged. Qualify final paths
and hashes before freezing the complete checkout; reusing the former requester
identity or carrying a proof across a different native executable would fail
the existing admission contract. No compiled native bundle is committed.

The six-file CI756 fixture repair supplies a deep-copied current runtime before
hashing the artificial parent and shares it through a guarded lazy session
fixture; the original historical default stays unchanged. Two remaining
performance commits2dd0c11/0d3188b were reviewed and selectively applied in ten
compatible infrastructure files, excluding their stale state/task documents.
Their passive counters and signal-boundary repairs do not claim a speedup.

CI757 on the published base subsequently timed out after300 portable minutes,
with four known runtime setup errors and no terminal pytest summary; quality
and live passed. The [independent deadline review](experiments/0465/ci-evidence/ci757-timeout-independent-review-01/report.md)
compares its start intervals with an older complete run, keeping their distinct
measurement scopes. Operational portable headroom is now345 minutes within a
360-minute job, leaving15 minutes for preparation/evidence. This changes neither
test selection/order nor any scientific tolerance and does not guarantee future
completion. The [retained CI packet](experiments/0465/ci-evidence/members.json)
keeps earlier fixture checks, terminal CI757 and the exact two-file deadline
patch;152 focused infrastructure checks pass. Final integrated hosted CI is
still mandatory, including actual current Linux runtime/cold-entry coverage.

## Consequences and revisit conditions

Additional offline solves are cheap relative to retained T2/T3. Endpoint or
selection numerical failure is distinct from infeasibility and does not expand
coverage or contract radius. An accepted scoped move invalidates its local
model. Evaluate the informative next measurement from observed error, local
utility bounds and physical cost; prospective protocol changes require their
own explicit specification and qualification, not a fabricated restricted refusal.
No linear iteration-count extrapolation or global physical limit is inferred.

The first qualified candidate must pass ordinary preflight/full T2/conditional
independent T3; compare actual and predicted gains before judging efficacy.
Continue automatically under the user grant. Mission, dates, seven controls,
2000/500kg, engines/forces/kernels, TudatPy/SPICE, fuel, seam/profile gates
10m/1e-4m/s/1e-6kg and final unreset1000m/.01m/s remain unchanged.

## Evidence and verification

The immutable [baseline member manifest](experiments/0465/baseline-evidence/members.json)
pins71 files/10,467,385B. [Independent saved arithmetic and bounds](experiments/0465/baseline-evidence/published-step-independent-check-03/report.md),
[interruption review](experiments/0465/baseline-evidence/qualification-stop-independent-review-01/review.md),
[quiescent preservation](experiments/0465/baseline-evidence/qualification-interruption-01/result.json)
and [CI/branch review](experiments/0465/baseline-evidence/hosted-ci-and-performance-independent-review-01/review.md)
preserve the actual outcomes and their original absolute identities. The
retention scanner's own-pattern false positive and incomplete first copy remain
external under `pareto-integration-01/retention-failed-01`; the corrected packet
has a distinct actual successful receipt. No original scientific data changed.

The actual Full04/Q checkpoint below is authoritative; publication, exact-head hosted CI, scientific preflight and the first physical comparison remain separately gated.
The separate [independent frontier study](experiments/0465/pareto-evidence/pareto-frontier-independent-study-01/report.md)
and [retention manifest](experiments/0465/pareto-evidence/members.json) preserve
688 files/28,874,800B, including six figures, adaptive interval certificates,
actual historical E46 comparisons and the rejected implementation snapshots.
The reviewed five-stage snapshot predicts worst gains12635.777150m and
0.326804392544m/s; its five exact certificates and independent input binding
pass. This is not qualification of later edited bytes or a physical result.

Additional controller regression exposed a near-zero norm endpoint dual
recovery failure after two artificial accepted pairs. The historical full
measured matrix also refuses radii8/4/2 in that snapshot: exact primal
feasibility fails at8/2, and the unchanged gap fails at4. Preserve those
refusals while repairing numerical discovery; do not infer physical
infeasibility, contract the physical radius, expand coverage or weaken gates.
The subsequent 184-source candidate `a2dbd04c…` adds the equivalent cap rows and
certificate-driven numerical refinement. 110 focused tests and separate cold
scoped replay pass; the artificial controller closes after three pairs. Eight
historical radii admit; radius2 still refuses a feasible endpoint at
gap1.5422942589e-7>1e-7. This is a declared numerical coverage limit, not a
physical impossibility claim. The [final independent review](experiments/0465/final-independent-review/report.md)
found no blocker in the exact 184-source candidate: 47 stages, 50 attempts,
69 candidate proofs, 58 raw optimizer returns and 98 dual returns were checked
against independently reconstructed original inputs. A separate guarded cold
process exactly replayed 28 saved proposals; 13 negative controls were refused.
At the final point's nominal speed, a separate dual bound limits any dominating
affine position gain to 2.36842e-8 m. This is finite-model epsilon efficiency,
not exact or physical Pareto membership. Complete full/native qualification
remains required for these candidate bytes.
The immutable [numerical repair packet](experiments/0465/numerical-evidence/members.json)
retains the failed and final numerical attempts, eight source variants and
actual process receipts. A separate root controller regression passes 48 tests
with two explicitly deselected cold-entry cases; 24 adversarial checks also
pass, including four added corruptions of nested refinement guards, counters,
proofs and attempt order. These focused results do not replace full qualification.

The [actual saved-parent admission](experiments/0465/pre-full-checks/result.json)
also passes on the selected 184 production sources: genuine parent/seed assembly,
guarded cold static/propose/check and real-store frozen-proposal admission all
returned raw0/exit0 with empty stderr. Outer monotonic times were 633.932s,
2.792s and 401.369s respectively; original parent custody, initial state and
the four permanent claims stayed unchanged. Exact seed/prefix/review/proposal
bytes are retained prospectively, without science authority. The
[pre-full retention manifest](experiments/0465/pre-full-checks/retention-members.json)
preserves 67 files/116,905,453B. Its original producer had hashed its own stdout
while empty; the completed wait4 receipt separately authenticates the final
750B stdout. Both original manifest and failed first-retention receipt/partial
are preserved; no saved scientific operand changed. The packet's earlier
owner replay applies to its recorded controller only; final lifecycle evidence
and complete full/native Q remain separate gates.
The [final-owner supplement](experiments/0465/pre-full-final-owner-checks/result-04.json)
subsequently replays the final960/evidence04 binding on those unchanged genuine
saved results, with an actual raw0 receipt. Its separate
[completed inventory](experiments/0465/pre-full-final-owner-checks/retention-members.json)
records the producer manifest's own then-empty self-entry explicitly; original
packets and final manifest bytes remain verbatim.
The [finite-owner packet](experiments/0465/qualification-owner-evidence/members.json)
retains the exact repository controller960573 and final04 evidence, maintained
five-case proof, earlier failed variants and build-source receipts: 2,516 files
and119,226,893B. The final controller sustained35.049s of measured progress after
actual synthetic-client attributed-service cleanup; explicit cancellation and
the real Make/Conda/pytest/grandchild cancellation also passed. Birth-aware
checks found all five descendants gone, and106 recorded identities/29 jobs
plus temporary power assertions quiescent. A proof-enabled full-like snapshot
and seven focused checks passed. Thirteen generated binary/build/cache files
remain external with exact pins; this packet requires those original runtime
dependencies for replay. These finite artificial proofs do not establish full
Make success, actual user-application quit survival or any scientific result.
The separately pinned scientific controller828348 also passed its actual finite
boundary/cancel02 diagnostics on that same native executable: raw0/exit0,
48.834s total, more than35s of continuing progress after the synthetic requester
exited and its attributed control service was removed. Explicit cancellation
returned raw15/exit-15; both work/power jobs disappeared. Quiescence checked14
recorded births and five exact launchd targets. Sixty-nine shared focused
checks, final Ruff and a separate root cold replay of evidence02 passed.
Startup cancellation and genuine compact native JSON have regression coverage.
Raw evidence remains external at
`/Users/agrudin/ariadna/e47-implementation-20261229/science-owner-controller-01/`;
At the Full03 checkpoint retention remained separate; its actual later status
is recorded below and cannot change controller828348 or native executable pins. Full Make and scientific
entry admission remain mandatory separate gates.
## Failed Full03 and test-only correction

Full03's complete portable log records one failed,12,844 passed,53 historical
skips and532 deselected in10,199.59s. The failure is
`test_watchdog_is_active_before_first_request_read` line208: its expected
TimeoutError was caught, then outer elapsed0.161871542s exceeded the test's
0.15s assertion. The trace establishes no import, scheduling, CPU-delay or
clock cause. Make exited2/raw512 after10,212.535633166s, with10,105.382141 CPU
seconds and peak RSS1,921,613,824B. Live never started; no new Q was written.
Raw results remain external at
`/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-03/`;
[selected failure/watchdog custody](experiments/0465/failed-full03-evidence/retention-manifest.json)
retains the exact raw results, terminal review, original/corrected test and
independent watchdog controls. The original external full tree remains preserved.

The historical checkout matched before/after, with no cancelled signals.
Independent terminal replay confirmed raw0 owner audit with successfalse and
cleanuptrue, all six exact process births and work/power jobs absent, and the
temporary power assertion released. Root released the historical snapshot
before the test-only correction; later checkout bytes are not that frozen tree.
The184 production digest, scientific sources, owner960573, scientific
controller828348, component/native proof and proposal remain unchanged.

The correction replaces only that outer150ms assertion/stimulus with the
watchdog contract: an armed one-shot timer within the existing episode cap,
active callable handler, unblocked SIGALRM and real own-process delivery at the
first request, then exact timer/handler/mask restoration. An incoming blocked
mask and callable sentinel make restoration checks nonvacuous. The production
cap/deadline/physical gates are unchanged; four separate actual-expiry tests
remain. Root's affected module plus those four tests passed35/35 in12.00s,
raw0/exit0/empty stderr; whole src/tests/scripts Ruff02 also returned raw0/exit0
with empty stderr. The held candidate's seven negative controls and independent
saved-raw review remain separate evidence, not a full-suite result.

## Full04 checkpoint and remaining scientific gates

Full04 ended naturally with Make exit0/raw0 and no cancellation. Full04 source184 remains `a2dbd04c…`;
its actual [Make result](experiments/0465-qualification/full/result.json),
[owner completion](experiments/0465-qualification/full/owner-completion.json)
and frozen checkout/index/runtime/inputs/claims plus power/job verdict:
`/Users/agrudin/ariadna/e47-implementation-20261229/qualification-full-launch-preparation-02/commands/root-verdict.stdout` SHA256 `4fad01bc22f55271a514f7e294a7bcd7d591afecfde601ca4fd2795ea68a28de` (actual root frozen/owner/power/claims verdict passed).
[Suites](experiments/0465-qualification/suite-summary.json): portable
12845 passed / 53 skipped /
532 deselected in 11104.89 s;
live 532 passed / 0 skipped /
12898 deselected in 1429.94 s.
Make monotonic elapsed 12582.627681792 s / wait4 CPU
12473.195308 s / maximum RSS 1998553088 bytes.
Resource scopes and observational timestamp limits:
Make CPU/RSS are its recorded wait4 measurements; per-lane CPU/RSS remain unmeasured. Make elapsed is monotonic and lane durations are pytest-reported. Timestamp observation gaps do not establish an OS clock jump. Actual inspect03 and one old Full02 cov1 control03 ended raw0 with all29 payload/metadata contracts preserved; the previous cov0 control02 and failed01 temporary remain. No bulk03 ran after capacity pressure resolved. The net volume-availability increase17,108,176,896B is unattributed and cannot be claimed as reclamation from one558,594,219B file. [Resource closure](experiments/0465/resource-preservation-evidence/full02-cow03-resource-closure-independent-01/report.json), SHA256 `72a8008cf8d0e25a94740a11dee806011edd8449d69f6ae8c66ba1d85d27f676`; no unmeasured peak or causal cleanup quantity is inferred. No OS-clock, import, scheduling or
CPU-delay cause is inferred from Full03's elapsed assertion.

The external root is
`/Users/agrudin/ariadna/e47-implementation-20261229/numerical-ci-qualification-20261230-04/`.
The adjacent launcher is `qualification-full-launch-actual-04/full-launch.py`;
commands/stage remain plan-bound under `qualification-full-launch-preparation-02/`.
`postfull-retention-readiness-02/check-readiness.actual-full04.py` requires actual
postfreeze intent/head/plan bindings. The actual Full04 retainer completed successfully; failed Full03 remains separate. Distinct [Q0465](experiments/0465-qualification.json), SHA256
`8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40`; actual retainer terminal and independent admission:
[Retainer](experiments/0465/science-owner-evidence/postfull-retention-readiness-02/retainer-process.process.json) raw0/exit0, SHA256 `0e81ff16a892d895c03da817ab2e35bd79526b69d993fdb79f0e4e1d60926745`;
[independent cold admission/custody](experiments/0465/actual-full04-q-independent-admission-01/custody-review.json), SHA256 `337c4fdadb9cd45f66677a5ca41acc0340af83c9bf676f621505773d7d219479`. Check genuine full/native,
runtime/source/API, seed/prefix/review and lifecycle scope; no old-Q carry-over.
The separate [raw-package custody review](experiments/0465/actual-full04-q-custody-independent-review-01/report.md)
passed7,144 checks, including original pytest-5 archive reassembly and the extra
suite/snapshot fields that the maintained receipt does not authenticate implicitly.
Science-owner828348 text retention: completed guarded text copy, 1441 files/3995696B; members SHA256 `97596f8a487492695033982d0005de142d5cc6bee54e4684209fa139466e855b`; artificial mechanism evidence grants no scientific outcome.
The [members manifest](experiments/0465/science-owner-evidence/members.json)
records that completed copy under the actual Full04-retainer/Q gate.
Artificial boundary/cancel proof remains separate from real scientific entry.

The Full04 checkpoint above is complete. As of2026-12-31T09:41:09+04:00, publication, actual remote verification, all four exact-head CI jobs and scientific preflight remain pending.

After actual publication/remote, four-job exact-head CI, preflight and native-owner admission, continue the full campaign automatically without another confirmation or iteration quota. Compare full T2/conditional T3 gains, model error/adequacy and cost before selecting the next scope. E47.7/f/g, campaign and unreset closure remain open; keep later receipts external.
Workflow `bbb60fe3…` and external CI validator `9b87c054…` require genuine
final-HEAD evidence. A later documentary commit creates a new HEAD requiring
fresh CI. Actual canonical JSON inputs/template/intent/preflight/receipts remain
external; the observed native owner creates the exact plan-bound confirmation.
The artificial-only sample command is not the scientific launch route.

Use the latest prospective plan and standing full-campaign grant without
another confirmation or arbitrary quota. For a genuinely coordinate-invalidated
model, all-seven model-validation requires explicit cheaper-scope inadequacy,
fresh parent/seed/plan/common-action admission and a distinct qualified derived Q;
it does not require the separate admitted-state refusal of coverage-expansion.
No future measurement, departure-only support, automatic refresh or physical
result is inferred. M3/task3.9, physical validation and safety stay open.
The [first-physical comparison](experiments/0465/first-physical-comparison-preregistration-01/comparison.md) and [independent saved-data review](experiments/0465/first-physical-comparison-independent-review-01/report.md) are retained separately; all actual T2/T3/fuel/cost/error/ratio/acceptance cells remain null.

Remaining execution gates: publication of the coherent checkpoint, actual remote verification, four successful exact-head hosted CI jobs, zero-arc scientific preflight and genuine dedicated-owner admission before a distinct scientific episode.
Post-application checks passed: strict OpenSpec6/6,42 documents/201 local links with zero broken targets, Ruff and Git whitespace checks, all raw0. Actual receipts remain external under `pareto-integration-01/postfull-{strict,links,ruff,diff}-01`.
