# 0321 — Measure the original-nominal H/16 response once

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted; execution of the user-approved ADR0319/0320 proposal
Implementation: E16.2 completed once; no production adoption
Verification: four objectives/twelve arcs and one independent saved audit PASS
Scope / milestone: M3 finite-response research; F18/strict M3 remain open
Base revision: `d615343e8ee13fa4ac42179a35699bdfd316dfe1`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-angular-response-and-numerical-profile-sensitivity), [design](../../openspec/changes/refine-physical-trajectory/design.md#angular-numerical-profile-proposal-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

[ADR0320](0320-qualify-sixteenth-measurement.md) qualified33manufactured methods,
14source pins and the four frozen nominal rows before commit/push. The user had
approved one measurement of baseline-first,x0+(H/16)e1,x0−(H/16)e1,baseline-last.
The saved0316 H/H4 observations are retained without physical repetition. All
other five parameter words, physical model, source code,13kernels, vehicle,
states/epochs, solver and1000m/.01m/s mission closure remain fixed.

## Options considered and decision

Execute the already qualified minimal worksheet once, using the existing nominal
three-arc engine and unchanged guards; rebuilding an optimizer or changing the
integration profile would mix questions. Fresh file-based admission verifies the
qualified archive, exact inputs/four-row plan, nominal settings, pinned Conda,
44physical-source hashes and15resources. Shared limits remain4objectives/12arcs/
120s physical/180s external, plus one60s saved audit. Each row has fresh budgets,
1control/3attempted/3completed arcs, actual profile/settings and parameter words.

The first outer file-only admission incorrectly compared the new four-row plan
with the historical six-row plan. It stopped before any native objective. Preserve
that failure and its source/receipt in `failed-file-admission/`; correct only the
adapter's comparison in a fresh directory. Compare new plan to qualified new plan,
and historical six-row plan independently to its unchanged reference recipe.
Independent prelaunch review verifies this correction, exact source/input pins and
nonkilling observer/once-only guards. This was an admission-adapter repair with
zero physical calls, not a scientific retry or budget reset. Qualified scientific
sources, physical inputs, settings and caps were unchanged.

## Evidence and verification

[Machine-readable result](experiments/0321-sixteenth-response-result.json) and
[retained sources, raw rows, full logs, receipts and independent reviews](experiments/0321-sixteenth-response-evidence.zip)
retain the complete execution. Four objectives/twelve attempted and completed arcs
ran once in11.645790625s physical/11.897080583s external. One independent Decimal60
saved-only audit passed in0.060653333s external, without SPICE or repropagation.
Both nominal replay comparisons have exactly zero position/velocity/mass drift;
new first/last final-state and mass words are identical. Postrun readback confirms
all source/input/15resource hashes, sizes and mtimes unchanged and both wrapper/
child groups absent after each return. Actual nominal3arcsettings are retained.
Parent OS finalization is not preemptible; late returns are rejected afterward.

Raw result SHA256: `4bf0f02d4470439e05b92da253919579985c88cc7859184d06dbe0ab80dd3d01`.
Independent audit SHA256: `5f08a86ee3491fac33fa4d40bcfb6359b7f4b12e97fabb2ef52624548fb58437`.
The auditor checks raw0306/0316 pins, actual rounded offsets/words, commands,
context/mass/rocket/counter/time/settings gates and signed forward/backward/
centered/remainder vectors. Arithmetic is checked in scaled components before SI
at1e-7+1e-12*abs(expected), without imposing a derivative-accuracy pass threshold.
Componentwise contrasts and separate SI norms are retained. The norms are:

| Centered-response contrast | Position, m/rad | Velocity, (m/s)/rad |
| --- | ---: | ---: |
| Retained D(H/4)−D(H) | 84,445,085.67067061 | 12,554.59703641021 |
| New D(H/16)−D(H/4) | 8,970,452.596428625 | 791.0075965221258 |

These are norms of vector differences, not differences of norms. Each source's
first baseline anchors its own responses, and actual binary64 u,v,q are used;
rounded symmetry is not assumed. The smaller span gives smaller observed contrast
norms in both units. No ratios, extrapolation, hybrid, new fit, other axis/profile,
optimizer continuation or command selection were performed.

Independent saved-result/draft review and artifact CRC/manifest/pins, local links,
protected history, legacy file, diff, applicable Ruff and strict OpenSpec checks
are recorded in [documentation verification](experiments/0321-doc-verification.json).
Runtime/tests/CI/dependencies remain unchanged; full portable/live pytest and
successful earlier qualifications/experiments were not repeated. The qualification
commit and this result are separate stages. Historical ADR/evidence and
moon_to_mars.py remain intact.

## Consequences and revisit conditions

This measures span dependence at one fixed angular coordinate in the original
nominal numerical model. Smaller contrast is evidence about these finite
responses only. It does not establish a true derivative, asymptotic convergence,
a unique cause, physical accuracy, an admissible command pair,99% or mission safety.
Baseline target miss is still115634569.63873115m/5013.442148329756m/s, final mass
600.5947859206228kg; the original1000m/.01m/s mission goal remains unmet.

The approved four-row measurement is complete. Do not repeat E16.2/H/H4, introduce
another scale/axis/profile, adopt a solver Jacobian or resume command search from
this record. Revisit only after a concrete separately scoped next decision using
these saved results. Automation remains PAUSED; its stale H16-approval question
must be replaced with this completed outcome, without launching another study.
