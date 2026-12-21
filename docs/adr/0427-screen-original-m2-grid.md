# 0427 — Screen the original M2 grid before choosing a physical candidate

Date: 2026-12-21 (Europe/Samara)
Decision status: accepted — user selected the full-grid comparison before a physical trial
Implementation: isolated collector, screen and audit implemented; the measured replay and verification are retained in [ADR0428](0428-retain-original-m2-grid-screen.md)
Scope / milestone: M3, E33.4–E33.7; one original M2 grid and its offline comparison
Base revision: `4b902cb735af40c362613844547941c46da151d6`, clean published dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-screen-the-complete-original-m2-grid-before-a-physical-trial), [design](../../openspec/changes/refine-physical-trajectory/design.md#current--screen-the-original-m2-grid), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; extends the scope after the completed [saved-only screen](0426-screen-saved-m2-alternatives.md).

## Context and constraints

Can screening the full original M2 grid reveal useful energy/geometry
trade-offs hidden by the time/propellant Pareto filter? [ADR0119](0119-positive-ideal-m2-reference.md)
recorded 1,980 solutions, zero failures, 256 ideal mass-feasible solutions
and 16 retained rows. [ADR0426](0426-screen-saved-m2-alternatives.md)
evaluated those 16; the missing 240 mass-feasible rows could contain
options that were dominated on the original two objectives. It retains
its arrival-first nomination `d0004-t0000`; any previous preference for
`d0004-t0001` is deferred until the full comparison and user choice.
The 1.994 s historical measurement includes two searches and two ideal
samplings. It is context, not a prediction for the new workflow.

## Options considered

- Proceed with one of the retained alternatives: cheapest preparation,
  but leaves most ideal mass-feasible cells unscreened.
- Replay the original 44 × 45 grid and export before filtering: selected;
  directly tests the loss from filtering and preserves comparability.
- Increase resolution or optimize with finite burns now: deferred until
  the original-grid result justifies a new scope.

## Decision and rationale

Replay the unchanged [ADR0119 scenario](../../examples/r1_m2_reserve_reference.toml)
with the pinned TudatPy/SPICE kernels, M2 constants and existing
Sun-centred zero-revolution prograde Lambert solver. Keep the 2,000/500 kg
vehicle, 1,000 N thrust, 450 s Isp, window, orbit shapes and orientations,
free Mars arrival phase and all physical gates. Capture the solved ledger
at the existing private cell evaluator before Pareto filtering. The
observer is installed only inside the isolated collector process. Keep
the normal public M2 result and its ordering, filtering, signatures and
CLI unchanged. Bind the input, ordered resources, source revision,
row identities, outputs and tool versions in new artifacts; retain the
first failure. No second live search or ideal coast sampling is needed.

Require all 44 × 45 cells exactly once, 1,980 solved, zero failures,
256 dry-mass-feasible rows and the same archived 16 Pareto candidates
with their scientific values and order. The two retained ADR0119
scientific outputs must agree. Check scenario, solver/model, GMs, radii
and ordered kernel names and hashes against the archived inputs. On a
mismatch report the first difference; do not rank a drifted grid,
adjust the inputs or silently repeat it.

Compute ADR0426's four proxies on every solved row: total ideal delta-v,
unsigned departure and arrival plane angles and the worse ideal burn
duration divided by its configured orbit period. Preserve both excess
vectors, delta-v components, burn durations and ratios, and ideal
dry-mass margin. Add max angle, both absolute normal projections of
the J2000 excess velocities, and the signed ideal delta-v headroom
from dry mass, `g0 Isp log(m_final / m_dry)`. Compare deterministic
four-objective fronts for the original M2 dry-mass filter and the
separate filter `m_final - m_dry >= 50 kg`. Report their memberships
and differences; do not treat 50 kg as a physical gate.

Rank each eligible group separately by energy, worst angle and each
normal speed, breaking ties by total delta-v then ID. Treat the six
balanced-screen thresholds as diagnostics (10° per angle, 200 kg
margin, 4,500 m/s total, 40% and 15% burn ratios). Report counts and
joint matches. Recommend from the 50 kg pool: among joint matches,
prefer the most grid-adjacent joint matches (four cardinal neighbors),
then smaller worst angle, total delta-v and ID. If there are no joint
matches, use that pool's minimum worst angle; if the pool is empty,
withhold a recommendation. Neighbor counts do not validate robustness
under physical dynamics.

Start the comparison table with the four reference IDs:
`d0001-t0035`, `d0004-t0000`, `d0004-t0001` and `d0004-t0006`.
Add the recommendation and the unique leaders from the 50 kg pool,
then fill to at most ten from its four-objective front. Prefer
unrepresented departure dates, then the ADR0426 maximum separation
from the nearest retained pair of excess directions, then total
delta-v and ID. Mark the table rows in six heatmaps sharing departure
date and time-of-flight axes: total delta-v, two plane angles, dry
margin, worst angle and worst burn ratio.

## Consequences and revisit conditions

An ideal shortlist does not establish a finite-burn solution, navigation
accuracy or safety. No M3 integration, physical targeting, real TNW
capture, E31.3 repeat or larger grid is authorized in this campaign. Stop
after the independently audited report and recommendation for the user's
selection of the first physical candidate. Automation stays paused.

The existing [production handoff](../../openspec/changes/refine-physical-trajectory/specs/physical-trajectory-refinement/spec.md#requirement-verified-m2-candidate-handoff)
only admits a reproduced member of the original time/propellant Pareto
front. It remains unchanged. For a separately selected off-front candidate,
propose a distinct `research_grid_candidate` contract (design only):

1. Join the candidate's exact grid cell and ID to the hash-bound full-grid
   ledger and a passing cold audit for the same scenario, grid, M2 model,
   runtime/solver and ordered kernels. Reproduce the selected canonical
   cell from the admitted snapshot; require the unchanged handoff
   comparisons (identity and time within 1 µs, speed within 1 µm/s, mass
   relative error within 1e-12; identities exact). Refuse missing evidence,
   altered fields, mismatched phase/vehicle inputs and ineligible ideal mass.
2. Keep the M2 excess vectors and scalar maneuvers as seed inputs only.
   Under separately authorized preparation, obtain named geometric Moon
   and Mars SSB/J2000 body states at the new departure/arrival epochs,
   derive coepoch orbit boundaries and construct a fresh command seed for
   this candidate. Require existing force, mass, continuity, numerical
   and failure gates. No inherited commands or body-centre endpoint
   masquerades as an M3 state.
3. Exercise positive off-front membership and rejected tampered/duplicate
   cells and wrong scenario/grid/kernel/model through the research path;
   verify the public production path still rejects the same off-front row.
   No relaxed production validation, production result, or M3 completion.

## Evidence and verification

Qualify the private export path through cold synthetic controls and verify
unchanged public results. Record the one replay's complete ledger, all
proxy metrics, metrics/maps provenance, and an independent offline audit
that reconstructs the historical front, masses, proxies, extended fronts,
shortlist, reserve sensitivity and report data from source operands without
importing the producer. Run relevant portable checks, isolated native M2
checks, Ruff and strict OpenSpec. The current scope excludes M3 integration,
including broad test invocations that perform it; report any required full
qualification deferred by that exclusion. Link the result record from
OpenSpec and retain all ADR0119/ADR0426 artifacts unchanged.

### Implementation verification

- [Collector](experiments/0427/collect.py), [screen](experiments/0427/grid_screen.py)
  and [independent auditor](experiments/0427/grid_audit.py) run as separate
  processes. [Focused tests](../../tests/test_e33_full_grid.py) cover unchanged
  M2 filtering, analytic metrics, both reserve boundaries, full-size
  artificial input, file exclusivity and tampered operands and maps.
- 96 focused portable checks and 13 isolated native M2 tests passed.
  No full live run: existing live tests/CI include M3 integration.
- An early private callback edit to `transfer.py` caused archived M3
  source-pin refusals during the first portable run (stopped). The
  experiment now observes the unchanged evaluator in its own process.
  The affected artificial replay tests pass without modifying a source
  pin, scientific gate, production module or existing test.
