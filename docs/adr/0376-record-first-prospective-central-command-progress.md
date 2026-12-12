# 0376 — Record the first prospective central-command progress

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted evidence; retain the promising research point
Implementation: one bounded E25 episode complete; no runtime change in this record
Verification: four cold phases and independent saved Decimal90 review PASS; closure FAIL
Scope / milestone: M3; one prospective command pair in the unchanged nominal model
Base revision: `c74a85d691178b989f50daaa1b05fb15c8830724`, qualified and pushed before execution
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e25-interior-generation-policy), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-generate-a-command-with-fixed-interior-block-reserves), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and failed attempts remain immutable

## Context and constraints

[ADR0375](0375-generate-commands-with-two-interior-reserves.md) fixes the single
`central-slsqp-interior-two-block-v1` generation policy after the consumed E24
refusal in [ADR0374](0374-record-strict-velocity-boundary-refusal.md). Position and
velocity solver targets are 2e-8 and 2e-5; exact delivered floors are 1e-8 and
1e-5. The full nominal central matrix, original center, h/4 box, command mapping,
initial and target states, spacecraft, kernels, numerical profile and final
scientific thresholds remain fixed.

Fresh admission checks all 159 observed controls, the original 44 physical source
files, 15 resources and four Conda records. The request, source inventory, method
identity and exclusive output identify one new episode within the existing
six-hour grant. The baseline command is a declared replay; the candidate command
is distinct from every retained observation. Automation remains PAUSED.

## Options considered

- Retain the checked command pair and end the bounded episode: select; this
  preserves useful prospective evidence under the declared local gates.
- Continue automatic small steps or restart the earlier solver: reject; closure
  and reachability need a separately justified question addressing ADR0307.
- Adopt the point as a production trajectory: reject; the closure, accuracy and
  safety requirements remain open.

## Observed result

The single SLSQP call succeeds after 25 iterations. Its rounded delivered command
passes the qualified independent proposal audit before any native evaluation.
The nominal trial then completes baseline first, candidate, baseline last:
three objectives and nine attempted and completed arcs. The first baseline state,
SI residual and scaled residual words exactly match the saved baseline before
candidate dispatch. Both baseline replays have zero position, velocity and mass
difference. Numerical settings, mass ledgers, source and resource checks pass,
including explicit final resource verification.

| Observation | Position miss (m) | Velocity miss (m/s) | Final mass (kg) |
| --- | ---: | ---: | ---: |
| E25 baseline first and last | 115634569.63873115 | 5013.442148329756 | 600.5947859206228 |
| E25 new command pair | 115000040.25452517 | 5013.402742046909 | 600.5598007845747 |
| Earlier retained E21 point | 115633979.7278275 | 5013.438826043454 | 600.594778086779 |

Misses are measured against the fixed arrival-cutoff target state in SI,
SSB/J2000, at the same TDB epoch. The earlier point is retained in
[ADR0360](0360-record-retained-physical-result.md). E25 reductions use its two
bracketing baselines; those baselines differ slightly from the earlier E21 point.
The [command-pair record](experiments/0376-command-pair.json) retains named units,
frames and exact control words. The closed capsule also retains the original
proposal and its parameter words.

Against **each** baseline, actual weighted cost reduction is
75,147,821.92509009, versus the frozen prediction 75,664,431.14320228. These are
costs in the unchanged scaled residual coordinates. The actual/predicted quality
ratio is 0.9931723636812329, above the fixed 0.25 requirement. Actual reduction
exceeds 0.001 and both actual SI blocks are nonregressing against both baselines.
The prospective local progress gate therefore passes.

The relative response-vector defect is 0.003868703604101689 (0.386870%), with
position and velocity response defects of 463.3898525695389 m and
0.038507653719003734 m/s. These vector diagnostics describe agreement with one
frozen prediction. They are separate from cost quality and physical accuracy.
Closure remains false against the unchanged 1000 m / 0.01 m/s limits.

All four cold phases, their actual processes and parent readbacks pass the fixed
60 / 60 / 180 / 60 s caps. Native preparation and collection retain their shared
60 / 120 s limits. Caller finalization is 10.662106042000232 s within the original
420 s total limit, with no reset. The standard TudatPy mass-rate deprecation
warning is retained in native stderr; it is a warning in this successful process.
Sources and inputs remain unchanged throughout the episode.

## Independent evidence and verification

The maintained independent result audit returns
`passed-prospective-evidence-only`, with `passed=true`, `progress_passed=true`
and `closure=false`. A separate standard-library Decimal90 saved review confirms
proposal arithmetic, method identity, command words, all three rows, counts,
settings, masses, baseline comparisons, timing, actual stdout/receipt/hash joins
and the reported decisions. That review reads saved evidence without another
solve, new point, SPICE query or propagation. It joins resource and environment
hash maps to the admitted inputs; it does not reread their large files.

[Outcome](experiments/0376-outcome.json),
[command pair](experiments/0376-command-pair.json),
[independent saved review](experiments/0376-independent-review.json) and
[closed original evidence](experiments/0376-prospective-trial-evidence.zip)
retain the exact proposal, observations, receipts, warning and caller evidence.
The original evidence remains unchanged. No new optimizer, SPICE query or
propagation is performed while retaining this evidence. Archival summaries derive
norms and deltas from saved bytes. Runtime, tests, dependencies and scientific
thresholds are unchanged.

The unchanged qualification identity reuses 390 targeted tests, 8854 portable
tests, 413 established live tests, Ruff and strict OpenSpec validation from
ADR0375. Runtime tests were not rerun for this evidence-only stage.
[Document verification](experiments/0376-document-verification.json) records the
final facts, links, source/history preservation, diff and strict validation.

## Decision, consequences and practical horizon

The bounded goal of producing an admissible command pair and independently
checking useful prospective progress is achieved. Retain this promising research
point with its exact evidence. The result supports local prediction usefulness
for this one command; it supplies no global convergence guarantee, production
adoption, 99% trajectory-accuracy claim, physical accuracy validation or safety
qualification. M3 and target closure remain open.

Stop the automatic chain of small command steps. A next bounded closure or
reachability formulation must address the saved TRF prediction/measurement
mismatch and small-step termination diagnosed in
[ADR0307](0307-diagnose-saved-xtol-stop.md). A blind optimizer restart or another
h/4 solve would leave that question unresolved. This result creates no new
experiment design or execution authority. Revisit continuation after a separately
bounded closure or reachability question addresses that evidence and receives
its own required qualification.

The remaining position and velocity misses are large. One passing local step
provides no defensible iteration count or completion date for closure, and
reachability under the fixed physical and command constraints remains unproved.
Automation stays PAUSED; earlier failures and evidence remain preserved.
