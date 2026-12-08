# 0339 — Qualify joint terminal progress on manufactured data

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted for manufactured qualification only
Implementation: E18.2 coherent v4 archived cohort complete
Verification: 170 manufactured methods / 12 groups PASS; no real-data run
Scope / milestone: M3; prospective E18 command-proposal experiment
Base revision: `fe424892a4e1ff94907cfda9e7fc00271ccaf607`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-seek-joint-terminal-progress-without-a-positionvelocity-trade-off), [recipe](../../openspec/changes/refine-physical-trajectory/design.md#joint-terminal-progress-after-e1715-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; implements ADR0338 and preserves E17 evidence

## Context and constraints

The user instructs implementation after [ADR0338](0338-design-joint-terminal-progress.md).
This stage uses manufactured inputs only. No saved real model/candidate/prediction
or audit is evaluated, no real input trace is staged, and no resources, SPICE or
physical propagation are used. Existing summary/review metadata supplies fixed
archive/member pins only. Public runtime, tests, CI, dependencies and legacy model
remain unchanged. The real E18.3 experiment remains reserved, automation PAUSED.

## Options considered, decision and rationale

Implement the accepted two-block constraint recipe across the existing research
sources and all affected consumers. A post-hoc filter on unchanged BVLS would not
supply a different generation method; retuning weights or enlarging the box would
change the frozen problem. Add no public API, package or optimization framework.

The producer makes one installed SLSQP call from zero with analytic objective and
two block-constraint Jacobians, finite frozen normalization, original bounds and
ftol1e-10/maxiter100. Typed diagnostics retain actual scalar fun, six-vector x/jac,
two multipliers, counts, status0, message and success through available failure.
Successful iteration counts must remain within the configured cap of 100 iterations. Existing
raw/emitted adjacent-boundary construction remains separate from acceptance.
Independent Decimal60 admission uses B times the final rounded actual displacement,
strict old total decrease and both predicted-block nonincrease checks. Solver
stopping tolerance supplies no acceptance margin or constraint repair.

Proposal/audit/trial envelopes are v4, raw diagnostics v2, model v1 unchanged;
old versions and capsules remain immutable. A fourth input is the exact ADR0337
archive: a stdlib authentication helper checks outer and result/audit/saved-review
member hashes before copying three command-word rows. The auditor independently
checks their metadata, context, words, mapped controls and parameter OR control
novelty. This archive is not opened by that reader during this qualification;
its parser checks fabricate every member and patch all pins. Original three
model input identities and all physics/scales/box/budgets remain unchanged.

The trial replays its first baseline and independently rechecks both reanchored
predicted blocks before candidate propagation. Actual regression does not abort
the last baseline or suppress one audit of a complete timely result. That audit
keeps weighted improvement, regression/trade_off, joint_target_progress =
improvement AND NOT trade_off, and target closure separate against both baselines.
Source/role/schema/caller guards migrate together. The qualification wrapper
enters the full affected suite, with no hash cycle: 30 core sources in the v2
contract, all 33 Python sources and two metadata files frozen by the final suite.

## Evidence and verification

[Qualification result](experiments/0339-joint-progress-result.json),
[immutable source, logs and independent reviews](experiments/0339-joint-progress-evidence.zip)
and [document verification](experiments/0339-document-verification.json) retain:

| Group | Methods |
| --- | ---: |
| Independent proposal/result regression | 21 |
| Administrative caller / injected processes | 28 |
| Raw diagnostics producer / auditor | 11 / 22 |
| Word construction / independent feasibility | 21 / 11 |
| New independent joint-policy oracles | 9 |
| New analytic constrained-proposal checks | 6 |
| Manufactured archive authentication | 5 |
| Proposal/model regression | 16 |
| Trial mapping / injected native boundary | 13 / 7 |
| **Total** | **170** |

One final source-frozen connected qualification passes under its unchanged 60 s
parent guard in 9.591900333995 s; all 12 child groups pass their existing 60 s guards.
All 33-source/two-metadata identity remains unchanged. The analytic toy independently
expands its polynomial and gradients and has a known constrained nonregressing
optimum distinct from the position-sacrificing weighted optimum; it exercises
actual installed SLSQP and final rounded commands. Separate Fraction/word oracles
cover exact equality, zero blocks, one representable worsening, first/last baseline
disagreement, measured aliases and forged admission flags. Injected physical
adapters cover full/partial counts, failure/warning retention, clocks and cleanup.
An import blocker denies actual mission/Tudat/SPICE packages; native-boundary
modules are fabricated. No successful final suite is repeated.

Source review found two seams before final dispatch: unknown solve-input fields
were accepted by the auditor, and the archive reader used mutable input WORK
instead of source-bound SOURCE_WORK. Exact argument keys and the source path are
fixed with forgery/path checks. The first manufactured mismatch observation is
retained in repair history; its exact pre-repair source preimage was not captured
and is explicitly not claimed. Final independent cross-source and saved-log/pin
reviews pass. The caller's sole post-review contract-SHA refresh is separately
verified as metadata-only before the full suite. The retained parent guard receipt
does not capture argv: the wrapper entry is a root tool-invocation transcription,
not an independently captured OS command-line receipt; this provenance limit is
explicit in the saved review.

Applicable Ruff covers public src/tests and the archived cohort; strict OpenSpec,
artifact/member/source identities, links/anchors, protected history, legacy file
and diff checks pass. No public runtime/tests/CI/dependency change occurs, so the
portable/live application suite is not rerun under ADR0338's artificial-only scope.

## Consequences and revisit conditions

This qualifies a constrained proposal and evidence path on manufactured data.
It does not prove a novel admissible real command pair exists, local-model validity,
SLSQP optimality/convergence, target closure, physical accuracy, M3 or safety.
Model constraints can still disagree with measured dynamics; refusal remains an
honest outcome without retry, retuned weights, enlarged box or changed tolerance.

E18.3 needs a later explicit execution instruction after this qualified commit/push:
one conditional producer60s/proposal-audit60s, only if admitted/novel one unchanged
three-objective/nine-arc/shared120s/external180s trial, then only a complete timely
result receives one result-audit60s. No new approval ladder lies between that
instruction's conditional substeps. No real execution or automation restart is
provided by this implementation stage; all historical evidence remains unchanged.
