# 0461 — Retain the first independently confirmed E47 correction

Date: 2026-12-30 (Europe/Samara)
Decision status: accepted as a retained partial experimental result
Implementation: first experiment and genuine old-generation cold checkpoint complete; continuous successor implementation/qualification ongoing
Scope / milestone: E47 / M3 task3.9, fixed seven-control Moon-to-Mars transfer
Measured revision: `a2a52af1c1c937c28312ec55d1be302c961b2bcc`, published and actually remote-verified before execution
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Related decision: [ADR0460](0460-constrain-closure-aware-trajectory-corrections.md); supersedes no historical evidence or execution authority

## Context and constraints

The first discriminating E47 experiment used the authenticated E46 case6/7
center, full measured response and frozen radius1.5 proposal. Its exact181
source generation and immutable [qualification](experiments/0460-qualification.json)
were published before actual [native preflight](experiments/0461-first-correction/publication-and-preflight/native-preflight.json).
The user's [full-campaign grant](experiments/0460/authorization-update/user-request.txt)
authorizes continued development, qualification and physics without another
approval prompt. This first-pair checkpoint does not terminate that campaign.

Keep d0004-t0001, seven controls, fixed mission dates, 2000/500 kg,
engines/forces/kernels, TudatPy/SPICE and independent full T2/T3. Seam/profile
gates remain10 m /1e-4 m/s /1e-6 kg, positive fuel and final actual unreset
orbit1000 m /.01 m/s. No original E46 episode was resumed or claim removed.

## Options considered

- Accept the independently confirmed useful correction while retaining its
  model failure: selected; physical progress and forecast quality are separate.
- Treat acceptance as model validation or mission closure: rejected; the
  measured forecast defect is substantial and both seam blocks remain open.
- Dispatch the saved28-observation refresh immediately: deferred pending a
  cheaper physically supported scope. The all-seven unresolved flag follows
  one mixed secant; it is not seven separately measured defective columns.

## Decision and measured result

Retain the complete successful first experiment, its rejected model update,
original source/Q, failures, actual owner records and genuine cold verification.
The [result record](experiments/0461-first-correction/result.json), SHA256
`90affbf91928856221d851a00ec866ee571d17bc71af034d8adccc3f633f921f`,
distinguishes controller acceptance from closure, rank and physical validation.

| Observation or forecast | Position residual, m | Speed residual, m/s |
| --- | ---: | ---: |
| Authenticated E46 T2 | 8,918,743,382.35913 | 47.483507719436666 |
| Authenticated E46 T3 | 8,918,743,383.945583 | 47.483507431943956 |
| E47 fine affine forecast | 8,772,032,366.491621 | 1.8922955165956483 |
| Actual E47 T2 | 8,847,136,868.446993 | 15.090393837281411 |
| Independent actual E47 T3 | 8,847,136,870.337421 | 15.090394134719013 |

The T2 scalar improvements are71,606,513.91213799 m and32.393113882155255
m/s. Both pass the unchanged quarter-of-positive-forecast AND strict five-noise
progress rules. The controller's scaled arithmetic gives a position improvement
differing by1.43e-6 m through rounding. Actual/positive-fine-forecast gain
fractions are0.4880786455517572 and0.7105122306911742. The
[committed acceptance event](experiments/0461-first-correction/selected-native/events/event-00000000.json)
records a passing independent profile pair, one accepted correction and zero
rejections. Integrated reserve is159.93371319719733 kg in each observation;
mass residuals are1.6507328837178648e-10 and1.766693458193913e-10 kg.

Trust classification is `measured-useful-progress`: radius1.5 is unchanged.
No rejected-T2 contraction branch executed. The accepted-center surrogate is
unadmitted, requires validation and leaves all seven columns unresolved for
`cumulative-column-drift` and `endpoint-secant-outside-measured-envelope`.
Its saved full-stencil plan requests widths0.25/0.125 and has automatic
dispatch disabled. Current physical rank remains unknown.

The [saved T2 comparison](experiments/0461-first-correction/diagnostics/first-actual-t2-comparison-01/comparison.json)
measures signed vector forecast errors of130,122,629.12646256 m and
16.937457634505503 m/s. These differ from errors between residual norms,
75,104,501.95537329 m and13.19809832068576 m/s. Its first failed arithmetic
assertion and corrected exact recipe are retained; no physics was repeated.
The [endpoint decomposition](experiments/0461-first-correction/diagnostics/first-t2-endpoint-defect-01/diagnostic.json)
places approximately130.125 million m /17.7204 m/s on the forward endpoint,
versus5.337 km /.8142 m/s on the reverse endpoint. Forward support is
controls0/1/2/5, including arrival duration. One combined direction identifies
neither individual faulty columns nor a unique curvature mechanism.

## Custody, process outcome and resources

Exactly8,798 new controller/native arcs executed:4,398 forward and one reverse
per independent observation, with zero native reuse. The native process
returned successfully. The separate observer retained actual raw wait status0
and returncode0. Known worker/observer PIDs16546/16544 are absent; actual
`launchctl print` returns113 because the one-shot job is absent, not an
invented last-exit record. The PID-bound temporary idle-sleep helper also
finished and was removed. Exact [supervisor exit](experiments/0461-first-correction/supervisor/observer-exit.json),
[absence check](experiments/0461-first-correction/exit-verification-01/result.json)
and [sleep cleanup](experiments/0461-first-correction/sleep-inhibitor-01/finished/result.json)
remain retained. Authoritative ownership was outside the application coalition;
this successful episode did not test a real application quit.

