# 0324 — Retain the single bounded proposal refusal

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted as negative research evidence; no scientific repair adopted
Implementation: qualified ADR0323 sources unchanged; no production change
Verification: one proposal refused, one independent non-ready rejection; no model/physical-result audit PASS
Scope / milestone: E17.3 bounded attempt; M3/F18 and mission goal remain open
Base revision: `9a4b83ec54f3262a6776a54f45270ace606f6230`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-bounded-command-proposal-after-the-h16-diagnosis), [design](../../openspec/changes/refine-physical-trajectory/design.md#one-bounded-command-trial-after-h16-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed attempts remain immutable

## Context and constraints

The user explicitly authorizes one E17.3 after inputs/resources/limits checks,
independent proposal/result audits, ADR/OpenSpec, commit and push. The fixed
[ADR0322](0322-design-one-bounded-command-trial.md) recipe and
[ADR0323](0323-qualify-bounded-command-trial.md) qualification permit one saved
BVLS solve/check, and only a valid distinct predicted-improving proposal may
proceed to the three-row physical trial. No retry, clipping, second candidate,
backtracking, changed physics, scales, bounds or scientific tolerance is allowed.
Original SI/SSB/J2000/TDB conventions and1000m/.01m/s closure remain unchanged.

## Admission and observations

Authenticate the42-member ADR0323 ZIP,22qualified Python sources plus separately
pinned retained-provenance.json,52manufactured checks and independent receipts.
All three raw0306/0316/0321 inputs match their preregistered SHA256 values.
The44physical-source files, exact scenario/reference, Python3.12.14 and pinned
Conda records/versions,13kernel files and two harmonic files match. Process
preflight found no matching competing pinned-Python/test command; disk free
was63,635,103,744B.
AST checks retain3objective/9arc/120s/180s/audit60s and separate preparation60s.
No scientific source, input, resource, profile, dependency or mission gate changed.

| Retained stage | Guard wall time | Observer wall time | Actual outcome |
| --- | ---: | ---: | --- |
| One proposal | 0.806182583s | 0.826594542s | exit1; no-proposal |
| One independent refusal audit | 0.047944375s | 0.048151917s | exit1; failed/non-ready packet rejected |
| Native trial / physical-result audit | Not run | Not run | no candidate admitted |

The exact producer first error is `ValueError: solver output outside declared box`.
The retained qualified source reaches this check after its single BVLS call and
finite-vector conversion, before constructing candidate parameters/controls,
actual displacement or prediction. The earlier success boolean check passed;
later status/iteration checks were not reached. This is not independently
certified solver convergence or an admissible command pair.

The failure packet retains no returned z, B/scales/bounds or solver metadata.
Consequently the saved evidence cannot identify the offending coordinate,
direction or magnitude, distinguish a rounding excursion from another cause,
independently verify the unsaved numeric violation, or assess model usefulness.
No new diagnostic reconstruction or solve was performed to fill that gap.

The unchanged independent auditor was invoked once on the saved refusal under
its60s guard. Its first ready/null-error predicate rejected the packet before
model reconstruction, prediction or candidate arithmetic, with the exact error
`ValueError: ready proposal without first error required`. This confirms
non-admission only. It is not a passed arithmetic model audit or an independent
measurement of the missing bound violation. The failed audit packet has no
embedded raw-proposal pin; command/guard/provenance and explicit external SHA
bindings retain its identity without inventing a successful audit receipt.
Both original child exit1/CalledProcessError receipts remain intact, without
being relabeled as timeouts or successful proposal checks.

## Options considered and decision

Retain the no-proposal outcome and stop, as preregistered. Do not retry with a
larger envelope, clip z, relax an exact bound or silently change the solver.
Running native work or a physical-result audit without an admitted candidate
would bypass the contract and produce no valid three-row result.

The normal successful-only launcher's proposal-audit role was not used after
the preparation failure. A recorded one-use observer called the identical
qualified independent audit through the unchanged60s saved guard to confirm
rejection. It performs no alternative model/solve/native action. Observer logs,
source identities, raw failure packets and expected-error interpretation are
retained. OS cleanup ownership was preserved; no timeout or late return occurred.

A future separately scoped observability repair could retain the solver vector,
actual lower/upper bounds, model and complete solver return even when admission
fails. It needs manufactured refusal-path qualification before a newly approved
scientific run. This record neither implements that repair nor authorizes another
solve, diagnosis campaign, changed bound policy or next candidate.

## Evidence and verification

[Result summary](experiments/0324-bounded-command-trial-result.json) and
[immutable inputs/sources, full logs, receipts and independent reviews](experiments/0324-bounded-command-trial-evidence.zip)
retain the initial admission, consumed proposal, independent rejection and postcheck.
Postcheck confirms unchanged23source/policy pins,3inputs,44physical sources and
all15physical resources. No remaining matching pinned-Python processes were
recorded; proposal wrapper/child groups and the refusal-audit child group were
recorded absent after return. Native admission,
episode, native receipt and result-audit output are absent:0native objectives,
0attempted/completed arcs,0SPICE queries and0propagations. No second solve,
real response/trajectory reconstruction or full pytest/earlier experiment rerun.

Independent saved-evidence/source interpretation verifies failure accounting and
its limitations. Controller formatting/binding repairs occurred before any solve;
original source/review,51style findings, cache-denial note, AST-equivalence and
final source review are retained. The final controllers add explicit retained-
admission context and raw-proposal/audit bindings, without scientific changes.
Applicable Ruff, links/anchors, archive CRC/member manifest/pins, protected history,
legacy file, diff and strict OpenSpec pass; see [documentation verification](experiments/0324-doc-verification.json).
Runtime/tests/CI/dependencies and earlier ADR/evidence/moon_to_mars.py are intact.

## Consequences and next boundary

E17.3's one permitted attempt is consumed and stopped at NO-PROPOSAL. No physical
progress, infeasibility, model accuracy, target closure, strict M3 or safety claim
follows. Do not repeat this consumed attempt by default. Preserve all inputs,
limits and evidence; choose a concrete diagnostic-retention design before any
new scientific authorization. Automation ariadna-m3 remains PAUSED. The mission
goal remains unmet and no admissible command pair has been obtained.
