# 0362 — Qualify the maintained E22 sensitivity campaign

Date: 2026-12-11 (Europe/Samara)
Decision status: accepted; implements the existing ADR0361 contract
Implementation: complete for E22.2; E22.3 not executed
Verification: manufactured qualification and required regression lanes; see evidence
Scope / milestone: M3; diagnostic execution infrastructure, not model adoption
Base revision: `2304787f063b98388622c6223c6ee2b257735698`; measured implementation was uncommitted on dev, identified by SHA256 in the verification record
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-campaign-recipe), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-all-six-command-sensitivities-in-one-bounded-campaign)
Supersedes / Superseded by: none; [ADR0361](0361-consolidate-research-and-test-sensitivities.md) remains the scientific contract

## Context and constraints

The user requested the whole E22.2 implementation and actual cold-process
qualification, explicitly excluding E22.3. Earlier helper tests missed an isolated
import failure. Qualification must therefore exercise the real parser, worker,
files, process supervision and independent readback, replacing only the evaluator
and data seam. Existing required live regressions are allowed; a new E22 grid on
retained real data, SPICE campaign or mission propagation is not.

## Options considered

- Another archive-only adapter chain: rejected; it would repeat the maintenance
  and bootstrap problems identified by ADR0361.
- Change the historical watchdog in place: rejected during integration review,
  because it belongs to the retained 44-source physical identity.
- Four maintained modules, existing scientific propagation and a narrow adaptation
  of the existing process-group watchdog: selected. This preserves pinned old
  bytes while enforcing E22 phase deadlines and testing the actual entry.

## Decision and rationale

The private `python -I -B -m space_nav.research_sensitivity_cli` entry provides
`run`, `audit` and `prepare-retained`; it is not a new public `space-nav` command.
Native execution/preparation needs the explicit flag and remains reserved for
E22.3. Artificial qualification uses the same entry with a supplied factory file.

The pure core freezes all 24 rounded perturbations and both 26-row schedules
before evaluation. It checks exact command words, physical domains, unchanged
inputs, replay, mass and actual counters; partial failures stop without retry.
Signed forward/backward/central secants and span/profile/B contrasts preserve
SI and dimensionless reporting and exact-zero denominator semantics. The separate
stdlib-only auditor reconstructs arithmetic using exact rational operations and
Decimal60, without importing producer or native code.

The lazy adapter authenticates the closed retained capsule, all declared members,
original physical sources/resources/runtime and both existing numerical profiles.
It uses the existing three-arc composition and preserves actual counters in a
finally block. All retained nominal observations are eligible for explicit
historical match attribution; the adapter does not restrict history to one slice.
Its artificial tests exercise real pure candidate/boundary constructors and the
actual environment-inventory conversion. No real E22 input bundle was assembled.

The campaign clock is shared. Preparation is bounded by 120 s, collection by
1200 s from its original start, native parent finalization by 1320 s from campaign
start, audit by 60 s and the whole campaign by 1800 s. The external watcher can
terminate a blocked evaluator or its descendants even after stdout/stderr close.
Atomic publication prevents partially written phase markers. Limits may only be
shortened in tests. Post-return checks reject late output; OS cleanup itself is
not claimed preemptible.

Exclusive claims, immutable result files, append-only progress, untruncated logs,
hashes and original clocks preserve failures. Only a complete authenticated raw
artifact with successful worker completion can be recovered after later parent
record failure. Its process status stays false. Inconsistent or non-boolean
receipt classification, missing terminal records, corrupt input/state or exhausted
original clocks prevent recovery. Audit never calls the evaluator or renews the
campaign budget.

## Consequences and revisit conditions

This completes software qualification of the diagnostic path. It does not
establish derivative accuracy, adopt a new B/profile, accept a command pair,
close the terminal target or complete M3/task 3.9. Numerical models, old replay
limits, physical gates, dependencies, legacy model and historical evidence are
unchanged. Automation stays PAUSED.

E22.3 still requires its explicit execution instruction, fresh complete admission
and one independent saved-data analysis. A failed or partial scientific attempt
will remain consumed. Changes to physics, grid or scientific acceptance would
need a new decision; routine implementation fixes within this contract do not.

## Evidence and verification

[Verification record](experiments/0362-qualification.json) pins measured source
and test bytes, commands, outcomes, logs and protected historical identities.
[Targeted log](experiments/0362-targeted-tests.log) records **125 passed**.
[Regression log](experiments/0362-required-tests.log) records Ruff and the complete
portable lane (**8400 passed, 42 existing archive skips, 413 live tests deselected**).
Its subsequent live prefix has no terminal result and is not counted as passing.
The separate [completed live log](experiments/0362-live-tests.log) records the
required live lane (**413 passed**) on the identical frozen source. The first live process was no
longer present at handoff, so only that incomplete lane was repeated; the successful
portable lane was not rerun. [Interrupted first regression log](experiments/0362-interrupted-tests.log)
is retained separately: final review found a receipt-classification gap, so that
run was stopped before code changes and replaced by a complete run after repair.
It is not counted as a passing verification.

Coverage includes full 52/156 affine, zero and nonlinear cold chains; coupled
maps and asymmetric rounding; independent tamper checks; missing dependency;
invalid grid before factory import; partial second-arc counters; preparation,
physical, native and total hard deadlines; descendants/closed pipes; source and
signed-zero input identity; successful artifact-only recovery and rejection of
incomplete, late or falsely promoted recovery. Independent reviews also corrected
a missing historical-row slice, fixture shape gaps and first-error preservation.

Existing live regression tests are distinct from E22 scientific execution. Strict
OpenSpec, local links, diff and unchanged historical/legacy bytes are checked.
No E22.3, real saved-grid calculation, new optimizer or mission-safety claim.
