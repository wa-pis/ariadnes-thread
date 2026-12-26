# 0456 — Continue the accepted seam with verified surrogate proposals

Date: 2026-12-25
Decision status: superseded (proposal objective only; remaining campaign decisions retained)
Implementation: corrected execution cold-audited; three complete sensitivity probes, zero accepted corrections; proposal-selection revision pending
Scope / milestone: E46 / M3, coherent finite-burn Moon-to-Mars continuation
Base revision: d3a8121fd251e64a0c6e1d02a32bd97b9c57403c (clean published dev)
Related OpenSpec: [active design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes: none; extends the verified construction, never resumes consumed E41/E45
Superseded by: [ADR0457](0457-balance-proposal-blocks-with-strict-physical-gates.md), proposal-objective choice only; all other campaign decisions retained

## Context and constraints

[ADR0455](0455-retain-zero-arc-ignition-refusal.md) publishes the independently
audited fixed-command E45.4 baseline in `d3a8121`: T2 seam
14,393,288,539.23319 m / 978.8658704565202 m/s, T3 seam
14,393,288,536.748672 m / 978.865870006911 m/s, cutoff reserve
189.25153835915376 kg. Zero control corrections were accepted in E45.
Both original native gates and full profile agreement pass. This is a numerical
baseline, not a closed trajectory or physical validation.

The measured two-profile forward collection costs 911.553168458 s inner wall;
outer run/audit cost 1106.09/259.63 s. It contains 8796 arcs and 1,460,088,717
raw bytes. Per-profile timing and SPICE query counts were not measured.
A naive 28-times repetition of the measured two-forward-profile aggregate
would be about 7.09 hours / 40.9 GB before reverse/overheads: a conditional
work estimate, not the cost of a T2-only response stencil or an arc/time ratio.

The previous-center observed Jacobian had rank six / condition 682.18744;
current physical rank is unknown. The archived empirical singular-value floor
1701.314 is in gate-normalized derivative units, not meters or physical noise.
A complete current 29-row response does not exist. Current saved azimuth data
and seven completed probes cannot be presented as one.

User authorizes a coherent implementation, qualification and execution campaign
without arbitrary research time, iteration or resource quotas. Foreground work
continues until actual closure and confirmation or a measured scientific or
representability blocker. Periodic automation remains paused.

## Options considered

- Start with a complete full-model central response: directly observed local
  sensitivity, but repeats expensive work before testing the already available
  predictor. Retain as an event-driven refresh, not the default first action.
- Reuse the E41 affine solver and saved-data good Broyden predictor, verifying
  each correction with the full model: selected as the smallest useful path.
- Add variational propagation or a new optimizer: potentially efficient, but
  their TNW, mass, duration, phase and checkpoint derivatives are unqualified;
  defer until measured evidence justifies this cost.

## Decision and rationale

### Fixed mission and measured acceptance

Keep candidate `d0004-t0001`, 2000/500 kg vehicle, forces, kernels, target orbit,
mission start/day/final epochs, two finite TNW burns, profile words and guards.
Retain seven existing control variables: departure azimuth/elevation/duration,
arrival azimuth/elevation/duration and target anomaly. Durations move the actual
burn boundaries within fixed mission dates. No vehicle or mission change.

Reuse E41 `solve`, optimizer-free `audit_prediction`, `step_result` and
`update_radius`. Every open residual block must close or improve strictly by
more than five times observed noise and achieve at least 25% of its positive
forecast. A closed block cannot reopen. Require eligibility, positive reserve,
mass and exact represented domain before accepting anything. Initial trust
radius is the authenticated accepted radius two, not a newly invented bound.
Seam and profile gates stay 10 m / 1e-4 m/s / 1e-6 kg; final unreset orbit
confirmation stays 1000 m / 0.01 m/s. These are not probability claims.

### Approximate proposals, exact observations

Use control scales D=(1 degree,1 degree,10 s,1 degree,1 degree,10 s,1 degree)
in stored radian/second words. Normalize signed Cartesian residuals by
10 m / 1e-4 m/s. Initialize coarse and fine saved matrices independently:

    s = (u_accepted - u_previous) / D
    y = scaled(F_L(u_accepted)) - scaled(F_L(u_previous))
    B = B0 + (y - B0*s) * transpose(s) / dot(s,s)

Use actual continuous-chart node centers for s. The first secant is L-to-L,
never a mixed H-to-L derivative. Re-anchor the affine intercept at the newly
confirmed H baseline. Later updates use only accepted H-to-H secants.
The current saved azimuth column and held-out rows diagnose prediction error;
do not overwrite a column and then falsely claim exact Broyden secant identity.

Independently replay finiteness, dimensions, update denominator/amplification,
model singular values/rank/condition, uncertainty and provenance. Preserve
observed profile/replay/ULP noise and historical defects separately; forced
fine/coarse agreement along a secant is not evidence of physical resolution.
A surrogate rank is labeled surrogate; current physical rank remains unknown.
This explicitly revises proposal-response construction, not physical gates.

The first prediction uses zero native samples. Freeze/hash each proposed trial
and its dynamic checkpoint plan, then start full T2 at the original mission
initial state. Only a passing actual T2 correction earns full T3. Freeze actual
T2 coupled target cutoff7 into T3, compare every common forward checkpoint and
both ignition sides. Only a passing full pair updates the accepted center.
No observed checkpoint becomes a replacement mission initial state.

### Refresh and stop events

After accepted progress, update Broyden from the actual H-to-H secant and use
existing trust-radius rules. A fully closed actual pair proceeds directly to
unreset arrival confirmation without requiring an unused response update. A
finite H displacement unresolved at the existing represented secant threshold
retains that reason and the accepted physical anchor, then requires a current-H
refresh before another proposal; the old predictor is not relabeled as current.
Malformed/source/SVD errors remain hard refusals. Completed poor prediction contracts the radius
and triggers current-response refresh before another expensive proposal.
Unresolved surrogate conditioning, absence of robust two-block prediction, or
unresolved closure-scale changes also trigger refresh. Use the existing actual
coarse/fine stencil, reuse the exact accepted center and only identical physical
dependencies, and label an observed model only after all real rows exist.
Do not learn from rejected candidates in this method.
A completed current refresh still unresolved is a measured response stall;
never repeat it unchanged. With a resolved response, continue existing radius
contractions until progress or a represented-domain/solver stall. First native,
guard, TNW, profile, source or custody refusal stops and retains partial evidence.
There is no automatic short-path fallback, failed-point retry or arbitrary quota.
Local failure does not prove global infeasibility.

### Reuse the maintained physical implementation

Extract a shared plan-driven loop behind the unchanged frozen E45 wrapper;
retain one native engine and independent audit. Add a pure trial-plan builder
with absolute native hour checkpoints, dynamic day transition and no zero-length
partials. Check exact constructor range/floor/remainder, ordering and even
normalized partial targets statically for authentic inputs and artificial
corners before SPICE; keep the actual predecessor-domain check at runtime.
Install immutable origins at logical slot transitions, not fixed indices1/25.
Use existing plan-prefix accounting without widening legacy/E45 policies.

Use existing E41 right-plan/E38 reverse machinery. Changed candidates normally
need a fresh same-profile right. Reuse requires exact command, phase, epoch,
profile, target7 including actual mass, context/source and ephemeris lineage;
tolerance agreement is insufficient. Forward reuse separately binds exact departure
chart words, arrival duration, all epochs/segments, profile, immutable context/source
and authority. Its pointer retains original raw trial/plan receipts and hashes;
the independent audit reads them under their original identity. Changed arrival
direction or anomaly still gets a fresh reverse. Every reused T3 checkpoint must
agree with that trial's actual T2. Mutation of context, authority, original command
or raw bytes refuses before another physical dispatch. New H and old L observations have distinct
cache identities. Never rewrite another trial's metadata to make it reusable.
When both seams close, adapt the existing forward-arrival confirmation to the
actual authenticated full-ladder prefix; continue its actual ignition state and
mass, not a reverse state or target reset. Audit actual terminal orbit/profile
closure independently before claiming a complete example.

### Qualification and retention

A new source inventory requires fresh qualification and a new receipt. Do not
widen the frozen E45 historical compatibility whitelist. Separate controlled
fixture current-source inventory from historical mission admission and supply
current pins to the existing manufactured collector/auditor. Reuse its one full
live-suite package instead of collecting an identical package again.
Test the actual cold entry, artificial nonlinear rejection/refresh/progress,
independent decision replay, signed/typed/one-ULP tampering, clock/origin/mass
lineage, first refusal and arrival-reset counterexamples. Freeze all checkout
bytes/index/status/HEAD through full portable/live qualification. Preserve all
failed attempts and measured resources. Publish each coherent verified stage.
Record proposal/actual residuals, accepted corrections, fuel, timing/RSS/bytes,
conditioning, forecast ratios and stop reason. Scientific accuracy and M3/task
3.9 remain separate from process success and numerical closure.

## Consequences and revisit conditions

This spends full propagation on an independently reviewed candidate before
buying a complete response. A surrogate can fail; strict actual checks prevent
that from becoming an accepted correction. Refresh may still be expensive.
Actual accepted progress and error resolution determine the next action.
For a complete seven-axis coarse/fine refresh, the dependency topology permits
16 distinct new forward ladders when a fresh accepted-center left already exists,
or 17 when only the historical H certificate exists (the first arrival-only probe
must establish its original prefix), rather than 28. This is a dependency count,
not a measured runtime forecast. Every reverse still needs exact coupled mass.

A measured unresolved response, depleted admissible control/fuel direction,
repeated represented-domain failure or unclosed unreset arrival is reported
with evidence. Changing mission or vehicle requires a user decision; no such
change is assumed. Additional authority layers, infrastructure, UI and later
milestones do not advance this goal and remain outside this campaign.

## Evidence and verification

- [Published baseline and raw evidence](experiments/0455-recovery-result/result.json).
- [Saved-model/cost review](experiments/0455-recovery-result/reviews/m3-multifidelity-strategy-review-01.md).
- [Measured-cost supplement](experiments/0455-recovery-result/reviews/m3-measured-baseline-supplement-01.md).
- Prospective independent design review retained alongside this ADR.
- Design checks: current actual remote/clean checkout/no active calculations,
  source-contract review, links/diff and strict OpenSpec. No new optimizer,
  native, SPICE or integration calls during design. At design time implementation and qualification were pending; the later
  verified implementation is recorded below. Campaign and physical validation remain open.
- Integrated artificial checks include every long-ladder checkpoint, conditional
  T3 forward/arrival refusal and cold replay, exact forward dependency reuse,
  pre-dispatch source/context mutation refusal, actual cold-process entry and
  exact observation/dispatch consumption. These are implementation checks, not
  evidence of improved mission residuals. Complete fresh qualification is retained below.

The first frozen complete Make at `b43328a` (prospective implementation tree)
passed 12,279 portable tests / 53 historical skips, then 531 live tests passed
and one historical test assertion failed. Its independently authenticated source
delta and original admission both reported the earlier `unrelated new source`
refusal, while a redundant literal still expected the later
`unrelated physical/source modification` refusal. The old source whitelist and
actual refusal remain unchanged; repair only the assertion and challenge both
first-refusal branches with artificial source trees. Both native packages passed
(8,796 fixed controller arcs / 17,590 primitives and 50 changed-plan prefix arcs /
4 primitives / 2 zero-ODE calls), but this failed Make is not qualification.
All 4,460 files, index, status and HEAD stayed frozen; aggregate elapsed/CPU
9,064.378809375 / 8,977.393109 s, RSS 2,114,846,720 bytes. Preserve the completed
failed logs/snapshots and resources in the qualification evidence; require a new
complete successful Make after the test repair. No E46 mission was dispatched.

The narrow test repair passes 15 targeted portable checks / 4 explicit historical
skips (2 live deselected), and the originally failing live node passes separately.
Four artificial source-tree cases independently exercise unchanged production
admission, first-refusal precedence and wrong-reason rejection. All 170 reviewed
production pins and both native collector inventories remain unchanged. Whole
Ruff, diff and strict OpenSpec pass; complete successful Make was still required at that point.

### Qualified implementation — 2026-12-26

[Fresh Q](experiments/0456-qualification.json), SHA256
`6cf7a1795b76b14a8584445d75231b8fc0703817bb36e8e9b4b8763b80c6fd59`,
binds the exact 170 production sources, two original collectors, dynamic
collector, runtime/installed inputs, reviewed compatibility and both native
packages. [Suite evidence](experiments/0456-qualification/suite-summary.json)
records 12,283 portable passes / 53 explicit historical skips and 532 live
passes / no live skips. The complementary exclusions are 532 and 12,336;
they are test partitions, not skipped live checks. All 4,460 files, Git status,
raw/semantic index and HEAD remained frozen. Full Make wall/CPU were
9,134.873737875 / 9,059.368402 s, RSS 1,960,493,056 bytes.

The complete fixed native package contains 8,796 controller arcs / 17,590
primitives / nine origin controls; its lossless 886,483,612-byte archive has
14 parts. The separate changed-plan package contains 50 prefix arcs / four
final primitives / two zero-ODE calls, 4,566,162 bytes in one part; its declared
partial scope does not claim complete changed-mission propagation. Both
packages are from the same new live pytest generation; none was recollected
during retention. Every part is at most 64 MiB. The initial failed Make remains
[separate](experiments/0456-qualification/failed-full/000-ariadna-e46-full-20261225/result.json),
including its raw failure, snapshots and resources; no failed pass is promoted.
Only the legacy test and two current documents changed between full snapshots.

The actual maintained receipt was independently replayed once under an isolated
scientific import guard. Both raw audits qualify; scientific imports are zero
and all 1,423 claims are unchanged. Own wall/CPU/RSS are 187.302210 s /
184.534824 s / 1,174,028,288 bytes. Its outer timing wrapper returned1 because
its clockrate query was denied after the Python result was published; preserve
that [separate scope](experiments/0456-qualification/replay/resource-wrapper.json)
without inventing a separately measured child exit or repeating the replay.
[Independent metadata review](experiments/0456-qualification/reviews/metadata-review.md)
passes with no blocking findings. [Verification index](experiments/0456-qualification/verification-index.json)
retains focused/static/source/replay evidence and this resource caveat.

These are implementation and qualification results, not accepted corrections,
mission closure or physical validation. Publish and verify the actual remote,
then execute the already authorized E46 recipe with fresh preflight/output/claims.
No physical model, tolerances, command baseline, mission or vehicle changed.

The retained initial pytest failure has three original trailing-padding lines.
Its exact-file Git whitespace attribute follows the existing raw-log policy;
the log bytes and original digest are preserved rather than normalized. Source
and documentation formatting checks remain active.


### Original E46.3 — preserve hot-context refusal, 2026-12-26

The qualified stage was published and actual `origin/dev` verified at
`33ad44afcfd8c377d725c9dcc8a4fb8aaef71221`. Fresh preflight returned 0
in 187.78 s with zero propagations. The [original run and refused audit](experiments/0456-refused-run/result.json)
are consumed and remain immutable; this is a technical failure, not a local
physical infeasibility result. Periodic automation remains paused.

The initial saved surrogate had rank 6 / condition 737.00885, not an observed
current physical rank. Its first scalar least-squares forecast improved position
17.6646% but worsened velocity 24.4362%, so the unchanged two-block prediction
gate correctly prevented any candidate dispatch and requested a current response.
All seven offsets reached their trust-box faces; analytic fuel/domain constraints
were feasible. No physical correction was accepted.

The first response probe completed 4,398 forward arcs and one reverse. Original
forward collection reports all 4,398 endpoints accepted and no first error.
Before observation publication, the in-process strict shared audit raised
`E37: E45 profile context differs`. Both saved context files are byte-identical;
all 13 capture identity fields and the expected profile agree ([prose count correction](experiments/0456-refused-run/result-correction.json); original report preserved). Native
`dataclasses.asdict` preserves 18 tuple containers in the resource manifest
(SRP occulting bodies, collision surfaces, and actual/expected radius vectors
for each of eight bodies), whereas JSON arrays load as lists. Literal hot-base
equality fails although canonical JSON bytes/context hash are identical.
The original cold process audit correctly refuses `process-error` before
reading physical evidence; it loaded no scientific modules. Do not describe
that refused audit as a verified trajectory or complete campaign artifact.

[Independent saved-context diagnosis](experiments/0456-refused-run/reviews/e46-context-representation-diagnosis-01.md) records all 13 matching fields, exact tuple paths and source pins. Original GitHub push-log padding is preserved under the existing exact-path whitespace policy; no raw bytes were normalized.

The qualification gap is specific: fixed native controls collect then cold-audit
a JSON-loaded context; the artificial E46 store replaced the shared auditor and
did not exercise its hot-base equality guard. The minimal correction is to
pass the canonical JSON representation of the expected live base only to that
strict audit. Preserve the live base for unchanged native setup comparisons;
normalizing it globally would instead move the failure into `require_setup`.
Do not change the old auditor, force resources, floats, identity or any numerical
gate. Add native-shaped tuple hot/cold and tamper regressions including the real
shared context gate, then freshly qualify the corrected executable tree. This
is an ordinary representation fix within this campaign, not a new scientific
model or architecture decision. Any corrected execution needs fresh authority
and distinct output/claims; it must not resume or relabel the consumed process.

Original run outer wall/user/system are 659.27/610.21/43.85 s; internal
collection wall/CPU 476.315356250/472.989918 s, maximum RSS 1,185,480,704 bytes.
Preserve 26,404 exact raw files / 729,463,676 bytes, compressed 109,849,587 bytes
in two 64 MiB-or-smaller parts, joined SHA256
`fa1fd1de2c515b75f77ffd710f6abd907436edd15b3d4c3924edacb9236fdb30`.
The separate cold refusal cost 0.77 s. SPICE query count remains unavailable.
No campaign result or completed observation was published; seam/target closure,
physical validation and task 3.9 remain open. No unchanged full suite was rerun
for this evidence-only stage.


### Narrow repair and saved-component preparation

Production repair is a stdlib `json` import and one
`json.loads(encode(self.base))` expected-base argument in `FullObservations._audit_fresh`.
The live base, original native preparation equality, shared auditor and every
physical helper remain unchanged. Independent source/API review verifies all 169
other production pins and all fixed/dynamic collector pins; no helper/gate or
old source whitelist is widened. The corrected source still requires fresh
complete qualification before any new native campaign.

Focused offline store tests pass 38/38; related artificial ignition checks
pass 51/51 (two full-volume fixtures deferred to complete Make), Ruff and diff
checks pass. Retain the first 34-pass/4-test-setup-failure logs: deliberate fixture
corruption originally used the append-only publication helper, so the tamper
setup failed before reaching its assertion; use direct temporary-file byte
corruption instead. Six new cases cover 18 native-style tuple containers, hot
preparation, exact persisted-context comparison, cold no-dispatch replay, scalar/
type tampering and the genuine unchanged shared auditor on artificial arcs.

Before expensive qualification, one [separate component review](experiments/0456-refused-run/reviews/e46-completed-probe-cold-review-01.json)
replays the already completed raw first probe with the original JSON-loaded base
and identity through unchanged shared forward/reverse checks. It verifies
4,398 forward arcs / 13,194 original epoch witnesses / 4,398 terminal capsules and
one reverse, with zero scientific imports/native calls. The saved probe is
eligible and has seam 14,498,634,466.290937 m / 988.0574055726411 m/s /
1.6484591469634324e-10 kg; reserve 189.25153835914966 kg. This is the +0.25 degree
departure-azimuth response sample, not a proposed/accepted correction. Component
verification does not change the original `process-error`, failed cold campaign
audit or absent observation/campaign result. The original process/claims and all
raw files remain untouched. Review wall/CPU 34.448319625/34.433576 s, RSS 791,937,024
bytes (outer 35.15 s). It uses the original source identity, explicitly documents
the current narrow store change, and does not qualify retained execution.


### Corrected executable qualification — 2026-12-26

The expected-context serialization repair is freshly qualified by
[new Q](experiments/0456-recovery-qualification.json), SHA256
`4b22f2858f25d5efdcd1bf4c4f630eef1b17df38b0f969721bac8c32c533a43d`.
[Complete Make evidence](experiments/0456-recovery-qualification/suite-summary.json)
records 12,289 portable passes / 53 explicit historical skips / 532 live-deselected;
532 live passes / 12,342 portable-deselected / no live skips. All 4,579 entries,
raw/semantic index, status and HEAD stayed frozen through both suites. Wall/CPU
were 9,115.030488916 / 9,040.534297 s, RSS 1,771,257,856 bytes. This qualifies the
prospective corrected tree measured from published `231fece`; uncommitted source
bytes are explicitly bound by the snapshot rather than attributed to that base.

Reuse both packages from this single new live pytest generation. Fixed controls
cover 8,796 controller arcs / 17,590 primitives / nine origin controls; exact raw
index 211,107 files / 4,020,014,805 bytes, compressed 887,306,493 bytes in 14 parts.
Changed-plan controls cover 50 prefix arcs / four primitives / two zero-ODE calls,
491 raw indexed files / 27,273,611 bytes, compressed 4,567,315 bytes in one part.
Its explicit known partial stop does not claim complete changed-mission
propagation. No package was recollected during retention; original evidence and
old Q remain unchanged. Every part is at most 64 MiB. Production settings,
runtime and all 169 other production pins and all collector pins are unchanged,
as the independent [source review](experiments/0456-recovery-qualification/source-api-review.md)
records. Its pre-full chronology is preserved rather than rewritten.

One [guarded actual receipt replay](experiments/0456-recovery-qualification/replay/receipt-replay.json)
passes both unchanged raw audits with zero scientific imports and all 1,522 claims
unchanged; its outer time command returns 0. Own elapsed/CPU are 201.407145584 /
196.705589 s, RSS 1,187,905,536 bytes; these scopes differ from full-Make wait4
resources. Independent [metadata review](experiments/0456-recovery-qualification/reviews/metadata-review.md)
passes with no findings, including the underlying inventory versus entry-added
field scopes. [Verification index](experiments/0456-recovery-qualification/verification-index.json)
retains focused failures/passes and exact full/source/review/replay evidence.
The successful full suites are not repeated for later documentation edits.

Publish and verify actual origin/dev, then run fresh preflight and one distinct
corrected E46 campaign with this new authority/output/claims. Do not resume or
relabel original E46.3, repeat consumed E41/E45, or treat qualification/component
checks as accepted corrections, target closure or physical validation. All
scientific gates and open M3/task 3.9 remain unchanged; automation stays paused.


### Corrected execution: audited partial result and selection mismatch

The corrected authority was published and actual `origin/dev` verified at
`a0fdafafd30aa62616aef293af5e701eeb69e550`. Fresh preflight passed. One
corrected execution returned cleanly after a deliberate scientific redirect;
its separate cold audit passed with zero scientific imports. The
[result and lossless raw evidence](experiments/0456-cancelled-run/result.json)
retain all three complete T2 sensitivity observations, both event records,
original optimizer returns, cancellation request and original claims.
Outcome is `cancelled`, accepted corrections zero; do not resume this consumed
output, promote a probe, or infer a completed current response/rank.

| Observation | Position mismatch (m) | Speed mismatch (m/s) | Classification |
| --- | ---: | ---: | --- |
| Confirmed baseline | 14,393,288,539.23319 | 978.8658704565202 | unchanged accepted center |
| Departure azimuth +0.25 degree | 14,498,634,466.290937 | 988.0574055726411 | sensitivity only |
| Departure azimuth -0.25 degree | 14,292,924,155.21802 | 970.2973544975766 | sensitivity only |
| Departure azimuth +0.125 degree | 14,445,335,718.111172 | 983.3828559507418 | sensitivity only |

The negative probe improves position by 100,364,384.015172 m and speed by
8.568515958943 m/s. Initial fine prediction already forecast joint reductions
120,321,567.499974 m / 11.060893801660 m/s, passing both original robust
prediction predicates; actual reductions are 83.413461% / 77.466759% of those
forecasts. This is measured T2 response, not an accepted correction: no formal
proposal/T3 pair exists for that probe. Accepted commands and fuel remain
unchanged; its reserve is 189.25153835911397 kg.

The returned scalar SLSQP proposal instead forecast position improvement
2,542,514,109.3714976 m but speed worsening 239.19713482811434 m/s and was
correctly rejected. Initial position/speed norms have ratio 147.040457 in gate
units; squaring makes the objective strongly position-dominated. A good joint
direction therefore existed in the original predictor. This measured selection
mismatch warrants revising proposal selection before purchasing more full
response rows. A fresh Jacobian could still help: remaining refresh work is
not proven useless, and stale-predictor error is a separate issue.

A proposed 24-component nonworsening box is rejected by a saved-data
counterexample: the useful negative direction violates six component bounds,
even though both block norms improve. Evaluate the smallest existing-SLSQP
block-aware adaptation prospectively; no physical model, domain or acceptance
gate is changed by this result. The earlier saved notes predate the final cold
audit and keep that chronology; the independent final metadata review now
confirms the completed observations and clean partial outcome.

Actual work comprises 13,194 forward arcs plus three reverse arcs, 39,582
original native epoch checks and 13,194 terminal capsules. Controller inner
wall/CPU are 1677.377313 / 1668.578256 s; outer run wall/user/system are
1855.67 / 1753.22 / 91.02 s, peak RSS 1,331,658,752 bytes. Separate cold audit
wall/user/system are 323.83 / 273.50 / 39.84 s, RSS 1,199,161,344 bytes. The
run-audit JSON copies controller timing; it is not a cold-audit timer. Preflight
wall 2163.72 s versus user+system 174.90 s has an unmeasured gap; do not infer
native cost or an identified host cause from it. SPICE query count is unknown.

The archive preserves 79,201 raw files / 2,202,574,427 bytes including the
process seal, compressed to 333,440,179 bytes in five lossless parts, joined
SHA256 `dc24c8682fba22a706677b3401b9102ac3f5df309e0975afe6af15790954293c`.
Every split-archive member and all original process digests were verified.
An independent static comparison confirms all 4,398 first-probe scientific
endpoint objects equal the original completed-but-refused probe; metadata file
bytes differ and whole-byte identity is not claimed. No full test suite was
repeated for this evidence-only stage. All original failures stay immutable;
strict closure, physical validation and task 3.9 remain open. Automation paused.
