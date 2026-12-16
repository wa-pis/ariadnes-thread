# 0402 — Run one continuous centered shooting solve

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted under the user's no-resource-cap instruction
Implementation / verification: implemented and qualified; actual nonroot execution retained in [ADR0403](0403-retain-continuous-stop-and-check-current-precision.md)
Scope / milestone: M3; same selected finite-burn Moon-to-Mars problem
Base revision: `613edd8b8c56998c1b67e0f4fc889640d86ed8b9`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes: ADR0400's18-request/239-evaluation/restarting operational policy only for the explicit new method; all old methods/evidence remain unchanged

## Context and constraints

The latest user explicitly asks to remove resource limits and calculate the fixed
problem. [ADR0401](0401-retain-padded-targeting-and-numerical-stop.md) preserves
two capped blocks, not a converged optimizer. The second stopped the campaign's
eligibility policy after18 requests with no accepted update. This is neither a
SciPy stationarity finding nor an infeasibility proof. Restarting repeatedly
also resets trust-region state. Its source-derived startup radius~316227 gave a
grossly nonlocal first step. Small-step prediction/precision issues remain real.

Do not change candidate d0001-t0035, lunar initial state, epochs, vehicle/dry
mass, force models,15 resources/four Conda records/original44 physical sources,
canonical SI/TDB/J2000/SSB inputs, selected Mars orbit, physical/numerical epoch
bounds, h/u16/effective spans,1000m/0.01m/s closure or any numerical/safety gate.
No paid external computing, dependency/backend change or mission-safety claim.

## Options considered

- More18-request restarts: resets the solver state and retains a resource-driven
  stopping policy that the user has now explicitly removed.
- Merely raise a cap: preserves problematic absolute-coordinate startup and
  eventually imposes another arbitrary research resource cutoff.
- Recenter and run continuously: smallest substantive fix for the observed
  startup issue while retaining the existing numerical derivatives and dynamics.
- Change finite-difference scales or integration profiles simultaneously: would
  confound the coordinate experiment; reserve a separate precision response if
  observed numerical termination or unchanged profile checks require it.
- Change fuel/mission geometry: requires a physical decision, unsupported here.

## Decision and numerical recipe

Add one maintained CLI/module method native-continuous-centered-exact-v1.
Authenticate published0401 block1 ZIP SHA256
8f29564f1804ecbb6f2401944b410f21029bbe7239e3aea4aa99bbf45714a160,
genuine99/repeat115, through the existing independently audited eligible-parent
admission. Preserve that input bundle's original padded epoch method as the
admission geometry/source identity; do not relabel old records as new results.
Keep the0391/0393 immutable anchor and all original source/replay checks.

The new solver uses z0=seven positive zeros. Derive center by the original
pinned physical-chart TRF initial-interior adjustment of the incoming six
parameter words plus zero phase offset, then use q=RN_exact(center+z) componentwise.
Keep the exact incoming seed replay separate from this standard numerical start.
Saved-only selected-source geometry has upper q2 distance5.809797087863444e-13
before adjustment and1.000000082740371e-10 afterward. At that adjusted center the
translated z0 stays zero, preserving the historical first physical command while
avoiding an additional source-specific startup nudge. This is static geometry,
not a new native evaluation or evidence that the whole search will converge. Use exact binary
rationals followed by one binary64 rounding, unchanged physical coordinate units
and x_scale=[.25,.25,.1,.25,.25,.1,.25]. Translation only: no h-based rescaling.
Translate numerical q bounds with inward rounding and prove mapped endpoints
stay inside authoritative bounds. Validate every mapped point; never clip it.
Preserve actual raw z words and mapped q words for every objective/callback and
genuine return. Distinct z can map to identical q; select by genuine z identity
and mapping together, not a best probe or q-only lookup. Preserve canonical
positive-zero origin and reject nonfinite/invalid/collapsed charts.

Use the existing deterministic free-phase initializer once and freeze its words.
Keep six native central derivative columns using the same actual endpoint spans,
exact saved-state subtraction and S-normalization, plus the same analytic phase
column. Translation gives the same real chain-rule J; keep the physical6x7
matrix and append one positive-zero row only at pinned SciPy1.17.1 TRF/exact.
Retain genuine seven-word optimizer.fun with canonical+0 tail, raw z/gradient/
active-mask/status/cost/counts; never replace the optimizer result with a probe.
Keep ftol=xtol1e-12,gtol1e-8,linear loss and empty tr_options. Translation changes
the numerical trust/stopping geometry, not the physical acceptance criteria.

SciPy may move z0 inward near a transformed boundary. Independently reconstruct
the actual initial z/q and initial Delta from its declared recipe; do not promise
Delta=1 universally or silently discard startup movement. Separate exact incoming
seed replay from the first optimizer objective. Retain all numerical outcomes.

## Continuous execution and evidence

There is no research wall-time, objective, Jacobian, native-evaluation, arc or
global archive-size quota for this mode, and no restart after18 requests. Set
max_nfev=sys.maxsize as the representable API counter ceiling, explicitly recorded
as a platform limit, not a meaningful allocated compute budget. Existing bounded
methods and their schemas/clocks remain intact. Finite input authentication and
individual three-arc physical invariants remain validation, not search quotas.
Use the authoritative prepare_trial/evaluate/verify_final boundary without a
research timeout (finite maximum deadline adapter explicitly recorded); never
alter its physical/integration/event/mass behavior. No synthetic fixture or
preloaded evaluator may masquerade as retained computation.

