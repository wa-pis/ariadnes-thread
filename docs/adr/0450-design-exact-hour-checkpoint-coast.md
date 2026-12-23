# 0450 — Construct exact coast endpoints with a fixed hour ladder

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted under standing in-scope continuation authorization.
- Implementation: E44.1 design verified; E44.2 implementation/qualification and E44.3 native measurement not started.
- Scope: E44, M3/task 3.9; fixed `d0004-t0001`, 2000/500 kg, original forces/kernels, TNW, commands, dates and scientific gates.
- Base revision: `c51cfc76d941f368ad1af9dab47bf68b609c5bdc` (clean, pushed).
- Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e44--construct-exact-native-coast-endpoints), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-construct-native-coast-endpoints-through-fixed-gated-checkpoints).
- Supersedes: none. Consumed E41/E42/E43 results and original refusals remain immutable.

## Context and constraints

[ADR0449](0449-retain-native-terminal-time-roundtrip.md) retains a
source-consistent terminal-step round trip: rounding a multihour scalar
step adds 2⁻⁴¹ s to the native day endpoint. Its equality gate still refuses.
The saved/internal rollback bridge is conditional; hidden C++ operands were
not directly observed. Repeating that recipe or accepting its shared float
label cannot repair the endpoint.

The falsifiable question is: **can a fixed hour-checkpoint coast reach the
original day endpoint through every unchanged native gate, with the same
case39 commands and T2/T3 words, and pass their numerical agreement gates?**
This is a numerical endpoint-construction method, not a new force model or
a claim of target closure. Restarting adaptive integration is a method change
and needs fresh qualification; unchanged settings do not imply an unchanged
adaptive trajectory. Native success is unknown.

The [design inventory](experiments/0450-exact-hour-coast-design.json) pins
source/API reviews, installed sources/binary, actual case39 trial, scientific
burn archive, commands, five epoch words, state/mass and force resources.
The actual trial is `0445/campaign/observations/case-00000039/pair/trial.json`;
`0449/run/base.json` also contains older seed/reference controls that SHALL
NOT substitute for it. No installed library, dependency, profile or gate changes.

## Options considered

- Relabel/snap/reset a native epoch, shift the target, accept float-label
  equality or interpolate: rejected; none proves state at the original epoch.
- Lower the T2 maximum step, use a different ABI or implement a new RK backend:
  broader changes to fixed settings/authority; not selected.
- Pass arbitrary native initial times: exposed templates support this, but
  it does not repair scalar terminal stepping; generic handoff broadening is
  unnecessary for constructor-representable checkpoints.
- Fixed exact-hour checkpoints and a final same-hour partial segment: selected.
  Existing simulator factories, exact gates and direct local-state return
  support a small optional path; source arithmetic has sufficient restricted
  domains and counterexamples that can be qualified before physical use.

## Decision and rationale

### Frozen schedule and source-level argument

Keep the original fresh departure burn. Its cutoff is native
`(272553, 0x1.69f8b76100000p+10)`. End the next 23 coast segments at exact
hours **272554 through 272576**, then one final partial segment at the
original day endpoint `(272576, 0x1.2dabd6ab00000p+11)`. Absolute scheduled
words are frozen in the inventory; every whole-hour absolute integer is
binary64-exact. No adaptive checkpoint search, retry or failed-state recovery.

The independent [arithmetic review](experiments/0450-design/endpoint-domain-proof.txt)
models the pinned 53-bit RN/even split-Time normalization, internal subtraction,
scalar projection, step construction and addition. Its sufficient domains are:

1. Target `(H+1,+0)`, actual predecessor `(H,p)`, with `p==0` or
   `binary64(1e-5) <= p < 3600`. For positive p, `d=RN(3600-p)` lies inside
   the hour. The error of d is at most half an ULP of 3600; `RN(p+d)=3600`
   including even-target ties, then normalization gives `(H+1,+0)`.
2. Final target `(272576,s)`, predecessor `(272576,p)`, `0<=p<=s`, where
   `s=0x1.2dabd6ab00000p+11` has an even significand. `d=RN(s-p)` stays in
   the same hour, and `RN(p+d)=s` including ties. Sterbenz gives an additional
   exact-subtraction subdomain `s/2<=p<=s`, but is not needed for this even s.

These are conditional source proofs, not empirical global guarantees.
The hour lemma fails for tiny positive p such as `2^-42`; a generic odd final
word also has counterexamples. A configured minimum step alone does not prove
an observed remainder bound. Retain the actual final adjacent keys/rows and
qualified copy/rollback bridge for each segment; after the original epoch
witness is sealed, verify predecessor ordering/period/domain. Missing or
inapplicable proof stops the method even if a projected label matches.
No original predicate, error priority, saving cadence or equality is replaced.

### Exact native and local-state handoff

Each prior endpoint must first pass the original constructor equality,
native-zero and projected-word gates. Only then pass the SAME scheduled
binary64 word to the next existing factory; require its actual first native
key to equal the previous actual key and independently pass original start
gates/component proofs. This restricted identity does not license projection
of an arbitrary native key. No `trajectory.py` native-Time interface is needed.

Keep the first logical coast's original constant inertial origin for all 24
segments **within that profile**. `_run_sampled_arc` already returns terminal
local Cartesian6 and mass: carry those exact seven words directly, including
signed zeros, to its next call. Do not recover local position by subtracting
SSB positions or reset it to zero. Use existing add-back solely for guards and
reported SSB values; first saved local7 and restored SSB7 must match inputs.
Coast mass must remain word-identical at every native row, not just endpoints.

