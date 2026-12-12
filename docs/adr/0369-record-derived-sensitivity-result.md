# 0369 — Record the independently verified sensitivity comparison

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within ADR0367
Implementation: E22.8 complete; comparison evidence only
Verification: one derivation and independent cold audit PASS; no model adoption
Scope / milestone: M3; retained 52 observations, zero new propagation/SPICE
Base revision: `acc883ac2b52a312df16565106bf7f3e7b2c965f`, clean pushed dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e22-analysis-and-decision-boundary), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; both original failures remain immutable

## Context and constraints

The user grants one six-hour research campaign after requesting practical progress.
The first bounded step executes qualified E22.8 under [ADR0367](0367-design-derived-sensitivity-report.md)
and [ADR0368](0368-qualify-derived-sensitivity-evidence.md). The campaign started
08:05:31 UTC and ends no later than 14:05:31 UTC (18:05:31 Europe/Samara).
No scientific conditions, kernels, thresholds or observations are changed.

## Options considered

- Repeat the original native collection or replace its diagnostics: reject.
- Derive a separate report from the two fixed authenticated capsules and check
  it independently: select, using the qualified maintained path once.

## Decision and observed result

Fresh preflight confirms a clean qualified revision, exact source identities,
both capsule hashes, pinned Python3.12.14, resources and exclusive output.
The canonical grant SHA256 is
`dfcd75c222e498c19e52bbbafea390332474806b582334dc43264da7fc8a0223`.
The new report SHA256 is
`ad1e44d96823115e63b84543f5885c59154363eb1fad024f9801d36762936ba2`.
Both phases exit0. The independent audit authenticates all52 rows/156 original
arcs,24 columns,12 span and12 profile contrasts. Both baseline replays have zero
position, velocity and mass drift. New native calls and SPICE queries are zero.

| Maximum relative block contrast | Position | Velocity |
| --- | ---: | ---: |
| Central secant versus old B | 0.11950% | 5.02785% |
| Half span versus full span | 0.01972% | 0.16801% |
| Tighter profile versus nominal | 0.02258% | 0.02560% |

These are relative vector differences with explicit reference norms, not accuracy
or probability estimates. B's largest velocity contrasts concern axes0/2/5.
The report corrects648 numeric diagnostic leaves;39 differ beyond the display
comparison tolerance, with no classification changes. Original raw/diagnostics,
failed audits, clocks and source maps remain intact. E22.3/E22.4 are not promoted.

Measured phase receipt intervals are0.099569417s derive and0.109009459s audit;
the external caller through final receipt takes0.217647833s, below60/60/150s.
No late marker or surviving research child remains. Source qualification is reused
by unchanged identity; runtime tests were not rerun for this evidence-only stage.

## Consequences and revisit conditions

This closes the comparison-evidence question, not trajectory targeting. The small
profile differences relative to B's velocity contrasts justify investigating
predictive response before another optimizer campaign. Two spans/profiles do not
prove the true Jacobian or an error bound; a 5% column difference alone does not
explain a 5.52% achieved/predicted improvement ratio.

The smallest next step fixes one whole central-secant matrix and challenges its
predicted vector response against saved multiaxis commands excluded from fitting.
That is retrospective validation, not a new independent physical observation.
Model adoption must still have a prospective fixed mixed-direction response test.
No column substitution, optimizer or physical trial is authorized by E22.8 itself.
The user's wider six-hour grant permits a separately specified bounded successor
without routine permission loops; scientific-condition changes still require a decision.
[ADR0360](0360-record-retained-physical-result.md) still fails strict progress and
closure: about115,634km/5013m/s miss. M3/task3.9, physical accuracy and mission safety
remain open. The old automation remains PAUSED; work continues in this campaign.

## Evidence and verification

[Closed evidence](experiments/0369-derived-sensitivity-evidence.zip),
[result summary](experiments/0369-derived-sensitivity-result.json) and
[independent saved review](experiments/0369-independent-review.json) retain the
canonical grant, preflight, exact reports/claims/receipts/stdout/stderr and source
pins. Original input capsules are referenced by SHA rather than duplicated.
[Document checks](experiments/0369-document-verification.json) cover links,
protected history/code/evidence identities, diff and strict OpenSpec.