Persist append-only individual native rows, objective q/z/phase observations,
complete or partial Jacobians, accepted callbacks and first failures. Keep a
small current checkpoint rather than repeatedly copying a capped cumulative
snapshot. Exclusive creation and content hashes prevent rewriting history;
checkpoints may reference completed immutable records. Preserve stderr and
exceptions/interruptions, frozen checkout and pre/post resources. Do not lose a
failed row or create fictitious successful process evidence.

Stop on the actual solver's numerical termination, user interruption, input/
native/resource integrity failure, or nominal physical closure callback. On
nominal closure consume exactly one returned-command nominal replay and exactly
one same-command/phase tighter evaluation with unchanged all-four10m/0.0001m/s/
1e-6kg agreement gates. Scientific acceptance requires the original closure and
numerical prerequisites; continuous safety and independent physical accuracy
remain unclaimed. Failure or no closure triggers diagnosis, not automatic
unchanged restart. A failed precision comparison stays failed and takes priority
over more fitting. The user need not reapprove ordinary fixed-problem work.

## Qualification and execution

Before implementation completion, qualify exact-map/bounds/ULP-alias/startup
oracles, unchanged6x7/zero-padding algebra, actual pinned SciPy near-bound known
root, honest nonroot termination and callback identity. Artificial cold execution
must cross18 objectives and239 rows without restart/hidden quotas, preserve
partial/interrupt/import/native/source failures and reject changed source/phase/
probe/unreturned/ineligible parents before science. Independent saved-only audit
reconstructs commands, phases, stencils, counters/raw return and exact costs,
replays, settings, mass/event/all-four decisions without producer formulas or
new SPICE. No finite synthetic run can prove unlimited hardware capacity.

Authenticate actual saved block1/anchor/domain statically before costly full
qualification. Run focused, frozen complete portable/live, Ruff and strict checks;
retain first failures and measured provenance, commit/push qualified code before
fresh actual admission. Then immediately execute one continuous fixed-problem
calculation under existing authority, monitor it, independently audit complete/
partial saved evidence and preserve a consolidated result/commit/push. No final
handoff merely at qualification while useful authorized computation remains.

## Consequences and revisit conditions

This removes research quotas and isolates coordinate-startup/globalization. It
does not cure demonstrated profile disagreement, certify derivative accuracy,
guarantee convergence, global feasibility, physical accuracy or mission safety.
Storage/memory/hardware remain finite even without allocated research caps.
Numerical termination without closure, unresolved same-profile descent or failed
tighter agreement requires evidence-based numerical/precision work; a physical
contract change still requires the user's choice. Preserve old failures and
never weaken tolerances to label a result successful.

## Evidence and verification

Design uses only ADR0401 saved observations and installed pinned SciPy source;
no new propagation, SPICE or optimizer during this decision. Independent review,
facts/local links/diff and strict validation precede implementation. Record
qualification and actual outcomes separately from design acceptance.

### Qualification result — E29.24

[Metadata](experiments/0402-qualification.json) and
[exact evidence](experiments/0402-continuous-qualification-evidence.zip) retain
the measured9c4cc1c checkout plus six then-uncommitted implementation/test files.
All2257 files/Git stayed unchanged through required make test:10218portable,
42existing opt-in historical-environment skips,413live,3627.400678583s total;
portable3037.52s/live585.39s. Ruff and strict OpenSpec pass. No retained continuous
optimizer or trajectory was executed during this qualification.

Saved block1 genuine99/repeat115 and832 domain guards pass before full with zero
factory/SPICE/native/optimizer calls. The original66 runtime hashes remain
unchanged;69 current runtime/seven installed SciPy sources are pinned alongside
original44 physical sources/15 resources/four Conda records. The exact centered
domain and pinned initial physical command agree with the independent static oracle.

Producer17 initial cases plus its startup-order regression pass; the independent
checker49 final focused cases pass, including actual pinned known-root callback
semantics, nonroot termination and rechained forgeries. Actual cold qualification
performs21 objectives/21 Jacobians/275 native rows/825 arcs/one solver call.
Original cold10pass/3fail from the newline boundary, the minimal repair and three
repaired passes are retained; all13 cold cases pass at final sources in full.
Earlier producer bytes are exact hash-matched post-hoc reconstructions, explicitly
labelled as such. No failure was converted into a successful historical receipt.

The61,517,936-byte evidence ZIP contains8212 exact members, including current
full-cold shared input capsules and frozen/actual-exit receipts; SHA256
532eb11514784de9718e46b6bc24b071a8e5ef8656009bf43c6ae9133e33845e.
Numerical callback optimality preserves pinned SciPy's previous-outer diagnostic;
current gradient and genuine raw return remain independently checked. This is
qualification, not target closure, physical accuracy or mission safety. Proceed
to the already authorized actual continuous calculation immediately after push.

Independent [publication review](experiments/0402-publication-review.json) and
[review source](experiments/0402-publication-review-evidence.zip) pass8448 saved-byte
checks, including all8212 members, final cold shared inputs, current source pins
and full receipts. This adds no SPICE, propagation or optimizer execution.
