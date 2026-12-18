# 0416 — Compare saved powered departures on a common time grid

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — design for an offline diagnostic
Implementation: E29.49 qualified; E29.50 consumed and audited, localization unresolved ([ADR0417](0417-retain-powered-departure-common-grid.md))
Scope / milestone: M3, E29; interpolation inside the fixed lunar departure burn
Base revision: `cd1158d20d941d8c779a556aa5a8f39e37a080d0`, clean
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [common-grid requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-localize-saved-powered-disagreement-on-a-common-time-grid)
Supersedes / Superseded by: none; follows [ADR0415](0415-retain-powered-departure-comparison.md) without changing the native-key comparison in [ADR0414](0414-design-common-entry-powered-departure-check.md)

## Context and constraints

E29.47 reproduced both archive cutoffs at the common scheduled native
cutoff. T2/T3 have 21,970/19,363 accepted states and only two equal native
keys: ignition and cutoff. The local position difference is zero at
ignition and 0.607257409 mm at cutoff, 4594.079032660 s later. We want to
narrow the *observed* interval for a detectable separation, without
forcing either adaptive integrator to land on new epochs.

The archive has seven local SI words per sample, rounded absolute TDB
labels, and short differences `(right-left).to_float()` from consecutive
native keys. It has no raw interior keys, RK stages, dense coefficients or
trajectory derivative bounds. Near these epochs a label ULP is about
119 ns; that is about 3.94 mm of elapsed-time displacement at the saved
SSB cutoff speed. Treating projected labels as exact interpolation times
could obscure the effect. [ADR0414's review](experiments/0414-departure-cutoff-archive-review.json)
retains this scale comparison; it is not an observed timing error.

## Options considered

- Exact shared accepted keys: retain their authoritative equality receipts.
  They give only the two endpoints in this dataset.
- Forced output steps, restarted arcs or a new RK continuous extension:
  the first two change the accepted-step experiment; the saved archive
  cannot supply an RK extension's stages or coefficients. Defer these.
- Fixed common query times, with local Hermite interpolation after the run:
  use the available position and velocity words, reconstruct time with an
  explicit enclosure, and test the interpolant against hidden saved nodes.
  This is feasible offline and can explicitly return an unresolved result.

## Decision and rationale

Use only the immutable [outcome](experiments/0415-powered-departure-outcome.json)
(SHA-256 `3c338e857bd6e7f0bdfe0a1a55cb0c9e53c01f6f49143c667e58c10fdc673297`)
and [capsule](experiments/0415-powered-departure-evidence.zip)
(SHA-256 `0bfee13238d42538243db190907f3b79109d6c7ffee6eae2876d23bae3e35459`).
Authenticate the manifest, original row/decision references, audited
native endpoints, units, fixed origin, state history counts, interval
alignment and no-retry counters. Derive a common elapsed grid from the
constructor words, not the commanded duration rounded for display:
`τ=0`, each integer second strictly before cutoff (1 through 4594), and
the exact cutoff. Process those 4596 epochs in order. The endpoint rows
are archived observations and must be copied verbatim; all interior
comparisons are estimates at shared query times, not new accepted states.

### Admit elapsed time before interpolation

Start and cutoff are exact dyadic anchors, because retained native
receipts tie both profiles to the binary64 constructor words. Enclose
each true adjacent time difference around its saved short word. Qualify
the enclosure on the pinned osx-arm64 TudatPy `1.0.0` build
`py312h2196d89_3`, including precision, rounding, hour normalization and
Python conversion. The installed `tudat/basics/timeType.h` (SHA-256
`215ef2ee0856a6d476580ec5a4c447a4403a4d51d11bde4cbdc410e423a316d6`)
shows 3600 s periods and a `long double` residue. Its presence does not
alone establish the binary's arithmetic. Require compile-time and
constructed `Time` checks without ephemerides or integration before
using bounds; if the conversion contract cannot be justified, stop with
`unresolved-time-contract`.

Prospective absolute radii: `2^-49 s` per interval provably inside one
period and `2^-36 s` if a rollover is possible. These must be proved
conservative for this pinned representation and trace range before
admission. For same-period steps below 2 s, subtraction of residues
within a factor two is exact under binary round-to-nearest; otherwise
both residues are below 4 s and a small-magnitude rounding bound applies.
At a possible rollover, account separately for large-residue subtraction,
normalization and the conversion to a short binary64 word. Do not silently
take half an ULP of the short word as the rollover error. The initial
qualification must also corroborate projected rounding bins on this build.

Accumulate intervals with exact dyadic/rational sums in both directions.
Intersect each prefix from ignition and suffix from cutoff with the
qualified rounding bin of the absolute label. Require endpoint and step
consistency, positive step spans and source order; reject empty or
contradictory time enclosures. Projected bins are constraints, never
point times or keys. Each retained stencil must contain the query over
its entire timing enclosure and be strictly ordered with a nonzero span.
An uncertain bracket or an ill-conditioned stencil yields an unresolved
sample. No nearest-neighbor pairing, extrapolation or endpoint repair.

### Estimate separation and screen interpolation error

For each profile interpolate the local Cartesian position with a cubic
Hermite polynomial through the adjacent admitted nodes. With elapsed
fraction `u=(τ−tL)/h`, `h=tR−tL`, use the displacement form

```
r(τ) = rL + u*h*vL
     + u^2*(3−2*u)*(rR−rL−h*vL)
     + u^2*(u−1)*h*(vR−vL).
```

This matches the saved position and velocity at each node. Exact rational
or outward arithmetic on local displacement and time enclosures shall
carry the time and rounding uncertainty through the interpolation. Avoid
weighting large absolute SSB coordinates independently. Derive velocity
from the polynomial and interpolate saved mass linearly if reported;
both are contextual diagnostics and do not determine localization.
[LeMesurier's cubic Hermite theorem](https://lemesurierb.people.charleston.edu/introduction-to-numerical-methods-and-analysis-python/main/piecewise-polynomial-approximation-and-splines.html#hermite-cubic-approximation)
describes the derivative conditions and the remainder's dependence on a
fourth derivative; we have no such derivative bound for these archives.

Use the midpoint of each admitted time range for a deterministic nominal
estimate, with all decisions checked over the full enclosure. For an
adjacent pair `(i,i+1)`, use two wider cubics `(i−1,i+1)` and `(i,i+2)` on
the same profile. Each both estimates the same grid epoch and predicts
one withheld observed position (respectively `i` and `i+1`). Use only
certified ordered stencils with all nodes in the burn. Retain the indices,
time boxes, prediction residuals and sensitivity to the widened stencils.
Missing, ambiguous or nonfinite checks leave the sample unresolved.
There is no need to change polynomial degree or infer accelerations.

Let `B` be an upper bound on the norm of the change in nominal `rT3−rT2`
from time enclosure and arithmetic. Use exact/outward vector bounds. Let
`E_j` be the largest upper norm among the two widened-vs-adjacent
position differences and the two hidden-node residuals for profile `j`,
including their timing uncertainty. A sample is eligible only with
`B ≤ 10 µm` and `E_T2 + E_T3 ≤ 20 µm`. These are a time/arithmetic bound
and an *empirical* interpolation screen, respectively; the latter does
not bound the missing continuous trajectory. Form the screening interval
`[max(0, d − B − E_T2 − E_T3), d + B + E_T2 + E_T3]` around the nominal
local position norm `d`, rounding outward when converting the norm.
Use a predeclared diagnostic level of `0.10 mm` (about one sixth of the
retained cutoff difference). Label eligible samples `below` if the upper
edge is strictly below the level and `above` only if the lower edge is
strictly above; equality, overlap or failed checks is `unresolved`.

Look chronologically for the first run of three successive **interior**
grid epochs labeled `above`. For a useful sampled bracket require an
interior `below` sample no more than 4 s before the first epoch in that
run; use the last such sample. If the first qualifying run lacks that
anchor, no later run may replace it to claim earlier localization. Retain
all unresolved and earlier candidate samples. A gap before the bracket
precludes claiming the first crossing on the full grid. No monotonicity
assumption or binary search applies. If a useful bracket is unavailable,
retain the original endpoint bracket and say why. A successful bracket
locates a sustained *sampled* diagnostic signal, not the first nonzero
difference on a continuous trajectory.

## Consequences and revisit conditions

This design consumes no native evaluations or force calls, requires no
new dependencies and changes neither recipe, model, commanded burn nor
mission/cutoff gates. The diagnostic budgets are separate from physical
acceptance. E29.49 qualifies the data and code path on artificial cases
before E29.50 can use the retained pair under separate authorization. If
inputs, time proof, hidden-node checks or sample width fail, keep an
unresolved outcome; do not lower the level, coarsen the budget or repeat
the burn. A later physically justified error bound or continuous-output
experiment would require its own design and evidence.

## Evidence and verification

- Design checked archived receipts, member hashes and schema; neither
  interpolation nor a new counterfactual was evaluated on the archive.
  Zero SPICE queries and zero integrations. Links, diff and strict OpenSpec
  pass; runtime tests were not repeated for this documentation change.
- Implementation checks: time projection collision, hour rollover,
  insufficient time bound, contradictory anchors, exact endpoint words,
  affine/cubic position and analytic derivative, noncubic failed hidden
  node, widened-stencil refusal, rounding near the level, nonmonotone
  signal, earlier unknown sample, missing bracket and tamper cases.
- Require independent standard-library audit in a cold process, using
  separately derived four-term Hermite basis and time enclosures. It
  shall reproduce stencil admissions, bounds/screens, classifications
  and bracket/reason on artificial data and on any later retained result.
  No implementation, qualification or retained comparison ran in E29.48.

## E29.49 implementation and restricted verification

The cold `research_departure_grid` entry separates immutable archive
admission, comparison and independent audit. It verifies the 31 retained
members, original row/decision links and both native endpoint receipts
without making a retained interpolation call. The artificial cold test
finds the known sampled bracket `[3, 4] s`; a rehashed edit to its reported
bracket is rejected. Contradictory time constraints return an audited
`unresolved-time-contract` without evaluating a polynomial.

The implemented clock enclosure is specific to the pinned osx-arm64
binary, headers, package metadata and Python ABI. Compile-time assertions
and constructed `Time` tests check binary64 `long double`, same-hour and
rollover differences, and projected labels that collide. For proven
same-hour short steps, subtraction is exact when the residues are within
factor two; otherwise their magnitudes are under 4 s, so binary64
subtraction rounds by at most `2^-52 s`. At rollover the subtraction near
−3600 s may round by `2^-42 s`; normalization corrects an exact period
multiple, and cancelling a residue near −3600 s against 3600 s introduces
no further rounding under the qualified arithmetic. The declared radii
`2^-49 s` and `2^-36 s` leave margin for these cases. Absolute projection
is a single rounded addition of an exactly representable hour multiple
within the admitted epoch domain, enclosed by closed adjacent midpoints.
The archived projection bins separately bound each true step below 2 s
before relying on the short-step argument. Ambiguous periods use the
rollover radius, and an unsupported ABI or inconsistent axis fails
closed. These are bounds on archived time, not on the missing trajectory.

The interpolator carries exact rational interval arithmetic, with outward
norm conversion to `10^-12 m`; the independent auditor separately
reconstructs both axes and checks Hermite evaluation, support, timing and
empirical screens, every sample's classification and the first bracket.
It does not load the producer in the cold audit. The measured evidence
binds the reviewed runtime and both artificial success and refusal.

- **Verified:** 10608 portable passed and 42 existing historical
  skips with complete collected case coverage on 2345
  frozen files; all 7 constructed `Time` cases passed. The portable
  count includes 37 new artificial cases. Ruff, link/diff checks, saved
  admission and strict OpenSpec passed.
- **Compatibility:** the first portable run refused the expanded
  historical top-level source inventory. The implementation now lives in
  a nested package; the previous 72 source files and their bytes remain
  unchanged. A portable rerun was stopped before adding the same retained
  authorization gate to the independent audit, which also recomputes all
  samples. The capsule retains the first failure and the interruption record.
- **Deferred in this restricted run:** the full scientific live lane uses SPICE and
  propagation and was excluded by this work's scope. The requested push
  uses a one-commit [GitHub Actions skip instruction](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs)
  for the same reason. No CI configuration change or full-live pass is
  claimed. `retained_ready=false`; E29.49's full-live gate remains open
  and E29.50 required additional qualification and separate authorization at this checkpoint.
- [Restricted qualification receipt](experiments/0416-powered-departure-grid-qualification.json) and
  [immutable evidence capsule](experiments/0416-powered-departure-grid-qualification-evidence.zip) record these results.
  No SPICE, integration, or E29.50 interpolation was executed for this work.

## E29.49 full qualification

The full pinned Conda `make test-live` gate completed on `b7b1e66faa36a4130fee1067258260c5584fa40a`:
508 passed, zero failures or skips. Its JUnit case identities match all
508 selected tests. The before/after checkout inventory
is unchanged (2347 files). The existing full live suite
was the only scope allowed to use SPICE and integration. No separate
runtime smoke or scientific study ran.

The earlier restricted receipt remains immutable. Its 10608
portable passes, 42 historical skips and
7 constructed `Time` passes cover the same bytes:
437 source, test, input and configuration entries match the live checkout.
The pinned clock and all six diagnostic source hashes match. No portable
rerun was needed because no relevant bytes changed.

[Full qualification receipt](experiments/0416-powered-departure-grid-full-qualification.json) and
[immutable live evidence](experiments/0416-powered-departure-grid-full-qualification-evidence.zip) bind the command, selected
test IDs, JUnit, checkout hashes and the earlier restricted evidence.
Ruff, local links, diff and strict OpenSpec were checked. No remote CI pass
is claimed; this documentation push skips the existing workflow because
its separate smoke step loads SPICE outside the live tests.

`retained_ready=true` records technical qualification only.
`retained_executed=false` and `e29_50_authorized=false`: no saved-grid
comparison or audit ran on ADR0415. The diagnostic made zero SPICE calls
and performed zero integrations in this qualification. The separately
authorized E29.50 outcome is retained by [ADR0417](0417-retain-powered-departure-common-grid.md).
