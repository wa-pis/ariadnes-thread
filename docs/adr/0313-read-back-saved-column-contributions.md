# 0313 — Read back the saved column contributions

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted under standing bounded research authority
Implementation: E9 completed once; no runtime adoption or new physical work
Verification: one independent Decimal60 saved audit PASS; cause/closure unproved
Scope / milestone: M3 saved-data attribution, not independent dynamics
Base revision: `189e459699f704bca62b29e50966e8e73d8cfa32`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-direct-physical-exploration-from-operational-qualification), [design](../../openspec/changes/refine-physical-trajectory/design.md#saved-column-attribution-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0311](0311-attribute-saved-prediction-by-column.md) freezes the operands and
arithmetic scope. [ADR0312](0312-qualify-saved-column-worksheet.md) qualified the
nine worksheet/auditor/check/helper sources. E9 can expose how the saved
prediction is assembled without another propagation or optimizer episode.
Physical model,13kernels, spacecraft, initial/target states/epochs and all
scientific/integration/solver/closure tolerances remain unchanged.

## Options considered

- Retune differences or rerun optimization immediately: defer; saved directional
  disagreement does not establish a replacement derivative or cause.
- Execute the qualified saved report once and the separate auditor once: selected;
  inspect the declared six-column prediction before buying new physical probes.

## Decision and rationale

Fresh CRC/manifest/raw-SHA, five named source pins, nine qualified source pins
and exact context checks pass. The real report and independent Decimal60 auditor
each execute exactly once through the unchanged qualified guard. Actual argv,
pinned Python3.12.14, -I/-B, full logs, receipts and post-run source/input hashes
are retained. The independent audit checks all6columns at2actual spans and
signed/scaled/SI terms and costs under the unchanged arithmetic predicate.

| Chart axis | Physical meaning | Actual h | Signed h/p | Scaled cost term at s=1 |
| --- | --- | ---: | ---: | ---: |
| 0 | first burn angle1, rad | -3.5680226462775355e-5 | 2.647527 | -4013109.902694 |
| 1 | first burn angle2, rad | 7.205356965456211e-5 | -4.597442 | -20720929.228141 |
| 2 | total burn fraction, dimensionless | 9.32936809381335e-5 | 396.304976 | -295883.724594 |
| 3 | second burn angle1, rad | -2.4929387583183527e-4 | 29971.600929 | -13.994752 |
| 4 | second burn angle2, rad | -2.7048562095399742e-5 | 184.419025 | -2194.090200 |
| 5 | first-burn share, dimensionless | 7.403336980660313e-5 | 115.818263 | -595574.896084 |

Table entries are rounded readbacks of the retained report, not replacement
inputs. p is saved88 minus81; h/p compares chart increments, not physical vector
norms. Every actual h/x0 is approximately1e-4 with the expected binary64 rounding.
The declared source path and actual denominator convention agree; this does not
establish derivative accuracy. Every finite-difference coordinate increment is
larger in magnitude than its coordinate of the proposed step. No ratio is
undefined in these particular six rows; manufactured zero/undefined cases remain
in the E8 qualification.

The first two angular columns dominate the predicted position/velocity vectors
and partly oppose each other. For s=1 their normalized SI velocity contributions
are approximately(5.074,11.541,-12.176) and(-6.184,-13.158,14.101)m/s. All six
signed scaled-cost terms are negative, summing to-25627705.83646439 at s=1 and
-25627705.836738247 at s=1/4. The sums reproduce the retained J81 directional
predictions under the independent saved arithmetic gate. This explains the
prediction's assembly, not its disagreement with the measured direction.
The existing measured cost-slope signs still oppose this linear prediction.
A dominant or cancelling contribution cannot identify a faulty column: only the
total physical directional response was measured by E6.

The chart's two duration variables intentionally change both burn durations:
axis2 changes the total at fixed share, axis5 reallocates it at fixed total.
Saved axis2/5 probes both change first-burn time by about0.457198s; their second
burn changes are about+0.160359s and-0.457198s respectively. This is the declared
chart coupling, not evidence that a one-coordinate chart probe was malformed.

## Execution boundaries and preparation corrections

Report observer elapsed0.065781750s, qualified guard0.040618208s; audit observer
elapsed0.061542000s, guard0.038092625s. Both exit0, no timeout/first error,
full stderr empty, both wrapper/child process groups absent after completion,
and all source/input hashes unchanged. No SPICE query, scientific import,
propagation, physical objective, optimizer, additional scale or test rerun occurs.

A preliminary admission script expected a context object in0306, whose fields
are actually at the root. It failed before fresh run-directory creation or either
CLI. The correction reads the exact qualified CONTEXT_KEYS literal via AST and
compares the corresponding root fields. Original source and first error remain.
Independent prelaunch review also caught an outer-timeout ownership mistake:
killing only the wrapper group could orphan its separately grouped child. The
unused launch source and review are retained. The executed observer never kills
the guard. The qualified guard bounds and cleans its report/auditor child; the
observer measures elapsed time and rejects >=60s after the guard returns.
Parent cleanup/final wait/flush/fsync/receipt cannot be preempted; there is no
hard wall guarantee for blocked parent OS/I/O. These limits are explicit rather
than an invented enforcement claim. No report/audit retry was consumed by either
preparation correction, and the nine qualified sources were not edited.

## Consequences and revisit conditions

This saved-only result makes a finite-difference fidelity diagnostic of the
first-burn angular prediction a justified next design question. It does not
choose a new step size, method, optimizer settings or command pair. A subsequent
physical diagnostic needs a separately documented bounded contract and applicable
manufactured checks before execution; do not repeat E9 or E6 by default.
Truncation/nonlinearity/deterministic integration error remain hypotheses, not
separated causes. No true derivative, local minimum, infeasibility, physical
accuracy, mission safety or99% result is established. Baseline remains
115634569.64m/5013.442148m/s, outside1000m/0.01m/s closure.

## Evidence and verification

[Result](experiments/0313-saved-column-attribution-result.json) and
[full raw inputs, unchanged sources, admission, logs, receipts and independent review](experiments/0313-saved-column-attribution-evidence.zip)
retain the single report and single Decimal60 audit. The saved arithmetic audit
is independent of producer/helper arithmetic; it is not independent dynamics.
[Documentation verification](experiments/0313-doc-verification.json) checks exact
pins/manifest, links, protected history, legacy file, diff and strict OpenSpec.
Runtime/tests/CI/dependencies remain unchanged; full portable/live pytest and
previous E5/E6/E8 qualification are not repeated. Previous evidence and
moon_to_mars.py are intact. Automation stays ACTIVE for ordinary bounded
preparation, pausing if a real user decision/action becomes necessary.
