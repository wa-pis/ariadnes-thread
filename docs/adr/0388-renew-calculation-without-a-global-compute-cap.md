# 0388 — Renew calculation without a global compute cap

Date: 2026-12-15 (Europe/Samara)
Decision status: accepted by explicit user instruction
Implementation: use the already-qualified entry first; no changed runtime recipe yet
Verification: current c951a00 qualification retained; fresh admission and actual results pending
Scope / milestone: M3; fixed Moon-to-Mars free-arrival-phase goal
Base revision: `c951a00f77dd29033d2ae1dc6a8dc3f58a89a463`, clean dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-run-one-qualified-free-arrival-phase-targeting-campaign)
Supersedes: the prospective no-continuation/global-compute-authority restriction only; preserves every earlier executed recipe, failure and scientific gate

## Context and constraints

The user explicitly requests actual calculation and says resources do not matter.
This renews execution and permits continued numerical effort without another
permission question about old resource limits. It does not change the vehicle,
epochs, candidate, forces, kernels, initial lunar state, bounds, orbit boundary,
1000m/0.01m/s target gates or independent verification requirements.
More runtime cannot establish exact physical truth or guarantee reachability.

## Options considered and decision

Do not delay the first useful physical result for a new unqualified unlimited
runner. Start a fresh identified episode through the already-qualified corrected
entry using its existing18-request/239-evaluation/717-arc/1500s block recipe.
These executable caps remain an observed block envelope, not the user's total
research budget or an automatic reason to stop the project. Preserve the prior
ADR0387 refusal unchanged. No optimizer or trajectory was executed by this record.

If the first block reaches an iteration/work/time limit, retain and inspect its
authentic returned/partial evidence, qualify any necessary longer-run or saved
continuation support, then continue under the present authorization. Record the
new executable recipe prospectively; never silently patch counters, reuse stale
Jacobians, reset clocks inside a block, choose an unauthenticated best probe,
overwrite a failure or weaken scientific gates. Resource accounting, durable
checkpoints and error reporting remain useful diagnostics. Native/data faults
require diagnosis and repair rather than blind repeated scientific calls.

## Consequences and revisit conditions

No global computational spending/time ceiling is imposed by the user. Work stays
local to the selected fixed problem and current environment; no paid external
service, dependency/vehicle/candidate/model change or later milestone is inferred.
Stop command fitting at confirmed goal closure and verify independent evidence,
nominal/tighter numerical agreement and the original physical/mass/event gates.
Stagnation or infeasibility evidence must be explained honestly; more iterations
are not a success criterion. Automation remains PAUSED because no schedule was
requested; continue the calculation in this active task.

## Evidence and verification

[ADR0387's repair qualification](experiments/0387-admission-repair-qualification.json)
records291targeted/9474portable/413live/Ruff/strict and frozen full checks.
Fresh source/input/resource/output/time admission is still required. Preserve
all new results and failures in distinct artifacts and record actual misses,
counts and costs; commit/push verified stages. Original E29.5/M3 remain incomplete.