Add one explicit optional install-once/reuse-origin path, default off. First
install `AriadnaResearchOrigin1`; later segments retain that logical binding,
original position triple, same bodies, constant ephemeris and SSB/J2000 frame.
Check provenance and exact original position3/zero-velocity3 readback before
reuse. Skip creation, assignment and `update_constant_state` on reuse; forbid
replacement/mutation/rebasing. Reinstalling the same name is not reuse. Native
wrapper identity, if relied on, requires controlled binding qualification;
Python `is` alone is not proof of native identity. Origins never enter the
physical acceleration-source inventory.

### One maintained campaign, with explicit admission

Extend `python -IB -m space_nav.research_native_epoch` with a mutually exclusive
`--checkpoint-ladder` selector and existing `saved`, `inventory`, `preflight`,
`run`, `audit` modes. This selector/schema is prospective, not implemented.
Reuse optional flight/helper paths, ordinary scientific guards and the
stdlib auditor; do not make a new ad-hoc launcher chain. E42/E43 modes and
unarmed default behavior stay unchanged. Fresh E44 authority must bind the
new source inventory, 25-segment scope, origin and handoff receipts; E43's
consumed authority is a prior oracle, not permission for new dispatch.

Execute only after E44.2 qualification is committed, pushed and independently
remote-verified, exact inputs are admitted, and resources/cancellation are
checked. Use one exclusive run claim and one separate cold audit claim:

1. Fresh T2 environment with original full mission span/setup order; one
   original burn. Require exact scientific prefix parity against retained
   E43 case39 before the first coast. Keep the same physical context/guards.
2. The 24 fixed coast segments, each using unchanged T2 settings. Validate
   exact gate, arithmetic domain, raw local7/origin custody and constant mass
   before any next dispatch. Retain raw native history, adjacent keys, all
   gate outcomes and first errors; never restart from a refused endpoint.
3. Only after complete T2, fresh independent T3 environment/burn and the SAME
   schedule with unchanged T3 words. T3 carries its OWN fresh state/mass/origin,
   never T2's. At cutoff and every coast endpoint require inclusive T2/T3
   **10 m / 0.0001 m/s / 1e-6 kg** agreement before its next dispatch.
4. Stop after the day endpoint or first guard/epoch/domain/custody/comparison/
   cancellation failure. No optimizer, long transit, reverse branch, arrival
   burn, resumed E41 or automatic retry. Audit saved data in one independent
   cold JSON process without TudatPy/SPICE/NumPy/SciPy imports.

A complete profile has one burn plus 24 coast segments = 25 simulator attempts;
two complete profiles imply 50. These are intrinsic recipe counts, not quotas.
Use the existing per-evaluation override 25 (already within its allowed 1..32),
one accounting evaluation per profile; do not reset counters between segments.
Preserve attempted versus returned calls, first errors/partials, actual wall,
CPU, RSS and disk. Query counts remain unknown absent genuine telemetry.
No artificial time/iteration/resource limit is introduced.

### Qualification before physical dispatch

E44.2 first authenticates actual retained epoch/command/source words and the
static constructor schedule without native imports. An independent Fraction
oracle must check both restricted domains, floor/normalization and ties,
including the rejected tiny-p/odd-target cases. Freeze controlled inputs before
native execution; no synthetic-only retained-domain admission.

Test the ACTUAL optional controller/helper/cold entry and auditor on artificial
full-size two-profile archives: exact local7 carry, all 24 native handoffs,
one origin installation/profile, reuse without mutation, signed-zero/row/
frame/source/phase/schedule tampering, duplicate/reordered/missing segments,
float aliases, gate/proof/refusal order, cancellation and publication failures.
Earlier failures must prevent later simulator calls and remain first errors.

Then controlled native Time challenges and a manufactured constant seven-state
ladder on the fixed schedule must verify original exact gates and actual
entry/helper dispatch, carry and readbacks. Use the already supported auxiliary
zero-ODE mass-state construction solely as a clearly nonphysical qualification
fixture, not the failed custom-state backend or a vehicle model. Include
in-domain boundaries/ties and expected outside-domain refusals; derive scopes
from frozen inputs. Retain all failed attempts, do not relax any gate.

Finally focused checks, frozen complete portable/live lanes, Ruff, strict
OpenSpec and independent reviews must pass. Freeze all nonignored files,
status and HEAD through full suites; logs outside the checkout. Publish a
fresh authority only after actual cold-path and controlled proofs pass.

## Consequences and revisit conditions

This can unblock the exact day endpoint without altering physics or T2/T3
words, while introducing 23 numerical coast restarts. It may change numerical
error and can fail a checkpoint/domain/profile comparison. Such a failure is
retained, not silently retried with another schedule. Revisit only with a
specific new source or numerical finding and a distinct prospective contract.
Even complete exactness and profile agreement do not establish absolute
physical accuracy, continuous safety, seam/orbit closure or M3/task 3.9.
The last accepted case30 seam remains 14,393,288,539.423601 m /
978.8658704760733 m/s. Case39 is a diagnostic input, not a new accepted fit.

## Evidence and verification

- [API/source review](experiments/0450-design/api-feasibility.txt) and
  [handoff/origin review](experiments/0450-design/local-handoff-origin.txt)
  independently support the restricted interface; selected installed/current
  source hashes were byte-verified. The arithmetic review includes proofs and
  explicit counterexamples, not new trajectory observations.
- The inventory pins the actual case39 trial and all 24 scheduled coast stops;
  its initial/reference controls are kept distinct. E44.1 performs only reads,
  byte hashes and static specification serialization; **zero native imports,
  SPICE, integration, optimization, runtime tests or retained scientific runs**.
- Documentation checks: JSON/digests, local links, unchanged runtime, diff and
  strict OpenSpec. E43's already successful full suites are not repeated.
  E44.2 qualification and E44.3 execution remain pending.
