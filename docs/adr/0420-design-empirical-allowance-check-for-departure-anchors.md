# 0420 — Diagnose the empirical allowance at the lunar departure anchors

Date: 2026-12-18 (Europe/Samara)
Decision status: accepted — design for retrospective attribution only
Implementation: E29.55 verified on artificial and portable cases; full-live gate pending, E29.56 unstarted
Scope / milestone: M3, E29; four saved T2/T3 comparisons at 2694–2697 s elapsed TDB
Base revision: `ef819a88e814f736cee9521515f11f0d09a1b364`, clean
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [allowance diagnostic](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-attribute-the-saved-departure-empirical-allowance)
Supersedes / Superseded by: none; extends the interpretation of [ADR0419](0419-retain-directional-screen-result.md)

## Context and saved observations

The first sustained above-level sequence in ADR0419 starts at 2698 s.
An interior below-level anchor must be within 4 s, so only 2694–2697 s
can anchor that sequence. The last confirmed below-level point is 2610 s.
All four target rows passed both the 10 µm timing/arithmetic limit and
the 20 µm empirical limit. They failed the strict sign decision, not a
limit check. These are stored bounds rendered in µm; 0.10 mm is 100 µm.

| Elapsed TDB s | Directional bound L–U, µm | Saved timing B, µm | Saved empirical E, µm | Retained screen, µm |
| ---: | --- | ---: | ---: | --- |
| 2694 | 103.169105–109.0839 | 3.2029 | 6.548234 | 96.620871–115.632134 |
| 2695 | 103.959763–108.521708 | 2.470431 | 5.536793 | 98.42297–114.058501 |
| 2696 | 103.729919–109.074832 | 2.89455 | 6.140184 | 97.589735–115.215016 |
| 2697 | 103.521711–109.613642 | 3.299211 | 6.673938 | 96.847773–116.28758 |

Every saved directional bound already lies wholly above the level, and
every old screen has its upper bound above the level. With those bounds
fixed, the upper endpoint is the lesser of the old upper bound and
`U + E`. Both are above the level for any nonnegative empirical radius.
An improvement to the allowance alone therefore cannot certify
`below` on these four rows. It could only remove the overlap on the
`above` side: the cut is strictly `E < L - level` because the old
lower bound already lies at or below the level. Equality does not
resolve a row. This is a property of the saved screen, not proof that
the true trajectory is above the level. Even a hypothetical earlier
above run starting in this window would still lack a recent below
anchor with the other labels fixed.

In both profiles of every target row, the first wider-minus-primary
bound (left wider stencil) is the largest of the four saved residual
bounds. The hidden-node residuals do not set these maxima. These are
upper bounds for checks on interpolation consistency. Their ordering
does not measure true error or prove by itself that the active bounds
can be reduced.

## Options considered

- Keep the audited result unchanged. This is the outcome regardless of
  a successful attribution of the empirical allowance.
- Audit the already saved terms and the exact headroom for a strict
  above-level sign. This answers which archived term sets the allowance
  without inventing a smaller empirical uncertainty.
- Rebuild the wider and withheld-node interpolation bounds with shared
  time variables. This might help explain excess enclosure on the
  above side, but cannot supply the needed below anchor in this window;
  no such reconstruction is selected. Dropping terms, subtracting
  profile maxima, projecting an isotropic allowance, using zero as a
  replacement or relaxing the threshold is not justified by these data.

## Decision and rationale

Design a two-process, saved-only attribution: one report, one
independent audit, with exactly four rows, two profiles per row and four
operands per profile (32 total). Pin exact files:

| Artifact | SHA-256 |
| --- | --- |
| [ADR0417 outcome](experiments/0417-powered-departure-grid-outcome.json) | `e1f142eb990484df32c8a86da4c39f373fcdc324c9c5a8a7ce12789edee5c475` |
| [ADR0417 capsule](experiments/0417-powered-departure-grid-evidence.zip) | `cab3e86991665745abd4b6430ba7e233af9248e7790745d5c0bcce14e74ca11f` |
| [ADR0419 outcome](experiments/0419-directional-screen-outcome.json) | `acbdb0525dedc7864f52c84facee658e83315ab7e30094b43f505fa9ccdbee69` |
| [ADR0419 capsule](experiments/0419-directional-screen-evidence.zip) | `0759056d3ea8e999797116a568a797a102d43b47f1940afeb4107c9a6314ae96` |

