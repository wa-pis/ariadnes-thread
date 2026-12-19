# 0421 — Design one 450 kg dry-mass trial on the selected Mars orbit

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — separate research scenario and prospective protocol only
Implementation: E31.2 software qualified; E31.3 consumed with an audited partial result in [ADR0422](0422-retain-e31-450-kg-result.md)
Scope / milestone: M3, E31; one fuel-availability probe and at most one fit
Base revision: `86e4899f6aea829cf69b9dbbbc41d14752630e8b`, clean dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e31--test-one-lower-dry-mass-scenario), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-separate-450-kg-vehicle-variant)
Supersedes / Superseded by: none; extends the conditional option in [ADR0384](0384-design-one-free-arrival-phase-campaign.md)

## Context and constraints

Can the selected E29 seed reach the same Mars orbit in one qualified local
trial if the spacecraft has 50 kg more usable propellant at the same initial
mass? [ADR0403](0403-retain-continuous-stop-and-check-current-precision.md)
ended on `xtol`: 7,353,676.863 m and 20.4568555 m/s misses, with about
2.047 g of propellant left. Its saved affine root asks for about 33.4 kg
more propellant. That is a local model result with uncertified derivatives;
it is neither a lower bound nor a prediction that 450 kg will close.

[ADR0409](0409-retain-step-only-precision-observations.md) shows that the
saved T2/T3 pair at 500 kg fails agreement even at the same commands.
[ADR0419](0419-retain-directional-screen-result.md) and
[ADR0420](0420-design-empirical-allowance-check-for-departure-anchors.md)
retain the unresolved departure bracket. Further saved allowance attribution
cannot supply the missing below-level anchor. E29.56 is deferred with its
gates intact; it is not an E31 prerequisite. No numerical recipe is adopted
for production by this decision.

## Options considered

- Resume the unchanged 500 kg fit: the previous run terminated naturally,
  has almost no propellant headroom, and supplies no reason to repeat it.
- Try 450 kg at the same geometry: selected to isolate the fuel constraint.
  It creates a new hypothetical vehicle, so success does not qualify 500 kg.
- Free the lunar phase at unchanged mass (E32): tests a different
  explanation. Do not mix it into E31 or automatically switch after a miss.

## Decision and rationale

### Scenario and exact seed

Use `e31-dry450-fixed-geometry-v1` with the same
`f0-free-mars-phase-v1` boundary, candidate `d0001-t0035`, initial mass
2,000 kg and dry mass 450 kg. At fixed wet mass the usable propellant
changes from 1,500 to 1,550 kg. Change only the dry-mass input and its
derived mass/burn-domain values. Keep the departure state and phase, start
and arrival epochs, two finite burns and intervening coast, thrust, Isp,
mass flow, forces, kernels, environmental resources, and target orbit and
Mars state identical. Use SI, SSB/J2000 canonical states and native TDB
time. Keep all existing geometry, positive-burn/coast, ordered
representable epoch, event, mass strictly above dry, clearance and resource
checks. Existing independent physical and mission safety gates remain open.

Bind the original scenario by its own raw/normalized roles. Build a new
separately hashed scenario and input bundle from it; allowlist the single
normalized input difference and independently reconstruct all derived
values. Pin the [ADR0403 outcome](experiments/0403-continuous-outcome.json)
(`4160aa4873712e22e692c79ddd77f80f98e0b890e51782f88bcea28a5ca29537`)
and [capsule](experiments/0403-continuous-retained-evidence.zip)
(`8f4cb7467eab4c9773c6cd3d2974beacbca9706375437e8300102cf6d0421df3`).
Verify the manifest, original audit and genuine optimizer return row 77
(record 200, SHA-256
`0f89c185c0df5be22d8d8fba893d4d7e8e3c63c827957edf571709b6c57a0210`)
and exact repeat row 106 (record 281). Use the source six physical command
words (four TNW angles and two burn durations in seconds) and delivered
phase `0x1.4c3cec0ed1b89p+1`. No phase initializer, best probe, old Jacobian,
or relabelled 500 kg state row.

