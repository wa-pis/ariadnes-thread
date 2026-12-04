# 0317 — Separate response shape from numerical-profile sensitivity

Date: 2026-12-05 (Europe/Samara)
Decision status: saved conclusion accepted; numerical-profile experiment proposed
Implementation: E13 source/algebra review and proposed contract only
Verification: existing audited evidence and independent exact-draft review
Scope / milestone: M3 diagnostic design; reserved user decision before E14/E15
Base revision: `31c41c008bceaec0b318ddde7b118582cc384518`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-angular-response-and-numerical-profile-sensitivity), [design](../../openspec/changes/refine-physical-trajectory/design.md#angular-numerical-profile-proposal-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and saved conclusion

[ADR0316](0316-measure-fixed-angular-responses.md) already records symmetric
actual offsets at both H and H/4 and a nonzero centered-secant contrast.
For an exact quadratic residual component f(t)=a+b*t+c*t*t, the centered secant
[f(h)-f(-h)]/(2*h)=b is independent of h. Thus a common exact quadratic cannot
explain the stored observations exactly. Even curvature may describe part of
the one-sided bias, but it does not explain the recorded centered-span change.
This algebraic statement does not turn rounded stored states into exact physical
observations. Floating-point effects, higher-order dynamics and deterministic
integration effects remain possible; their magnitudes are not bounded here.
No new fit, interpolation residual, artificial test or physical call is needed
for this limited conclusion. A proposed quadratic worksheet is therefore dropped.

Connected source establishes a trigonometric elevation-to-TNW direction map,
fixed other chart coordinates/durations/burn boundaries for this axis1 question,
and a three-arc adaptive integrator with exact requested arc endpoints. It does
not establish that integration error causes the observed span dependence, nor
exclude nonlinear dynamics, shadows or guard-related nonsmoothness.

## Options considered

- Build another saved quadratic worksheet: reject for now; it quantifies a
  limitation already established without selecting a next action.
- Measure axis0 under the same profile: defer; that would diagnose another
  response, not separate axis1 response shape from numerical-profile effects.
- Restart or tune the optimizer: defer; local prediction remains unresolved.
- Compare the same six commands using the already defined tighter numerical
  profile bundle: propose as the smallest direct test of profile sensitivity. This is
  a reserved integration-setting choice and requires the user's decision.

## Proposed experiment and fixed inputs

The question is whether changing only the numerical integration profile changes
these finite responses and their H/H4 centered contrast. Neither profile is an
independent physical reference. Two-profile agreement does not prove convergence
or true derivative accuracy; disagreement reveals profile sensitivity without
identifying which profile is accurate or a unique error mechanism.

Freeze exact ADR0316 initial/target states, epochs, spacecraft, model,13kernels,
resource/source/runtime identities, six parameter/control/hex rows and their
order. Retain the nominal0316 observations as the comparison set; do not rerun
them. No change to force physics, trajectory parameters, bounds, solver settings
or1000m/0.01m/s mission closure is proposed. Only the diagnostic integration
profile bundle would differ; this cannot isolate the effect of tolerance alone.
The accepted nominal production/research setting is not
replaced by this proposal.

| Setting | Existing nominal | Existing tighter |
| --- | --- | --- |
| Coefficients | rkf_78 | rkdp_87 |
| Relative tolerance | 1e-11 | 1e-13 |
| Absolute position / velocity / mass | 1e-3m / 1e-6m/s / 1e-9kg | 1e-5m / 1e-8m/s / 1e-11kg |
| Burn initial / minimum / maximum step | 1 / 1e-6 / 30s | 0.25 / 1e-8 / 7.5s |
| Coast initial / minimum / maximum step | 300 / 1e-3 / 86400s | 75 / 1e-5 / 21600s |

Use the existing three-arc engine with the explicit tighter profile and fresh
native environment per row. Register each control normally; do not bypass the
paired-profile wrapper's ordering checks or falsify counters to obtain a
standalone tighter run. A minimal archived adapter may call the existing shared
`_compose_research_run(..., tighter=True, register_control=True)`, after artificial
qualification. Require fresh per-row0control/0attempted/0completed counters, then
exactly1control/3attempted/3completed; do not fabricate prior nominal work.
Independently bind each result profile and all three actual
integrator_settings_json entries to the complete proposed profile bundle.
No production source/dependency change or general framework is needed.

## Measurements, gates and budgets

Proposed E15 executes exactly the six fixed E12 rows once, under6objectives /
18 attempted arcs / shared120s physical / external180s, then one independent
saved audit under60s. The nominal episode took15.420748s physical; this is only
context, not a tighter-runtime estimate or guarantee. Retain these limits for
the proposed first attempt; stop at first invalid propagation, identity failure,
exhausted budget or failed same-profile repeat. No retry or budget reset.

First/last tighter baseline must replay each other under unchanged10m /
0.0001m/s /1e-6kg same-input, same-profile gates. Nominal-versus-tighter position
and velocity differences are the experiment's outputs, not same-profile replay
failures; requiring them to be zero or pass nominal replay would invalidate the
question. Keep independent mass/rocket ledger checks and strict above-dry-mass
invariants. Parameters, controls, environment, runtime and target words must match
nominal evidence; profile identity is the sole declared exception.

Report all six endpoint state/mass differences against the retained nominal
rows, signed one-sided/cross-baseline secants and affine-zero remainders for
both spans using actual binary64 u,v,q and the first tighter baseline only.
Report tighter-minus-nominal centered secants and the difference between each
profile's H/H4 contrasts, scaled and in SI-per-rad; optionally multiply only by
the already fixed signed p1 for m/m/s response units. Separate position/velocity
norms. Final baseline supplies drift only, with no averaging. No hybrid fit,
Richardson, new scale, derivative bound, solver recommendation or command
selection is produced. No physical-accuracy threshold is invented.

An independently written Decimal60 saved auditor must bind raw source/context/
profile words, state/mass/counter/time ledgers and exact actual offsets. Retain
scaled readback abs(actual-expected)<=1e-7+1e-12*abs(expected) before SI, with
separate dimensional quantities. Full logs/actual argv/first error/cleanup and
postrun pins are mandatory. Reuse qualified child guards, with no outer kill of
the cleanup owner; parent OS finalization is not preemptible.

## User decision and prerequisites

The standing instructions reserve changes to integration tolerances. Therefore
this proposal does not authorize E14 implementation or E15 execution. Pause
automation and ask whether to permit this diagnostic use of the existing tighter
profile on these same six commands, without changing the model or goal tolerances.

If approved, E14 minimally adapts and qualifies the existing worksheet/engine
seam and separate auditor on manufactured data: profile identity, baseline/drift,
constant profile offset versus parameter-dependent profile response, affine/
quadratic/cubic cases, exact offsets, words/units, invalid cross-profile replay
assumptions, mass/partial-count/first-error/time/cleanup refusal paths. Freeze
sources and inputs, review, Ruff/strict and commit/push before E15. Runtime/
tests/CI/dependency changes additionally require both make test lanes.

E15 additionally requires fresh exact archive/source/context/Conda/kernel/resource
admission and the approved profile contract. No nominal/E12 repeat, new axis,
scale, candidate, optimizer or other setting changes. If declined, preserve the
saved conclusion and obtain a different direction rather than silently testing
another numerical profile.

## Consequences and verification

A complete comparison reports finite profile effects even when large; it does
not qualify dynamics, establish the accurate profile, prove convergence, achieve
mission closure or certify99%/safety. F18 and strict M3 remain open.

Current E13 only authenticates saved/source facts, records the algebra and this
concrete proposal, and checks independent design review, links/protected history/
diff and strict OpenSpec. [Input pins](experiments/0317-profile-proposal-input-pins.json)
and [verification](experiments/0317-design-verification.json) retain checks.
No new diagnostic arithmetic, tests, scientific imports, resource rehash, SPICE,
propagation, physical objective or optimizer is executed. Earlier evidence and
moon_to_mars.py remain intact; portable/live pytest and successful E11/E12 are
not repeated.
