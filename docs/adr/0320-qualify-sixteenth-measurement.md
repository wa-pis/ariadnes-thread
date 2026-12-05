# 0320 — Qualify the approved H/16 measurement

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted; user approved ADR0319's four-row proposal
Implementation: E16.1 archived producer/native seam/independent auditor complete
Verification: 33 manufactured methods PASS; real E16.2 not yet executed
Scope / milestone: M3 finite-response research; no runtime adoption or F18 closure
Base revision: `b36b29312d180e9d90591909a4df1b4f57110502`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-angular-response-and-numerical-profile-sensitivity), [design](../../openspec/changes/refine-physical-trajectory/design.md#angular-numerical-profile-proposal-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

The user's reply “деай” approves the concrete [ADR0319](0319-measure-profile-sensitivity.md)
H/16 question: qualify, then measure exactly four original-nominal rows once with
unchanged physics and mission tolerances. No repeated confirmation is required.
The archived approval records this scope. All other five parameter words,
states/epochs, vehicle,13kernels, force sources, solver settings and1000m/.01m/s
mission closure remain fixed. Retained0316 H/H4 observations are not repeated.

## Options considered and decision

Rebuilding an optimizer/integrator is unnecessary. Minimally adapt the archived
worksheet and separately written Decimal60 auditor, reuse the existing standalone
three-arc engine and unchanged180s/60s guards. No new framework/dependencies or
production changes. Only the approved first/±H16/last plan,4/12 caps and finite
comparison change. Native calls use `_compose_research_run(...,tighter=False,
register_control=True)` with fresh budgets/environments; each normally registers
1control/3attempted/3completed arcs and retains all three actual nominal settings.
The pure source-pinned nominal settings declaration is checked via AST without
importing the scientific module. Historical nominal packet remains six rows/6/18;
it is never rewritten to satisfy the new four-row4/12 admission.

Each source's first baseline anchors its own signed forward/backward/centered
secants and affine-zero remainder. Actual binary64 u,v,q and words are retained;
rounded symmetry is not assumed. Report D(H/16)−D(H/4) alongside retained
D(H/4)−D(H), componentwise, scaled and in SI, with separate position/velocity
norms. No ratios, extrapolation, hybrid, new fit, derivative-accuracy/convergence
threshold, profile adoption or optimizer continuation is introduced.

The first new nominal baseline replays retained0316 nominal; final row3 replays
new row0 under unchanged inclusive10m/.0001m/s/1e-6kg binary64 threshold operands.
The Decimal60 auditor independently binds raw0306/0316 pins, plan/control/context,
nominal settings, mass/rocket/time/counter ledgers, all finite-response quantities
and units. Readback is1e-7+1e-12*abs(expected) in scaled components before SI.
First failure stops without retry. Guards preserve full logs/argv/first error,
partial counts and cleanup; an outer observer must not kill the cleanup owner.
Parent OS finalization is not preemptible; late returns are rejected afterward.

## Evidence and verification

[Qualification result](experiments/0320-sixteenth-qualification-result.json) and
[retained sources, frozen inputs, full logs and review](experiments/0320-sixteenth-qualification-evidence.zip)
contain14Python pins and four exact new command/control rows. Final qualification-01
passes8+8+10+7=33 methods under pinned Conda Python3.12.14 `-I -B`, each group
below60s, with unchanged source pins and full actual argv/stdout/stderr.
Independent Fraction/Decimal60 tests cover affine/zero/quadratic/cubic/cancelling
responses, actual asymmetric and negative offsets, collapsed H16 coordinates,
signed zero, malformed input/settings/words/units, exact replay boundaries,
first-error/partial-counter/mass/deadline refusal and fake native entry.
Independent exact-source/qualification review passes. Old guard qualification
is reused by byte identity plus a fake argv check, without repeating its suite.

Plan-only preparation reads authenticated saved archives. No real native entry,
scientific import, kernel/resource read, SPICE query, propagation, real response
calculation or optimizer ran. Applicable fullsrc/tests plus worksheet Ruff and
strict OpenSpec pass. Runtime/tests/CI/dependencies remain unchanged; portable/live
pytest and successful earlier experiments/qualifications are not repeated.
[Documentation verification](experiments/0320-doc-verification.json) checks links/
anchors, archive CRC/manifest/pins, protected history, legacy file, diff and strict.
Old ADR/evidence and moon_to_mars.py remain intact; F18/strict M3 stay open.

## Consequences and next boundary

Artificial qualification does not validate physical output or achieve the target.
After this verified commit/push, fresh exact archive/source/context/Conda/kernel/
resource/profile admission permits the already approved E16.2 once:4objectives/
12arcs/shared120s/external180s and one60s independent saved audit. Keep the two
nominal replay gates, full ledgers/pins/cleanup and first-failure stop. No repeated
H/H4, additional scale/axis/profile/optimizer/command selection follows. No extra
user decision is needed for this already approved four-row measurement.