Compute the maximum burn time with the existing binary64 operation order
`Tmax450 = (2000 - 450) / mass_rate`. Take the original rounded chart
total `Tseed = q2_500 * Tmax500`, keep the exact saved split and angle words,
and use one rounded exact-rational quotient `q2_450 = RN(Tseed / Tmax450)`.
Require the unchanged forward chart to reproduce **both** literal burn
words and all four angles bit for bit before native preparation. On the
pinned source this yields `Tseed = 0x1.9db7acec470d9p+12` s,
`Tmax450 = 0x1.ab8236c8b4394p+12` s and
`q2_450 = 0x1.ef7bb2a8a2ab4p-1`. Rebuild the mass/epoch domain, inset and
distinct actual-offset probe geometry under the new denominator. Refuse on
word, epoch or domain mismatch; no clipping or reuse of the old search box.

### One prefit signal check, then at most one fit

Use unchanged T2/T3 profiles and arc-start constant inertial origins from
[ADR0406](0406-test-constant-inertial-origins-for-precision.md) and
[ADR0408](0408-design-step-only-precision-continuation.md), with the original
force equation and boundary carries. Capture actual native start/end
receipts for both profiles through the shared arc readback path, and
verify the scheduled/coepoch native keys. Existing scheduled binary64
labels alone do not prove equality. Add receipts without changing any
step setting. Authenticate the
[profile qualification](experiments/0408-step-refinement-qualification.json)
and bind E31's exact runtime and profile receipt before retained use.

Compare the exact seed and one fuel-only probe, at the same fixed delivered
phase, in both profiles. Use
`q2_probe = RN((Tseed + 1 kg / mass_rate) / Tmax450)`, with exact rational
arithmetic on the input words up to the single rounding into the fraction.
Keep the split and angles. Check the mapped positive distinct
commands and joint epoch, fuel and mass bounds before dispatch; retain actual
mapped durations and added propellant, including rounding. This single
increment samples a small part of the +50 kg domain; it is not a new optimum
guess or a derivative certification. Collect in order seed T2, seed T3,
probe T2, probe T3: four evaluations and twelve continuous arcs on complete
collection, none from prior 500 kg archives. Refuse before any fit on an
invalid or partial collection.

For each terminal SI block `b` (position and velocity), write
`delta_p = endpoint_p(probe) - endpoint_p(seed)` with profile `p`.
Let `S = min(norm(delta_T2), norm(delta_T3))` and let `N` be the largest of:

- the existing absolute profile comparison gate for that block
  (10 m or 0.0001 m/s);
- the norms of T3 minus T2 at the seed and probe, respectively;
- `norm(delta_T3 - delta_T2)`.

Both blocks must have `S > N`; equality, zero and weaker or inconsistent
response stop fitting. Use exact squared-norm comparisons on the saved
binary64 words and retain the signed vectors. Record target-miss changes
and the ordinary absolute all-four agreement at both points separately.
A resolved response permits an exploratory fit even if the seed or probe
fails absolute agreement. It cannot set numerical agreement or closure
for the fit, or assert the response improves both misses. A failed gate does not identify a force or prove numerical
instability, insufficient fuel or nonexistence of a solution.

Only an admitted and independently checked response may start one pinned,
centered padded TRF/exact solve following [ADR0402](0402-run-one-continuous-centered-shooting-solve.md):
T2 for residuals, seven physical-chart controls including the unwrapped
arrival phase offset, the same six residual scales and the analytic phase
column, same declared SciPy settings, fresh actual-offset central native
columns and new coupled-domain guards. Keep the source dimensionless spans
and epoch-margin policy as operands; derive eligible probes and actual
physical offsets anew, and refuse a collapsed stencil. The solver starts
from the transferred seed, not from the fuel probe; log any legitimate solver startup
adjustment separately. Use one canonical phase for position and velocity
at arrival; keep the original fixed-point residual separate. Native calls
always carry state, time and mass across all three arcs with no reset.
Stop on true solver termination, observed nominal closure under the declared
callback/return contract, first process/guard failure, or interruption.
Retain the genuine returned observation; do not promote a best probe or
restart the solver. If returned T2 misses, report that miss without a
confirmation run. If it closes, require a fresh exact T2 replay and then
one fresh T3 at the identical command and target phase. Enforce unchanged
inclusive 1,000 m / 0.01 m/s closure on both profiles and inclusive
10 m / 0.0001 m/s / 1e-6 kg agreement at all four coepoch boundaries.