Authenticate both manifests and bind the independently audited E29.50
comparison and E29.53 overlay by digest, including the overlay audit's
witness pin and the source comparison pin in the overlay. Bind both
native endpoint words, frame, units and ordered row identities. Match
the old screen, timing B and empirical E word for word. Read the
retained directional endpoints; do not reconstruct them. Missing,
relabelled, nonfinite, reversed, reordered or mismatched evidence fails
closed. Identity checks can read the pinned grid as evidence, but the
diagnostic arithmetic is limited to the four declared rows.

For each row, copy the exact archive rational metre words in T2/T3 and
left/right role order: both wider-minus-primary bounds and both
withheld-node residual bounds. Record the maximum per profile and all
tied roles, then verify that the sum of those maxima is exactly the
saved E. Report the exact signed above-level headroom `H = L - level`
and signed excess `E - H`, with B, old/refined bounds, and the unchanged
threshold and gates. A positive H permits a nonnegative radius strictly
below it only in a counterfactual above-side sign check; it supplies no
permission to replace E. Verify the saved above condition against
`L - E > level` after accounting for the archived old lower bound;
retain equality as unresolved and fail on any discrepancy. Certify the
structural no-below result only if both upper endpoints are at or above
the threshold. Distinguish an unavailable proof from an input error.

The cold auditor, with the report producer blocked, will re-read the
pinned members, independently validate each candidate maximum against
all four operands and its exact tied-role set, check the sum, and verify
the sign and no-below certificate by exact rational comparisons. Bind
the report digest. The diagnostic publishes no replacement allowance
or labels and cannot amend the first-run rule or endpoint bracket.

## Consequences and revisit conditions

Close with recorded attribution or the first refusal. No retry, new
query epoch, interpolation, clocks, SPICE or integration. The 1 s grid,
0.10 mm level, 10 µm and 20 µm eligibility limits, strict signs, three
consecutive above and 4 s anchor remain unchanged. The finding is not
a bound on trajectory error, continuous onset, target closure or
safety. Do not start a shared-time comparison on these four rows to
find an anchor. Reconsider a different question only after a new
design shows how it could supply below-side evidence. Automation stays
paused; no run or successor is queued.

## Evidence and verification

E29.54 verified the archived hashes, joined rows and bounds by
read-only inspection and unit rendering. No margin report, new
calculation, code, SPICE, integration or pytest ran. CI is skipped
for this documentation commit because the workflow loads SPICE.

E29.55 would qualify the cold report and independent audit on
artificial data: exact equality at the headroom, allowance on either
side, zero headroom, a hidden-node maximum, tied roles, sum/identity
tampering, and four-row order/count failures. Run required portable
and separately authorized full live checks, Ruff and strict OpenSpec
before any retained use. E29.56 would consume one report and one
independent audit only after qualification and separate authorization;
retain exact operands, first result or refusal, and zero scientific
calls. Neither phase had started at design acceptance.

## E29.55 implementation and restricted verification

The separate `space_nav.research_departure_allowance` cold entry
authenticates ADR0417 and ADR0419 and exposes static admission, report
and audit. The report retains the four rows and all 32 exact operands,
records tied maxima, and reports signed above-side headroom and the
structural no-below certificate. The independent audit proves maximum
dominance and attainment, validates the ties and sum, and checks the
stored sign and bound certificates without importing the producer.
Neither path emits replacement allowances or labels.

Artificial cold cases verified the strict sign boundary, zero
headroom, tied and hidden-node maxima, certificate unavailability and
refusals for malformed evidence and altered reports. The actual
archives passed only static admission with both evaluators blocked.
[Restricted qualification](experiments/0420-empirical-allowance-qualification.json) and its
[immutable evidence capsule](experiments/0420-empirical-allowance-qualification-evidence.zip) record 23
focused passes and the frozen portable lane: 10664 passed,
42 existing historical skips, exact selected case coverage.
Ruff, evidence, local links, diff and strict OpenSpec passed.

The initial portable attempt also passed every selected non-skipped
case, but did not satisfy the checkout freeze: unrelated documentation
advanced from `a025f06` to `c77abc2`. An isolated repeat was stopped after legacy fixtures
rejected the relocated absolute ancestry paths. The final portable
run used the canonical checkout path with matching start and end
snapshots. The capsule preserves both earlier attempts and the final
verification.

The full scientific live suite was excluded because this stage does
not authorize SPICE or integration. The receipt is deliberately not
retained-ready. E29.56 still requires full E29.55 qualification and
separate authorization. No retained report or audit ran, and all prior
runtime and evidence bytes remain unchanged. Auto-CI was skipped
because the workflow loads SPICE. The endpoint bracket and paused
automation remain in force.
