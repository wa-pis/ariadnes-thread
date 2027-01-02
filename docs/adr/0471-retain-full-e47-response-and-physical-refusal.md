# 0471 — Retain the full E47 response and physical refusal

Date: 2027-01-02 (Europe/Samara)
Decision status: accepted as a partial-result record; standing campaign continues
Implementation / verification: all-seven response and one T2 completed; finite owner and process cleanup audit passed; genuine original-context cold and independent countersign passed; refusal-bound continuation contract in active external ADR0472 preparation
Scope / milestone: E47.7 / M3 task3.9; unchanged d0004-t0001 and seven controls
Measured revision: `66e605defd8887e36d1c6c7fdfee049734ef621a`; scientific source 184 `a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de`
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [trust handling](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-adapt-e47-trust-handling-from-measured-prediction-quality)
Supersedes / Superseded by: none; extends [ADR0466](0466-retain-pareto-pair-and-select-full-response-validation.md) and [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md); historical evidence and consumed rights remain immutable

## Context and constraints

The admitted ADR0466 plan selected fresh signed responses on all seven controls
at the last accepted Pareto pair. Full09 passed 12,904 portable tests with 53
historical skips and 532 live tests on unchanged source 184. All seven required
jobs in exact-head [CI761](https://github.com/wa-pis/ariadnes-thread/actions/runs/53197126839)
passed. [Hosted admission](experiments/0471/admission/ci761-root-verdict.json)
retains its own exact-head scope. These qualification results retain their own source/test scope; predictive
quality, physical acceptance, closure and separate cold/custody findings remain
distinct.

Keep the original dates, d0004-t0001, 2000/500 kg, engines, forces, kernels,
TudatPy/SPICE and seven controls. Exact numerical gap 1e-7, original full
T2/conditional T3, positive fuel, seam/profile 10 m /1e-4 m/s /1e-6 kg and actual
unreset orbit 1000 m /0.01 m/s gates remain fixed. The standing campaign grant
requires automatic continuation through qualified next work.

## Complete response and its limits

All 28 signed T2 probes in the [retained plan](experiments/0471/plan/refresh-00000000.json)
completed: eligible, mass-pass and artifact-valid,
with no seam closure. Widths were ±0.25 and ±0.125 normalized units on axes 0–6.
They used **74,794 new arcs and 48,378 within-episode reused dependencies**;
no old cache authority transferred. One normalized angular unit is one degree;
one duration unit is ten seconds. The full refresh is now measured.

The committed model is `kind=observed`, `admitted=true`,
`observed_current_response=true`, `validation_required=false`, surrogate rank 6
and condition 332.61178197943036. `physical_rank=null`. Independent arithmetic
reconstructed both signed 6×7 matrices coefficient-for-coefficient as binary64.
The fine/coarse relative spectral spread is 3.083545781565182e-5. These sampled
responses and their empirical resolution floor are not physical error bounds.

Newly measured first-duration/departure-elevation/departure-azimuth position
sensitivities are approximately 4.14e8/2.89e8/2.12e8 m per normalized unit.
Target phase and arrival angles have the largest speed-vector sensitivities.
The complementary controls add measured position influence; finite-width
position–speed tradeoffs remain. Full response admission establishes neither a
physically correct mixed step nor orbit feasibility.

## Affine Pareto anchors — forecasts only

The saved endpoint/regret/polish controls and fine/coarse J projections retain
these fine affine norm forecasts:

| Saved point | Position residual, m | Speed residual, m/s |
| --- | ---: | ---: |
| Endpoint 0 | 8404950585.478157 | 14.747116616212029 |
| Endpoint 1 | 8786957341.953905 | 1.275719e-10 |
| Selected joint point | 8470044068.233631 | 2.171213862105594 |

Saved regret tau is 0.14722966656417466. Screened gain floors are
442123374.16929257 m /14.74712204847496 m/s. The projections use the independently
reconstructed baseline, not a fresh raw-baseline read. They describe the
represented affine problem; only the selected point received the actual T2
reported below. No new optimizer or physical integration was run for this
arithmetic extraction.

[Original extraction01](experiments/0471/compact/all7-affine-pareto-anchor-extraction-01.json)
contains an invalid comparison between SI and gate-normalized saved norms.
[Corrected extraction02](experiments/0471/compact/all7-affine-pareto-anchor-extraction-02.json)
repairs that comparison; other saved stage values are unchanged. Extraction02
reproduces the selected forecast with differences 0 m /7.55e-15 m/s. Preserve
both originals and their stated comparison scope.

## One correction T2 and physical refusal

| SI quantity | Still-accepted T2 baseline | Fine affine prediction | Actual case 28 T2 |
| --- | ---: | ---: | ---: |
| Position residual, m | 8847124243.405794 | 8470044068.233631 | 8553122922.09143 |
| Speed residual, m/s | 14.757633746443615 | 2.1712138621056012 | 15.99655582254505 |
| Cutoff reserve, kg | 159.93371319719733 | — | 155.77731671209085 |

Case 28 completed 4,399 new arcs with zero reuse. It was eligible and mass-pass,
but failed useful progress in speed: position gained about 294001321.314 m while
speed lost 1.238922076101435 m/s. `confirmed=false`,
`refusal=physical-step-not-admitted`, `T3=null`, `next_model=null` and outcome
`directional-validation-required`. No candidate pair or center update was
accepted. Both target blocks and physical validation remain open.

The fine affine signed defect norms are 141444372.86321476 m and
18.108715349245572 m/s. Actual-minus-predicted scalar norm misses are about
83078853.858 m and13.8253419604 m/s; these are distinct from vector defects.
The measured step has normalized infinity norm1.5, six times the coarse and
twelve times the fine axial half-width. Fine/coarse agreement and passed
epsilon-affine Pareto certificates did not predict this larger mixed step's
physical speed progress. The saved empirical screens are explicitly nonrigorous.
Observed-model nonlinearity is a conditional classification: these data do not
identify a unique cause or separate mixed curvature, even curvature and external
numerical error. No local refusal proves global trajectory infeasibility.

## Accepted state and continuation decision

The saved terminal transition recommends radius 0.7250250874058349. The actual
drive/cold path breaks before applying it. **Accepted state retains the prior
T2/T3 pair, its center, the observed admitted all-seven model and radius 1.5.**
The rejected point supplies no learned secant or accepted correction. The
recommendation must not be reported as an already contracted accepted radius.

Retain this measured result. Authorized external ADR0472 code preparation has
started for the missing maintained explicit refusal-bound physical-trial
contract. The external draft is unverified; new actual-source qualification
follows integration. The contract binds a smaller-radius continuation to this
exact physical refusal. The
current preparation helpers are bound to an older parent; that is an identified
implementation gap in active external ADR0472 preparation, not a request for new all-seven permission or
an established permanent scientific blocker. Qualify the actual successor path
and its exact state/refusal binding before dispatch. This record selects no new
optimizer, acceptance criterion or automatic full-stencil repetition.

The genuine [original-context cold receipt](experiments/0471/parent-cold/receipt.json)
passed: SHA256 `2a43bb53ca5644bd56ce898f7fb3530161ab6e27941c510360b9aad760198299`, raw0/exit0, empty stderr and identical
before/after snapshots. Outer host command: 3519.948488916969 s wall /
3047.220449 s CPU, peak RSS 3,313,500,160 B. The inner cold child used
3273.7953003339935 s wall /2934.465266 s CPU; these scopes overlap and are not added.

The independent [counter report](experiments/0471/parent-cold/counter-report.json)
and [countersign](experiments/0471/parent-cold/countersign.json) passed
6,183,535 recorded-byte/state checks with raw0/exit0 and empty stderr.
Countersign SHA256 is `27a5b8404831ce42f1f2698ea86775245ea8bd0dbe5f04700192f228109622bc`. Outer review command:
303.68922341702273 s wall /167.698015 s CPU, peak RSS 6,653,313,024 B;
its inner review interval 296.84230100002605 s overlaps this scope.
Independence denotes recorded-byte/custody/state cross-verification by the same
collaborating team. Numerical/native/policy semantics remain evidenced by the
single genuine maintained cold producer; no project auditor, optimizer or
physical integration was rerun by the counter. Neither proof grants resumption,
physical validation or target closure.

## Resources, evidence and verification

| Scope | Recorded result |
| --- | --- |
| This episode | 79,193 new arcs: 74,794 probes +4,399 correction T2; 48,378 within-episode reused dependencies; zero accepted corrections, one physical T2 rejection, one full refresh |
| Cumulative E47 | 101,199 new arcs including prior22,006; two accepted corrections, one physical T2 rejection, one scoped refresh and one full refresh |
| Scientific run process | returned;11741.821301040996 s elapsed /11377.626992 s CPU; peak RSS 4,127,162,368 B; retained 13,714,013,358 B |
| Separate preclaim scope | 452.26318508398253 s elapsed /403.72043 s CPU |
| Process cleanup audit | raw0, `success=true`, `cleanup_absent=true`; process scope only |

These scopes are not added into a new total. Retained bytes are not peak disk
allocation. Full09, hosted CI, preclaim and cold costs remain separately scoped.
Worker 62033 and owner 61985 are gone. The power incident records a 985 s
MaintenanceSleep despite `caffeinate -i`; the external one-shot
`caffeinate -s -w61985`/`KeepAlive=false` repair auto-exited 0 and bootout returned 0.
This power evidence does not establish scientific correctness; source/HEAD stayed
unchanged.

[Compact refresh](experiments/0471/compact/all7-actual-refresh-extraction-01.json),
[attempt](experiments/0471/compact/all7-actual-attempt-extraction-01.json) and
[T2](experiments/0471/compact/all7-actual-t2-extraction-01.json) extractions pin the
raw source bytes without re-reading or copying large events/native trees.
Independent [signed-response](experiments/0471/reviews/signed-response/note.md)
and [physical-refusal](experiments/0471/reviews/physical-refusal/note.md) analyses
retain their exact arithmetic and limitations. The latter's shorthand about
contraction is clarified by the accepted-state distinction above.
[The compact evidence map](experiments/0471/README.md) records original-byte
sources, hashes and external raw custody. Original absolute descriptors stay
unchanged; compact retention does not replace full raw custody or confer claims.

The finite owner [completion](experiments/0471/owner/completion.json) and
[terminal](experiments/0471/owner/terminal.json) retain natural completion under
[intent](experiments/0471/owner/intent.json)
`a17af2832e5cb6fee4f28ad42780aeac4cbbea8bf8be3cd0b7aad3f37b3c7d21`.
The original process-audit [capture](experiments/0471/owner/process-audit.process.json),
[stdout](experiments/0471/owner/process-audit.stdout) and
[stderr](experiments/0471/owner/process-audit.stderr) retain their separate scope.
Process success, artifact validity, response admission, predictive quality,
physical acceptance and final closure are separate findings. Runtime suites were
not rerun for this evidence/documentation stage. Root checks result links/diff/strict before publication; this record retains the
actual completed cold and counter evidence without rerunning runtime suites.

Continue the autonomous campaign through the qualified refusal-bound successor.
E47.7/f/g/h, actual unreset arrival, physical validation, target closure and
M3/task3.9 remain open. Schedules remain PAUSED; the standing campaign grant
requires no new confirmation and introduces no arbitrary quota.
