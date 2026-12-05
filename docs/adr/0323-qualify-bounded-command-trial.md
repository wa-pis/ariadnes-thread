# 0323 — Qualify one bounded command proposal and trial

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted for manufactured qualification only
Implementation: E17.2 archived proposal/three-row adapter/independent auditor complete
Verification: 52 manufactured methods PASS; no E17.3 execution
Scope / milestone: M3 exploratory command fitting; no production/F18 adoption
Base revision: `d21eb7ef755cbbfeb375b94191b5fb310a65f42a`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-test-one-bounded-command-proposal-after-the-h16-diagnosis), [design](../../openspec/changes/refine-physical-trajectory/design.md#one-bounded-command-trial-after-h16-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier records and evidence remain immutable

## Context and constraints

The user explicitly requests E17.2 implementation and artificial checks, ADR and
OpenSpec, commit and push. Real saved-data proposal arithmetic, SPICE, integration
and E17.3 are excluded. [ADR0322](0322-design-one-bounded-command-trial.md) fixes
the complete recipe and authority boundary. Its experimental model is a proposal
heuristic, not a qualified Jacobian. Mission closure remains1000m/.01m/s with
physical validity; weighted progress, nominal closure and strict numerical/
physical/safety qualification remain separate.

## Options considered and decision

Retain the existing small archived research-workbook pattern. Reuse source-pinned
chart, settings, ledger/reference helpers and unchanged60s/180s guards. Add only
the saved-model/proposal, three-row adapter, independent stdlib Decimal60 auditor
and manufactured checks. No runtime, public API, optimizer framework, dependency,
CI or stack change is needed. A new complete nonlinear search and any actual
physical trial remain outside this stage.

The producer implements five signed actual-span forward columns from81/82–87 and
one H16 centered column, a data-defined intersected box, and exactly one installed
SciPy BVLS solve with the frozen settings. Preserve z, actual rounded parameters,
controls and displacement as binary64 words; independently reject domain/mass/
coast/envelope violations, collapse and any measured parameter or control tuple.
The coupled duration fractions change both physical burn durations. A failed
solve/proposal is retained without clipping, inverse reconstruction or retry.

The future native adapter requires a separately saved, raw-proposal-bound audit
receipt before native imports. It retains complete frozen input/model/proposal,
nominal settings, actual mass/rocket/counter/state ledgers and first failure.
The unchanged watchdog's probe entry explicitly forwards to this new adapter.
Baseline-first,candidate,baseline-last are the only three rows; at the first new
baseline both producer and independent readiness checks execute before candidate
work. The new3objective/9attempted-arc caps use the unchanged shared120s,
external180s and saved-audit60s timing limits. Preparation and its independent check each have60s guards;
BVLS initialization shares the preparation deadline. Cleanup ownership and
late-return refusal are preserved; OS finalization is not hard-preemptible.

Independent policy arithmetic uses Decimal60 from raw binary64 B, displacement
and scaled-residual operands, with exact Decimal('.001')/Decimal('.25'). Costs
are formed separately as sum(r_i*r_i)/2 before subtraction in each independently
written implementation, avoiding a rounding-order discrepancy in exact readback.
Readback tolerances never soften policy predicates. Improvement requires positive
predicted and both actual decreases above.001 and actual-first>=.25*prediction;
classification disagreement is inconclusive. Original raw SI residuals decide
physical norms, trade-offs and nominal closure, avoiding an extra scale roundtrip
at the physical threshold. These binding details implement the existing gates;
no scientific tolerance or model selection changes.

## Evidence and verification

[Qualification result](experiments/0323-command-qualification-result.json) and
[retained sources, manufactured fixtures, full logs and review](experiments/0323-command-qualification-evidence.zip)
retain exact source identities and final four guarded test groups16+9+7+20=52.
Pinned Conda Python3.12.14 `-I -B` runs the new checks behind a blocker for actual
space_nav/TudatPy/SPICE imports; native seams use injected modules and adapters.
SciPy solves only manufactured affine/rank-deficient/box problems. All prior,
nominal and H16 fixtures are fabricated; no real trace members are extracted.

Fraction/analytic oracles check columns, signed offsets, scaling, bounds, coupled
controls and known box minima. Negative cases cover wrong pins/words/signs/units,
nonfinite/collapsed/repeated/changed-parameter-same-control candidates, actual
rounded envelope overflow, frozen data, mass/settings/counters, first-error/
partial/final-save/deadline/cleanup behavior. Independent Decimal tests cover
exact and adjacent.001/.25 boundaries, both baseline brackets, readiness and
classification disagreement, trade-offs and closure separate from model quality,
and raw-SI physical-threshold rounding. Fake CLI tests bind raw input/proposal
pins and preserve exclusive output/first errors. Old successful guard suites
are reused by byte identity plus injected argv/ownership checks, not rerun.

Development evidence preserves an omitted math import caught by fake native tests
and a numeric-zero test assertion repair; final frozen tests pass. Source review
also caught cost operation-order, SI roundtrip and admission/error binding issues;
all were corrected before qualification. The new helper pin check uses the actual
filename keys and includes a tamper-before-import refusal test. Reported BVLS
iteration count includes initialization, so only the configured main max_iter100
is capped; finite nonnegative total nit may exceed100 and has a positive test.

Independent exact-source/final-evidence review, fullsrc/tests plus workbook Ruff,
strict OpenSpec, local links/anchors, archive CRC/member manifest/pins, protected
history, legacy SHA and diff checks pass; see [documentation verification](experiments/0323-doc-verification.json).
Portable/live make test is not repeated: runtime/tests/CI/dependencies remain
unchanged, as allowed by E17.2's archive-only check scope, and SPICE is explicitly
excluded. Earlier successful science is not rerun. No actual space_nav/TudatPy/SPICE/native imports,
resource/kernel reads, real saved-data proposal solve, native objectives, SPICE
queries or propagations occur. Old ADR/evidence and moon_to_mars.py are intact.

## Consequences and next boundary

E17.2 is qualified on manufactured data only. It establishes neither a successful
real command proposal nor an admissible command pair or target closure.
Automation ariadna-m3 stays PAUSED. E17.3 needs a separate explicit instruction
and the qualified commit/push, then fresh frozen input/source/context/Conda/
kernel/resource/profile/process admission. It permits one60s saved solve and
one60s independent proposal check; stop before native work if no distinct valid
predicted-improving candidate. Otherwise only the fixed three-row trial and
one60s independent result audit follow. No second solve/candidate, fallback,
backtracking, optimizer continuation or silent tolerance/model change is allowed.
Revisit the approach from retained evidence after that single outcome.
