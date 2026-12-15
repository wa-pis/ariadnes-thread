# 0396 — Keep burn epochs distinct in the numerical domain

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted within renewed fixed-problem compute authority
Implementation / verification: not started; independent saved-scalar design review PASS
Scope / milestone: M3; numerical-domain and truthful failure-reporting repair
Base revision: `ec60517164e6dbe4a1ce5d8cdabdaf8f230ed9be`, qualified runtime unchanged at this design stage
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes: ADR0394 as the next actual fitting policy; historical method/evidence remain available unchanged

## Context and constraints

[ADR0395](0395-retain-real-epoch-domain-preflight-refusal.md) preserved a correct
pre-factory refusal at32/64 numerical corners and a secondary profile-reporting
bug. Extra optimizer time cannot repair collapsed binary64 epochs. The seed itself
has distinct burn/coast epochs. Keep all original physical bounds/inputs/h/u16,
44 physical sources/15 resources/four Conda records, vehicle/forces/epochs,
selected orbit goal and1000m/0.01m/s plus mass/event/resource/precision gates.

## Options considered and decision

Reject bypassing the epoch guard, altering physical lower fractions/epochs,
rephasing the native time interface, or silently changing the consumed method.
Retaining the entire old lower inset is simple but excludes more than needed.
A strict half-ULP floor approaches rounding ties unnecessarily. Use one full
local epoch ULP as a conservative **numerical** margin, with actual rounded guard
checks decisive; do not claim the rational formula alone proves rounded validity.

Add `native-trf-lsmr-epoch-span-v1` in the same maintained producer/checker/entry,
preserving old methods, schemas and arithmetic. Use existing span input/result/
audit schemas distinguished by method and an exact new numerical-policy schema
`ariadna-e29-epoch-span-policy-v1`. Keep factors[1/64,1/16,1/256,1,1,1/256],
ftol/xtol1e-12 and an explicit `epoch_guard_ulps_hex` equal to1.0.hex(), alongside
the existing factors/ftol/xtol policy fields. Preserve original/effective h
separation, genuine0391 repeat125 seed and authenticated0393 empirical basis.

Derive the ordinary measured-span numerical bounds first. Require explicit
finite ordered departure/arrival TDB epochs; no epoch defaults. Let
`s = nextafter(max(ulp(departure),ulp(arrival)), +infinity)` seconds.
Use the actually rounded split-axis minus probe at lower5 and plus probe at
upper5. With exact binary64 operand fractions let `a` be the minimum of that
lower split and one minus that upper split; let `b` be the minimum of lower5
and one minus upper5. With original maximum burn duration `M`, raise **only**
numerical lower2 to `nextafter(float_exact(max(ordinary_lower2, s/(M*a),
s/(M*b)+effective_h2)), +infinity)`. Other numerical bounds/effective spans and
the physical box remain unchanged. Reject nonpositive fractions, collapsed or
empty intervals or a seed outside the resulting strict numerical interior.

Check all64 corners and their12 actually rounded signed single-axis probes,
832 unchanged physical-domain checks, before initializer/factory/native dispatch.
Retain every per-command/probe/mass/epoch guard. Endpoint duration monotonicity
supports checking extrema; it is not a universal proof for the rounded coupled
mass sum. Intermediate multiplication rounding still requires actual checks.
Independent saved-scalar review gives lower2=1.800883633963141e-5,
hex `0x1.2e235cf548a4fp-16`, and all832 pass for the fixed retained inputs;
genuine125 remains strictly inside. This is static chart evidence, not propagation.

Initialize only a valid declared data profile and canonical bundle identity
before physical validation; malformed/unknown inputs remain refused. Persist a
zero-row preflight-refused report with its original first error before secondary
administrative checks. Keep the phase/parent failed, authenticate failed receipt/
request/source/claim/stdout/report joins and preserve child first error through
the parent. A tampered or absent failure receipt never becomes successful or
auditable trajectory evidence. Skip ordinary audit and factory/initializer/solver
after preflight refusal. Preserve old failed artifacts; no process-success promotion.

## Qualification and complete campaign

First implement independent exact/Decimal domain oracles, unequal epoch spacings,
near-power-of-two/tie/rounded-probe/invalid inputs and all832 artificial checks;
preserve the known-feasible6x7 near-upper root and old-inset impossibility bound.
Run the same cheap authenticated static check on the saved retained bundle before
the full suite, without SPICE/factory/initializer/propagation/optimizer. Preserve
that explicit scalar-only record; reject the whole box if any check fails.

Qualify retained and synthetic early failures in legacy/span/epoch modes, correct
profile/source/first-error/report publication, zero scientific calls, no audit,
tampered failed receipt rejection, and actual full239/717 cold success/partial/
deadline paths. Run targeted then frozen mandatory portable/live/Ruff/strict,
retain every failure, update status and commit/push before real fitting.

Then perform one new identified fit from the same authentic0391 genuine seed,
not the failed preflight or a probe, with fresh source/resource/process admission
and exact canonical bundle/static checks before dispatch. Preserve all rows,
genuine return/replays/progress/resource ledgers and independent saved-only audit.
Same TRF+LSMR/inner7,18 requests/239 evaluations/717 arcs and120/1320/60/1500s
operational blocks remain; ADR0388 removes the global cap, not evidence boundaries.
Useful audited progress can support justified continuation; new stagnation needs
analysis. A nominal root requires same-command/phase tighter closure/all four
agreement gates; failed agreement triggers same-candidate integration-precision
qualification before another optimizer retune. No new physics or relaxed tolerance.

## Consequences and revisit conditions

This raises a tiny lower numerical strip; it does not change physical mission
limits or claim feasibility. All other ADR0394 numerical choices and its known
profile-disagreement warning persist. Revisit this policy on any static refusal,
new stagnation or actual precision failure; retain each outcome. Do not repair
the guard by weakening it. M3/task3.9 and physical accuracy/safety remain open.

## Evidence and verification

[Independent design review](experiments/0396-epoch-domain-design-review.json)
and [its frozen manifest](experiments/0396-epoch-domain-design-review-manifest.json)
use saved scalars only; [closed design evidence](experiments/0396-epoch-domain-design-evidence.zip)
also preserves the independent scalar oracle. ADR0395 retains the actual first refusal and the distinct
earlier half-ULP proposal. Design/source/factual/link/diff/strict checks accompany
this commit. No implementation, new SPICE/integration/optimizer or actual fit has
occurred under the new method. Full runtime tests are not repeated for design.