| Measured scope | Wall seconds | CPU seconds | Maximum RSS bytes |
| --- | ---: | ---: | ---: |
| Actual T2 observation | 462.80088416699436 | 460.29066099999994 | 1,779,417,088 |
| Actual T3 observation | 692.4814105839978 | 688.171708 | 1,792,950,272 |
| Native process accounting | 1287.3845614999955 | 1271.8298140000002 | 1,792,950,272 |
| Full worker, spawn to observer exit | 1474.597352 | 1456.066244 | 1,792,950,272 |
| Genuine old cold-check child | 953.6332193329945 | 928.679489 | not separately measured |
| Independent saved review | 7.400412791997951 | 7.393262 | 397,672,448 |

Observation RSS values are process-lifetime high-water marks, not isolated
observation peaks. Full-worker CPU includes1363.563173 user and92.503071
system seconds; native process accounting has a narrower scope. Ephemeris
query counts are unavailable. The native seal accounts1,491,148,187 retained
bytes before its own seal, with52,803 digest members.

The [genuine parent-check receipt](experiments/0461-first-correction/parent-check-01/receipt.json),
SHA256 `69adec6852817d1a5c7d309b79527bb859959b9bc9517dac579d19bbaa26883c`,
comes from actual original181-source `native_entry.main(check)` and prefix
audit in the same cold process, before canonical source replacement. Original
canonical source/HEAD/Q, all raw files and three permanent claims remained
unchanged. Nonclaiming prefix `complete:false` /`resume_authorized:false`
describe that audit contract, not failure of the completed first experiment.
The [independent countersign](experiments/0461-first-correction/parent-check-independent-review-01/countersign.json),
SHA256 `9bfadd2496e892b010d3e578d1018c2194e0a6099bb793a967b1c17c85c5ae8c`,
checks genuine execution, raw pair/control/cutoff/profile identity, source and
native custody. Reviewer overlap with earlier seed implementation is disclosed;
it is not an unaffiliated audit of the entire implementation. The original
cold driver blocked TudatPy/SpiceyPy; it did not measure absence of NumPy/SciPy.
The independent saved reviewer blocked all four.

The verified [lossless archive](experiments/0461-first-correction/archive-01/custody.json)
contains52,804 files /16 directories /1,498,760,096 bytes in four parts totaling
240,807,960 bytes, joined SHA256
`16ff55ad4793380c33775931b38e246ab59d8fd4299ddd50ad95814640cef6e7`.
Archive creation and full verification took36.37598450000223 s. A separate
[direct child verification](experiments/0461-first-correction/archive-independent-review-02/process.json)
returned0. An earlier `/usr/bin/time -l` instrumentation wrapper returned1
after its audit passed because sandbox sysctl access failed; both raw outcomes
are retained. The [publication member manifest](experiments/0461-first-correction/members.json)
pins357 members plus itself, preserving original absolute evidence identities.
Original external trees and the complete old181 data snapshot remain retained.

## Consequences and revisit conditions

Continue from this accepted pair under a fresh source generation and Q.
The prospective external183-source implementation measures only arrival
axes3/4/6, fixes all complementary offsets exactly to zero, retains nonzero
arrival position derivatives and caps local action by the measured fine width
without changing the accepted state's global radius1.5. Undefined complementary
columns are not observed zero columns. Constant forward-endpoint shifts must
be screened against the authenticated baseline, not hidden by central
differences. This empirical local restriction is not a curvature bound.

A new-store arrival-only stencil costs `F+12` arcs if its exact forward cache
is reusable after the first probe, approximately4,410 when `F=4,398`. A full
seven-control two-width stencil costs `17F+28`, approximately74,794 if all
forward counts equal4,398; duration probes can change that count. Extra scoped
contract code therefore buys a measurable conditional reduction in physical
cost. Useful joint progress remains unproven until measurement, certified
solve and independent physical gates pass. Broader coverage requires an
explicit justified, qualified action; restricted-scope refusal cannot establish
infeasibility of all seven controls. Do not repeat the consumed first candidate,
reuse an old claim or import an old native cache across contexts.

Both seam blocks remain open, the historical8.262-billion-m position mark has
not been passed, and no actual unreset arrival was performed. There is no
mission feasibility, closure, physical accuracy, flight readiness or safety
claim. Implementation gaps in the successor are work to complete within the
standing grant, not a demonstrated scientific blocker. Before further physics,
complete focused/review/static checks, full frozen portable/live and actual
cold-entry qualification, new source/Q publication, real remote verification
and native preflight. The first181 Q cannot qualify changed executable bytes.

## Evidence and verification

The first181 full qualification remains12,606 portable passes /53 historical
skips and532 live passes /no skips, with Ruff, strict OpenSpec, actual native
packages, cold-entry and lifecycle evidence in [ADR0460](0460-constrain-closure-aware-trajectory-corrections.md).
Runtime suites are not repeated for this result-only documentation stage;
source181 and Q remain unchanged. [Stage verification](experiments/0461-verification/attempt-02/result.json)
checks prose links, manifest/original bytes, exact181 sources/Q and strict
OpenSpec. Its first failed verifier attempt handled a generated member's null
original path incorrectly; both scripts and raw failures are retained, with no
scientific retry. Campaign and M3/task3.9 remain
open; the next scientific episode requires its own correctly qualified source.
The complete staged whitespace check preserves warnings in four exact raw
publication/OS-output members. Their bytes are immutable evidence; the
remaining staged files pass. The scoped exception and compressed raw diagnostic
are retained in [staged verification](experiments/0461-verification/staged-diff-check.json).
