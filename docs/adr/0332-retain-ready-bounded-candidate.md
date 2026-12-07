# 0332 — Retain one ready bounded offline candidate

Date: 2026-12-07 (Europe/Samara)
Decision status: accepted as offline diagnostic evidence only
Implementation: E17.11 consumed once; qualified sources unchanged
Verification: one producer ready; one independent diagnostics-only audit PASS
Scope / milestone: M3 candidate research; no physical trajectory or public API change
Base revision: `521b727d0e77842b69064026d020aad303f06647`, clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-construct-an-exactly-bounded-candidate-without-relaxed-acceptance), [design](../../openspec/changes/refine-physical-trajectory/design.md#exactly-bounded-candidate-construction-2026-12-07), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed grants stay immutable

## Context and constraints

The user explicitly authorizes one E17.11 run on saved data, independent diagnostic
audit, documentation and commit/push, without SPICE or integration. The committed
[ADR0331](0331-qualify-strict-bound-candidate.md) implementation supplies all 29
Python sources and two metadata files unchanged. Its complete 147-method
manufactured qualification is reused by identity, not repeated. The three fixed
raw inputs come from the authenticated ADR0324 archive and match the qualified
hashes. The new user decision, admission, grant claim and destination are distinct
from consumed E17.8; no old proposal is repaired or reused as a new return.

Clean dev/actual origin, interpreter/runtime, exact source/input/policy identities,
fresh grant/destination and independent prelaunch review pass. Both children use
the unchanged original 60 s guard, import blocker and fixed argv. No physical
resource preflight or native import is needed for this offline path.

## Observations

| Stage | Guard wall time | Completed parent observation | Outcome |
| --- | ---: | ---: | --- |
| One producer | 0.623393166 s | 0.657419250 s | exit0; ready |
| One independent diagnostics audit | 0.069019875 s | 0.101757709 s | exit0; verified-diagnostics-only |

Exactly one solver dispatch and return are captured. Raw normalized coordinate
z[3] is -1.0000000000000002, word bff0000000000001, and remains classified below
its stored lower bound. The separate feasibility vector copies the exact -1.0
bound at that coordinate; its six actions contain lower-bound only at axis3 and
unchanged elsewhere. All coordinates are dimensionless. The independent integer-
neighbor/Fraction audit verifies the emitted evidence without rewriting raw data.
It also verifies the available model, actual arguments, typed raw return and raw
input/source bindings. The original BVLS/exact/tol1e-10/max_iter100 is unchanged;
success=True/status2/nit5 are returned metadata, not an optimality certificate.

The producer completes its rounded command/domain/envelope/distinctness and
prediction checks and reports ready. Its local-model predicted reduction is
9846780.435174944714715181884347536643619690066288011910 in the unchanged scaled
cost. This is a producer prediction, not independently admitted command evidence
or measured trajectory progress. Diagnostic mode deliberately does not validate
new candidate mapping/prediction admission. All ready/proposal_admissible/
native_authorized/scientific/physical/safety flags of the diagnostic receipt and
episode remain false. No proposal-mode audit or physical trial is performed.

## Options considered, decision and rationale

Retain this ready producer result and verified diagnostic evidence within the
approved scope. Do not retry, change the solver/model/box, weaken tolerances,
perform proposal/result-mode admission, or dispatch a physical trial. Those are
separate work. The boundary obstacle is resolved for this single recorded return;
that observation does not establish a general solver error bound or useful
physical commands. The .001/.25/1000 m/.01 m/s criteria remain unchanged.

## Evidence and verification

[Result summary](experiments/0332-offline-bounded-diagnostic-result.json) and
[immutable sources, inputs, admission, full logs/receipts and independent reviews](experiments/0332-offline-bounded-diagnostic-evidence.zip)
retain exact source/runtime/context/authority/argv identities, raw producer/audit
output, exclusive grant claim, returned/stored results and postcheck. Both children
exit0 without timeout or observed operational error; their groups are observed
absent. All 29 source/two metadata/three raw input identities remain unchanged.
Independent saved-only review performs no new solver/auditor/candidate arithmetic.
The original guard records only its first OS error; absence of every later OS
error or durability across interruption/storage loss is not established.

Initial read-only process observation was unavailable inside the sandbox; the
authorized elevated read-only check subsequently found no pending scientific/test
work. This occurred before scientific dispatch; it was not a solve retry. The
administrative launcher/postcheck pass Ruff. [Documentation verification](experiments/0332-doc-verification.json)
covers archive CRC/pins, links/anchors, protected history, legacy file, diff and
strict OpenSpec. Public runtime/tests/CI/dependencies remain unchanged; full
portable/live tests and the unchanged manufactured suite are not rerun here.

## Consequences and revisit conditions

E17.11 is consumed once and answers whether this fixed-input producer can emit a
ready bounded candidate. It can in this recorded run. This does not establish an
independently admissible command pair, actual improvement, target closure, 99%
success probability, physical accuracy, M3/mission completion or safety. SPICE,
physical-resource reads, native dispatch and propagation remain zero.

Automation ariadna-m3 stays PAUSED. Before any physical continuation, separately
scope independent proposal-mode admission of these exact saved candidate and
prediction fields, then decide any actual trial and its authority. No such new
run is authorized here. Existing future 3-objective/9-arc/shared-120 s/external-
180 s/result-audit-60 s limits remain intact; no second candidate or retry follows.
