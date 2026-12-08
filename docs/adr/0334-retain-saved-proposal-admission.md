# 0334 — Retain admission of the saved E17.11 proposal

Date: 2026-12-08 (Europe/Samara)
Decision status: accepted
Implementation: E17.13 consumed once; qualified sources unchanged
Verification: independent proposal-mode audit and saved-evidence review PASS
Scope / milestone: M3 command research; no physical trajectory or public API change
Base revision: `f5cfc2358cf9da6ada100667027712cb7e8a8ee1`, initially clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-independently-admit-the-exact-saved-e1711-proposal-and-prediction), [design result](../../openspec/changes/refine-physical-trajectory/design.md#e1713-saved-proposal-admission-result-2026-12-08), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed permissions remain immutable

## Context and constraints

The user explicitly authorizes one E17.13 audit under
[ADR0333](0333-design-saved-proposal-admission.md), without SPICE or integration.
[ADR0332](0332-retain-ready-bounded-candidate.md) had retained a ready candidate
and diagnostics-only verification, leaving rounded-command and prediction
admission open. This stage evaluates that exact saved packet with the unchanged,
independently implemented proposal auditor. No new candidate is produced.

## Observations

One proposal-mode child exits0 with audit-v3 status
`passed-proposal-evidence-only`, precision60 and ready=true. Its first_error is
null and native_authorized=false. The original 60 s guard records
0.07486879199859686 s; completed parent observation including receipt/readback
checks is 0.07625841698609293 s. No timeout or operational error is observed;
stdout matches the raw saved audit, returned/stored guard receipts match, stderr
is empty and the owned process group is observed absent. No retry follows.

The independent auditor checks the raw/emitted bit policy, original model and
box, actual rounded parameters/controls/displacement, chart/envelope/coupling/
coast/mass/novelty predicates and the existing Decimal60 prediction/readback rules.
Its independently audited predicted reduction is
`9846780.435174944714715181884347536643619690066288011910`
in dimensionless scaled cost (half the sum of squared position/1000 m and
velocity/0.01 m/s residuals). This passes the unchanged strict >.001 prediction
gate. It is a local-model prediction, not a measured physical reduction.

The proposal SHA remains
`77d4e6c2efe458b5554a0c170290906b938be91b3260b72a50921b18ba018beb`;
the new raw audit SHA is
`7e40a32e6617daab12ccd91b8cf59b7294d6beb12c543a29c5fa24e5a74b3bcf`.
All 29 qualified Python sources, two metadata files, three raw inputs, the saved
proposal and historical diagnostic receipt are unchanged (36 fixed files).
The old diagnostic receipt is provenance only; it was not substituted for the
new proposal-mode audit. Metadata-only runtime preflight confirms pinned Conda
Python3.12.14/NumPy1.26.4/SciPy1.17.1 without importing scientific packages.

## Options considered, decision and rationale

Retain this successful proposal evidence and stop. A producer rerun, another
numerical audit, changed model/commands/tolerances or automatic physical trial is
unnecessary and outside this grant. The existing byte-identical auditor was
sufficient; no new adapter, solver or qualification campaign was introduced.
The .001/.25/1000 m/.01 m/s gates and future 3-objective/9-arc/120 s/180 s/audit-60 s
physical limits are unchanged. Physical agreement and closure remain untested.

## Evidence and verification

[Result summary](experiments/0334-saved-proposal-admission-result.json) and
[immutable inputs, sources, authority, launch, full logs/receipts and independent reviews](experiments/0334-saved-proposal-admission-evidence.zip)
retain exact archive/source/input/runtime/proposal identities, exclusive one-use
claim, default guard invocation, raw output, observation and postcheck.
Independent prelaunch review passes; independent saved-only review checks these
bindings and observations without repeating numerical audit or command/model/
prediction arithmetic. The import blocker and standard-library-only auditor path
are unchanged; no producer/solver/native/SPICE/integration call is dispatched.

ADR0331's 147-method manufactured qualification is reused by source identity.
No runtime or manufactured tests are rerun; public runtime/tests/CI/dependencies
are unchanged. Administrative launcher/postcheck Ruff and
[document verification](experiments/0334-doc-verification.json) cover source/evidence
pins, independent documentary review, links/anchors, protected history, legacy,
diff and strict OpenSpec. The original guard retains only its first recorded
process/guard error; this does not prove absence of all later OS errors, durability
under interruption/storage loss or hard real-time cleanup.

## Consequences and revisit conditions

This closes the missing independent evidence gate for one saved candidate and
its prediction under common archived inputs and model assumptions. It establishes
neither optimizer optimality nor actual trajectory improvement, physical accuracy,
Mars arrival, a 99% success probability, mission/M3 closure or safety.
No result-mode audit or physical trial is performed; no ready receipt is copied
into a live trial path. E17.13 permission is consumed once and automation stays
PAUSED. A physical comparison or changed candidate/method requires a separately
scoped decision; no additional execution is authorized by this result.
