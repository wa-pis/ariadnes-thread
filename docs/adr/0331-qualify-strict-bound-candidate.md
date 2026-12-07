# 0331 — Qualify exactly bounded candidate construction

Date: 2026-12-07 (Europe/Samara)
Decision status: accepted for manufactured qualification only
Implementation: E17.10 archived producer/auditor/trial/caller complete
Verification: 147 manufactured methods / nine groups PASS; no real-data run
Scope / milestone: M3 research candidate policy; public API/physics unchanged
Base revision: `300e4753d4939d8510b1c1d8d5def6102c7fdb52`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-construct-an-exactly-bounded-candidate-without-relaxed-acceptance), [design](../../openspec/changes/refine-physical-trajectory/design.md#exactly-bounded-candidate-construction-2026-12-07), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; implements ADR0330 without rewriting history

## Context and constraints

The user explicitly authorizes E17.10 under [ADR0330](0330-design-strict-bound-candidate.md)
on artificial data only, with no SPICE, integration or E17.11. The old v2 source
cohort is authenticated against ADR0328; its previous 85+25 methods cannot qualify
changed v3 semantics by identity. No retained real input payload is extracted,
projected, solved or numerically audited. ADR0329's refusal is not repaired here.

## Options considered, decision and rationale

Implement the accepted narrow policy in the existing archived research sources
and migrate every connected consumer. Keep the existing guard, import blocker,
model/settings/box, raw diagnostics-v1 and raw solver.z identity. Add no public
runtime feature, optimizer, dependency, retry framework or tolerance margin.
Reusing old qualification alone would miss changed semantics; changing the solver
or accepting arbitrary clipping would exceed the accepted design.

One separate feasibility record copies unchanged in-box words, or exact stored
endpoints only for immediate outward-neighbor words; an ineligible coordinate
refuses the whole vector. Identity/projected/refused/unavailable remain distinct.
Ready mapping uses emitted z, actual rounded parameters/controls/displacement and
strict existing prediction/domain/envelope/distinctness checks. Raw optimizer
metadata remains about its raw result. Complete finite immutable capture and
successful typed status/nit checks precede construction; therefore malformed
metadata is refused before outside-vector policy classification. Once an actual
failure occurs, its first_error remains primary and available evidence survives.

The independent auditor uses integer binary64-neighbor derivation and Fraction
membership, never the producer helper. Diagnostic mode keeps raw classifications
separate and performs no new-candidate/prediction admission arithmetic, even on a
ready packet; existing archived-model provenance validation remains. Proposal and
result modes additionally check emitted commands/prediction. Evidence passes
never supply native authorization. New proposal/audit/trial-v3 envelopes refuse
v2/mixed policy/source/word evidence; raw diagnostics remain v1.

The fresh contract binds 26 core sources. The three caller-side sources are
excluded from that nested map to avoid a contract/caller hash cycle; the final
qualification binds all 29 Python sources plus both metadata files. The old
archive is labelled baseline_archive_sha256, not proof of new qualification.
Unchanged guard, blocker and retained helpers retain their original identities.

## Evidence and verification

[Qualification result](experiments/0331-strict-bound-result.json) and
[immutable sources, full process logs and independent reviews](experiments/0331-strict-bound-evidence.zip)
retain the complete affected suite:

| Group | Methods |
| --- | ---: |
| Proposal/model regression | 16 |
| Trial mapping / injected collection | 11 |
| Injected native-boundary regression | 7 |
| Independent proposal/result regression | 20 |
| Raw diagnostics producer regression | 11 |
| Raw diagnostics auditor regression | 22 |
| Fixed-word construction / producer checks | 21 |
| Independently fabricated feasibility audit | 11 |
| Administrative caller / injected processes | 28 |
| **Total** | **147** |

Qualification-02 passes under the original 60 s parent guard in 7.932300124986796 s;
every child also passes its unchanged 60 s guard. All 29 sources and two metadata
pins remain frozen. Fabricated affine/rank-deficient inputs exercise the actual
pinned SciPy solve; fake returns cover boundary behavior, not a claimed solver
error bound. Fixed IEEE words and separate rational/bit oracles cover both bounds,
multiple axes/atomic refusal, zero signs/opposite-zero mismatch, subnormals,
exponent transitions and finite extremes. Existing chart/mass/coast/duplicate,
exact .001/.25/progress, replay/result and process/error/cleanup checks remain.
Genuine rounded-envelope and non-improving projection failures retain refusal.
All native behavior is injected, and the blocker denies space_nav/tudatpy/spiceypy.

Qualification-01 is preserved as failed: seven subtest failures in three partial
capture cases copied a ready packet's candidate/prediction while claiming
unavailable construction. The auditor correctly refused. Only those fabricated
packets were corrected; no acceptance gate was weakened. Refreshed source/contract
pins justified one complete final cohort. Independent source, repair and saved
reviews found no remaining blocker; successful final tests were not repeated.

Applicable Ruff (`src`, `tests`, archived cohort), archive CRC/pins and
[documentation verification](experiments/0331-doc-verification.json) cover source
identities, local links/anchors, protected history, legacy file, diff and strict
OpenSpec. Public runtime/tests/CI/dependencies remain unchanged; full portable/live
make test is not rerun under this explicitly artificial/no-SPICE scope.

## Consequences and revisit conditions

This qualifies a candidate-construction and evidence path on manufactured data;
it proves no actual admissible command pair, BVLS optimality, physical accuracy,
99% success probability, target/mission/M3 closure or safety. A projected vector
can still fail actual rounded command/progress checks. All original .001/.25/
1000m/.01m/s and future 3-objective/9-arc/shared-120 s/external-180 s/audit-60 s gates remain.

Automation ariadna-m3 stays PAUSED. E17.11 remains unrun and requires a separate
explicit choice after this qualified stage is committed/pushed: at most one new
fixed-input offline producer plus diagnostics-only audit, original 60 s each and
zero native/physical continuation even ready. No old grant, packet repair, second
candidate, SPICE/resource read or integration follows from this qualification.
