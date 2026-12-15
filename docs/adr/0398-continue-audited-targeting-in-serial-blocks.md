# 0398 — Continue audited targeting in serial blocks

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted within renewed fixed-problem compute authority
Implementation / verification: implemented and qualified; qualified commit/push precedes retained campaign; E29.19 pending
Scope / milestone: M3; reusable epoch-span research continuation
Base revision: `49f6d8eb21ff51faaee79b0bad1a0a0470f5ad9d`
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [design](../../openspec/changes/refine-physical-trajectory/design.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes: prospectively separates the ADR0396 working seed from its immutable empirical anchor; existing methods and evidence remain unchanged

## Context and options

[ADR0397](0397-retain-first-epoch-span-targeting-return.md) retains a complete,
clean, independently audited return:226 evaluations/678 arcs,18 objectives/17
Jacobians, genuine objective210 and exact repeat223. The miss is
7806659.1418765085m/23.456978047718575m/s; mass500.0022159826649kg.
SciPy status0/successfalse records the18-objective cap, not convergence or
stagnation. Both miss norms improved across the block relative to its first
fresh-phase objective. The last step regressed position and improved velocity;
both existing strict progress flags remain false. Nominal closure is false;
tighter confirmation was not attempted.

[ADR0388](0388-renew-calculation-without-a-global-compute-cap.md) authorizes
continued fixed-problem local computation without a global compute cap.
Replaying the incoming0391 seed would discard the new return. Raising one block's
caps could avoid a future solver reset, but needs prospective sizing and complete
qualification. Choose reusable serial blocks with the existing qualified caps
first; preserve each consumed block and stop on evidence requiring diagnosis.

## Decision

### Keep the anchor separate from the latest seed

Keep original inputs/h/u16, physical bounds,44 physical sources,15 resources,
four Conda records, vehicle, epochs, forces, goal, residual scales, numerical
policy, profiles and every scientific gate unchanged. Keep method
`native-trf-lsmr-epoch-span-v1`; existing requests remain compatible.

Existing `restart` and `locality_evidence` retain the immutable0391 genuine125
and0393 empirical-anchor meanings. Add an optional hash-bound `continuation`
record with `path`/`sha256` selecting the newest eligible genuine return/repeat.
Its separate versioned provenance binds parent request/bundle/result/audit,
objective/repeat/native-observation identities, delivered phase and direct-parent
lineage. Absence preserves current seed selection and legacy arithmetic.

Read the actual0397 closed schema
`ariadna-e29-epoch-span-fit-closed-evidence-v1` directly, including
`episode/request.json`, `episode/bundle.json`,
`episode/episode/orbit-result.json`, `episode/episode/orbit-audit.json`, owner,
frozen-before/after, process, claim and source evidence. Do not assume the old
`saved-audit/bundle.json` role or add a per-block repackager. A bounded explicit
role map and fresh saved-only audit authenticate the newest block before factory
dispatch; archived source is never executed. Distinguish the historical qualified
runtime from the current qualified reader, while pinning both and preserving all
physical source/resource joins. Partial or failed blocks are not working seeds.

Each block replays the exact source state/mass and F0 identity, initializes a
fresh phase, and builds fresh TRF/Jacobians. Retain the source delivered phase
separately from the new initialized phase. Do not restore nonexistent SciPy
internal state, reuse stale Jacobians, clip a seed or adopt a probe.

The first objective uses the unchanged pinned TRF initial strict-feasibility
preparation (rtol1e-10). Independently reconstruct its binary64 operations and
authenticate the actual first objective against those words. Preserve the exact
saved seed-first replay separately; when TRF adjusts its initial point, its new
observation has its own state/mass. Record the expected first words and whether
they differ. This makes existing solver startup explicit; it does not clip the
admitted seed or change the solver recipe, physical bounds or acceptance gates.

### Admit research continuation without changing acceptance

A complete successful native/parent/owner episode, timely independent audit,
frozen sources/resources, genuine completed nonprobe returned objective and exact
nominal returned-repeat are mandatory. The six returned control words must differ
from that block's incoming seed and remain strictly inside the same numerical
box. Require a genuine18-objective solver-limit return: SciPy status0 and
successfalse are valid source status here, not optimizer convergence.

Define a separate **research-continuation** decision using strict positive exact
weighted joint cost reduction from that block's first completed fresh-phase
objective to its genuine returned-repeat. For each endpoint, reconstruct the
original S-normalized binary64 residual component words at its common canonical
phase and compute `C = 1/2 * sum(Fraction(component)**2)` independently. Bind both
row/phase identities, exact costs and reduction; do not use rounded miss norms,
optimizer.cost or forecasts. Equal/increased cost, missing operands or substituted
phases refuse continuation.

Preserve all old joint/command progress flags and thresholds literally, including
false. This research-only merit permits least-squares tradeoffs; it does not
satisfy or bypass strict local model-adoption progress, target closure, precision,
physical accuracy or mission safety.0397's improvement in both global miss norms
is an additional observation, not a relabeling of its false last-step flags.

### Use one reusable serial campaign and explicit stop branches

Keep18 objectives/239 attempted evaluations/717 arcs with four confirmation
reserves per block, original120s preparation,1200s collection,1320s native,
60s saved audit,1500s inclusive scientific owner episode and existing byte/log
limits. Capsule compression/readback and campaign-manifest publication follow
owner completion and are outside that scientific-episode clock; the bounded
archive byte envelope is unchanged. These are checkpoint envelopes, not a
global compute or block-count cap. Close and audit
each block before starting its successor; append bounded direct-parent hashes to
one campaign manifest without recursively copying all ancestors into each block.
Use one maintained entry/producer/separate checker and reusable campaign owner,
not a new wrapper or decision ADR for every operational block.

At nominal closure stop fitting. The existing producer executes its conditional
same-command/same-phase tighter branch at most once inside that block and its
reserved confirmations. The owner consumes that saved outcome, including all
four10m/0.0001m/s/1e-6kg comparisons; it never launches another confirmation replay.
Failed agreement stays failed and requires same-candidate integration-precision
qualification. Confirmed numerical closure does not complete M3 or establish
physical accuracy/safety.

On xtol/ftol/gtol/stationarity, nondecreasing exact cost, unchanged controls,
physical-domain/mass/event/resource failure, partial work, timeout or audit failure,
preserve the consumed block and stop for diagnosis. Do not retry unchanged work
or fall back silently to an earlier preferred seed.

## Implementation and verification

E29.17 accepted the design before implementation. Its original independent
scope/method review,909 local-link targets, retained0397 facts/base-revision
joins, documentation-only diff and strict OpenSpec validation remain preserved.

E29.18 implementation and qualification are complete in the maintained entry,
producer, independent checker and reusable serial campaign owner. The
[qualification](experiments/0398-qualification.json) and [immutable evidence](experiments/0398-serial-continuation-qualification-evidence.zip) retain measured results,
exact sources, requests, cold direct-parent capsules, clocks and first failures.
The measured base revision is `1b2a59dfab6adf2c73d80efa1b66eac858d645e6`; implementation changes were
uncommitted during the frozen measurement, as recorded in the qualification.
Focused final groups passed58 producer,95 independent checker,30 cold CLI and6
campaign-unit checks. Required `make test` passed 10042 portable/42 existing archive skips/413 live
in 2521.547167s across 2225 frozen files; checkout identity stayed unchanged. Ruff
also passed.
The saved-retained static02 admission preceded full qualification:832 rounded
physical-domain guards passed, latest genuine210/repeat223 remained distinct
from the immutable0391/0393 anchor, and the expected first TRF point was unchanged.
It dispatched zero factories, native evaluations, optimizers or SPICE calls.

Earlier failing qualification attempts, including the first cold campaign and
producer/independent fixture failures, remain in the evidence with their original
logs and available source context beside corrected passing checks. No failed
process is promoted, and no consumed retained scientific episode was repeated.
The qualification archive contains 415 members/32789642 bytes,
SHA256 `68cfd425acc41d994bbbec1d26b41c8043449f48fdf0cefde7726bc83286a920`.

No new retained native targeting episode or campaign was executed in this stage;
the actual trajectory remains ADR0397. Historical ADR0393 profile disagreement
remains unresolved. Exact cost merit grants research continuation only; old false
progress flags and all closure/precision gates stay literal. A nominal root must
consume the producer's once-only same-block tighter closure and all four boundary
comparisons. Numerical closure does not establish physical accuracy, safety,
model adoption, M3 or task3.9 completion.

E29.18 is checked. A qualified commit/push and fresh source/resource admission
precede E29.19, which remains pending. Publication verification:915 local-link
targets/fragments, factual/source/archive joins, diff, Ruff and strict OpenSpec
validation PASS. Runtime tests were not repeated for these prose changes.
