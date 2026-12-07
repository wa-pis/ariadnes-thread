# 0333 — Design admission of the saved E17.11 proposal

Date: 2026-12-07 (Europe/Samara)
Decision status: accepted
Implementation: reuse the existing qualified proposal auditor; no implementation change
Verification: source and design review only; saved-proposal audit not run
Scope / milestone: M3 command research, E17.12 design only
Base revision: `9071b05ccb22e02ba6e02e4000f2d6b765294b8d`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-independently-admit-the-exact-saved-e1711-proposal-and-prediction), [design](../../openspec/changes/refine-physical-trajectory/design.md#saved-e1711-proposal-admission-2026-12-07), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed permissions remain immutable

## Context and constraints

[ADR0332](0332-retain-ready-bounded-candidate.md) retains one ready producer
proposal and a diagnostics-only audit. That audit checks the raw return and
feasibility construction, but does not independently admit rounded commands or
the prediction. A reported solver success and producer prediction do not fill
this gap. The present user request permits design, documentation and commit/push,
with no audit execution, SPICE or integration.

The question is narrow: does this exact saved candidate and its local-model
prediction satisfy the existing independent proposal evidence gates? The reference
is the separately implemented standard-library Decimal/Fraction/bit auditor and
the same archived measurements, not new ephemerides or a second physical model.
Its independence is from the producer's computation; common archived inputs and
assumptions remain. This is not a test of physical accuracy, optimizer optimality,
mission arrival or a 99% probability of success.

## Options considered

- Treat the diagnostics-only receipt or producer ready flag as admission: reject;
  neither checks the new rounded candidate and predicted reduction independently.
- Rerun the producer or add another adapter/auditor: reject for this scope; it
  creates another candidate or redundant implementation and qualification work.
- Run the existing qualified proposal-mode auditor once in a later explicitly
  authorized stage: select. Its source already implements the missing checks.

## Decision and rationale

### Fixed inputs and execution boundary

E17.12 records this contract without evaluating it. Reserve E17.13 for one later
explicitly authorized offline audit after this design is committed and pushed.
Reuse byte-identical ADR0331/0332 sources, interpreter and metadata; the unchanged
147-method manufactured qualification is reused by identity, not replayed.
[Source facts](experiments/0333-source-facts.json) pin all 29 sources, two metadata
files and the three original raw inputs. No model, command, box, mass, dates,
profile, policy, seed or scientific tolerance is a free variable in this check.

The immutable ADR0332 evidence archive is SHA256
`5b9afa506074bde7e5f3543e2fb36eea869d212e9a203e7952a009b88d849157`
(263371 bytes). Its `episode/proposal.json` is fixed at
`77d4e6c2efe458b5554a0c170290906b938be91b3260b72a50921b18ba018beb`;
the historical `episode/diagnostics.json` receipt is
`6f34d5ae6a41eaa2de77fd1f5d552163703a5f13fdccd1b274092226c4ceebac`.
Authenticate the archive and these raw identities before a future dispatch.
The old diagnostic receipt is provenance only and is not an auditor argument.
The proposal CLI hashes its input but does not enforce this particular proposal
SHA itself; the surrounding preflight and saved-result review must enforce it.
Do not substitute a regenerated, reserialized, repaired or reprojected proposal.

After fresh user authorization, use a fresh exclusive output directory separate
from any trial's live paths. Recheck clean dev/pushed revision, no pending work,
all frozen source/input/runtime identities, fixed argv and writable fresh output
before dispatch. Refuse on mismatch before numerical work. Use the pinned Conda
Python with `-I -B`, unchanged `run_saved.py` guard and unchanged
`qualification_bootstrap.py` import blocker. The only numerical child is:

```text
PYTHON -I -B qualification_bootstrap.py audit_trial.py proposal   prior.json nominal.json sixteenth.json proposal.json NEW_AUDIT_OUTPUT.json
```

Run from the authenticated workbook containing the pinned helper and metadata.
Do not invoke `diagnostic_run.py` (it would produce again), `proposal.py`, SciPy,
`trial.py`, `probe.py`, `watch.py`, result mode, SPICE or integration. The blocker
rejects mission/native package imports; it is not an operating-system sandbox.
No physical-resource or kernel preflight is required or permitted in this scope.

### Independent predicates and unchanged tolerances

The existing auditor must validate v3 schema/policy/source/input bindings, complete
finite successful captured return and actual solve arguments, raw-versus-emitted
identity and adjacent-neighbor policy with its independent bit/rational oracle.
It reconstructs the frozen model from the archived rows, verifies scaled residual
units (position/1000 m; velocity/0.01 m/s), and checks model/box/word declarations.
It checks the actual binary64 mapping from emitted z to parameters, controls and
actual rounded displacement; a nonzero step, exact closed chart and envelope,
positive coupled burn durations, positive coast, terminal mass strictly above dry
mass, and distinct parameter and control words against every archived trial are
all required. Preserve exact-word checks; no new projection or acceptance epsilon.

For the stored binary64 B, stored baseline residual and actual rounded displacement,
independently recompute the predicted scaled residual and cost reduction using
Decimal precision 60. The retained auditor's reconstruction/vector readback bound
is `1e-7 + 1e-12 * abs(expected)`; numeric cost readback uses absolute `.001`,
while the emitted decimal reduction string must equal the independent Decimal60
value exactly. These are existing readback rules, not tolerances for bound
membership or predicted improvement. Acceptance requires strict predicted
reduction `> .001` and matching producer readiness. Neither solver status nor the
raw solver cost proves improvement after projection. The `.25` agreement and
1000 m / 0.01 m/s physical closure gates remain unchanged and untested here.

### One audit, evidence and stopping rules

One future proposal-mode dispatch only, under the original external 60 s guard
and the auditor's internal 60 s check; these are overlapping limits, not two
successive allowances. Include finalization and returned/stored receipt comparison
in completed parent observation; elapsed >=60 s cannot pass. Preserve stdout,
stderr, exit status, first error, time, process/group cleanup observation, exact
argv/interpreter, all raw output bytes and hashes in a new immutable evidence set.
Verify pre/post source/input identities, raw output-file/stdout agreement, returned
versus stored guard receipt, available raw input/proposal/source bindings, and
independently review saved evidence without repeating numerical audit or solving.
The original guard retains only the first recorded process/guard error; it does
not prove absence of all later OS errors, storage-loss durability or hard
real-time cleanup.

| Outcome | Required evidence and action |
| --- | --- |
| Evidence pass | Exit0, audit-v3, mode proposal, status passed-proposal-evidence-only, precision60, first_error null, ready true, exact pins/readback and timely clean process observation; native_authorized and physical/scientific/safety claims false. Record candidate/prediction admission only. |
| Handled evidence refusal | Exit1 with failed proposal-mode packet, first error and available raw pins; retain the CLI traceback on stderr and the guard's CalledProcessError. Do not mistake this for diagnostics-only stderr behavior or suppress it. No admission. |
| Operational or indeterminate failure | Timeout, incomplete/missing/contradictory output, identity/version drift, failed write/cleanup, deadline or receipt mismatch: retain available evidence and the original error; no admission, retry, repair or fallback. |

A receipt passes only after source, process and independent saved-evidence review;
zero exit status alone is insufficient. A passing ready receipt still has
`native_authorized=false`. Do not copy it into a trial path or call `trial.run`,
which crosses a separate native admission boundary. No physical continuation is
authorized by this design or by a future evidence pass. Stop after the result and
its documentation; a failed check or need for another choice leaves automation
PAUSED and requires a separately scoped decision.

## Consequences and revisit conditions

This closes one missing evidence question without repeating a solve or adding a
qualification ladder. It can establish consistency of one candidate and one local
prediction under fixed assumptions, never actual trajectory improvement. If an
existing predicate rejects the saved packet, retain that result; any changed
formula, tolerance, source, input or new candidate requires a new scoped decision
and applicable qualification. Do not silently revise this contract to obtain PASS.

## Evidence and verification

Source-only inspection of the authenticated archive confirms the CLI, independent
helper, exact predicates, failure path and guard/native seams. No real input or
proposal payload was extracted, numerical code imported, test/audit/solver run,
model/prediction evaluated, SPICE queried, physical resource read or integration
performed. Runtime and manufactured tests are not rerun for this documentation
change. [Independent exact-draft review](experiments/0333-design-review.json) and
[documentation verification](experiments/0333-design-verification.json) record
source/draft pins, links/anchors, protected history, legacy file, diff and strict
OpenSpec. Only E17.12 is complete; E17.13 execution remains unstarted and requires
a separate explicit instruction. Automation remains PAUSED; M3 remains open.