### Scope and admission

The scientific scope is one four-observation response check, zero or one
centered solver invocation, and at most two conditional confirmation
evaluations. There is no automatic mass grid, retry or new research quota
on the solver; use the pinned continuous API/platform ceilings, with
actual attempts, arcs, calls, elapsed times, outputs and resource use
accounted. Fresh execution admission must check the frozen checkout,
exact sources/inputs/kernels, local resources and exclusive output paths.
Keep all existing event/physics/production limits. No paid compute or
automation. The present user choice authorizes only this design;
E31.3 needs a completed and pushed qualification and explicit execution
authority for the new scenario. Previous grants for E29 do not transfer.

## Consequences and revisit conditions

| Audited result | Next decision |
| --- | --- |
| Valid but unresolved prefit response | Stop before the optimizer. Consider one fixed-entry powered segment with a restart control only if it can distinguish the measured discrepancy. Do not choose an interpolated checkpoint from E29. |
| Valid fit without target closure | Retain the miss and active bounds. No claim about global feasibility, required dry mass or geometric impossibility. No automatic 400 kg trial or E32. |
| Nominal closure without exact repeat or agreement | Preserve the candidate and first failure as numerical evidence only. No confirmed arrival or mass continuation. |
| Both closure checks and agreement pass | A numerical branch seed at 450 kg. Consider independent E35 physical verification before a separate return toward 500 kg. |
| Input, resource, process or audit failure | Retain the first refusal or partial receipt; withhold scientific verdict. No automatic repeat. |

Write terminal closure, repeatability, profile agreement, mass/events,
process integrity and independent audit as separate fields with explicit
not-assessed states. Never certify the unchanged 500 kg problem, original
fixed-point F0, continuous safety or M3/task 3.9 through this variant.

## Evidence and verification

E31.1 verifies archived identities, the pure chart round trip, unchanged
thresholds and scope, links, diff and strict OpenSpec. There is no executable
scenario, new propagation, SPICE query, optimizer, test run or new evidence
result. E31.2 must qualify the actual cold path and independent saved-only
checker on injected arithmetic, oracle and failure cases, do saved-input
static admission, and pass the frozen required portable/live tests, Ruff and
strict OpenSpec before publishing qualification. No retained E31 use during
qualification. CI for this design commit is skipped because it loads SPICE.

## E31.2 software qualification

The maintained entry is `python -m space_nav.research_e31`. Its cold
`check` authenticates the saved seed and independently pinned scenario
roles before science imports. The input and geometry receipts bind the
new maximum burn time, exact lifted seed and fuel-only probe. The
`exercise` route injects artificial evaluator data at the same run
boundary; `audit` independently reads the resulting saved hash chain.
The retained entry requires explicit authority, a fresh output directory,
a clean pushed `dev`, and the committed qualification, runtime and source
pins before preparing the native evaluator.

The test oracle covers successful and unresolved response, profile and
epoch refusal, a genuine centered SciPy solve on artificial dynamics,
miss without confirmation, exact T2 replay, T3 agreement, first failure and
independent artifact tamper refusal. Actual saved inputs passed static
admission with the original four angle and two burn words unchanged.
The probe fraction is `0x1.efd042adebab9p-1`; its mapped additional
propellant is approximately 1 kg.

[Qualification](experiments/0421-e31-450-kg-qualification.json)
and its [evidence capsule](experiments/0421-e31-450-kg-qualification-evidence.zip) record the
tested source inventory based on `91f280e`: 32 focused tests,
10696 portable passes / 42
historical skips, 508 live passes, unchanged checkout in
both required lanes, Ruff and strict OpenSpec. The first live attempt
retained 507 passes and a 330-second Streamlit test harness timeout before
the injected provenance failure. One complete retry ran with macOS idle
sleep inhibited; code, test selection and all timeout settings remained
unchanged. Both live attempts are retained. SPICE and integration were
used only by the required live regression lane. No E31.3 propagation,
fit, closure or safety claim. The user-enabled qualification heartbeat
ends at the separate retained-execution decision.
