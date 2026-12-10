# 0363 — Preserve the full sensitivity run and audit refusal

Date: 2026-12-11 (Europe/Samara)
Decision status: accepted as an evidence record under ADR0361; no new scientific method
Implementation: E22.3 native collection complete; independent numerical audit failed
Verification: saved identities, counts, clocks and failure localization checked independently; sensitivity arithmetic not verified
Scope / milestone: M3; one six-axis/two-span/two-profile diagnostic
Base revision: `becda40c9691b231682720a8c530f2d5831bb9f4`, clean pushed dev throughout execution
Related OpenSpec: [recipe](../../openspec/changes/refine-physical-trajectory/design.md#e22-campaign-recipe), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-qualify-the-actual-execution-path-and-recover-persisted-artifacts)
Supersedes / Superseded by: none; [ADR0361](0361-consolidate-research-and-test-sensitivities.md) and historical [ADR0362](0362-qualify-maintained-sensitivity-campaign.md) evidence remain unchanged

## Context and constraints

The user authorized one E22.3 after input/resource/limit admission, one independent
saved-data audit, evidence retention and commit/push. No active campaign or prior
0363 namespace existed. All ten qualified source/test identities and the closed
0360 capsule matched their recorded hashes. Original physics, target, commands,
step recipe, numerical profiles and scientific thresholds were unchanged.

## Options considered

- Retry propagation or silently change the retained plan after audit failure:
  reject; this would consume new scientific work or rewrite evidence.
- Record the completed native data and failed audit separately, localize the
  metadata disagreement and repair the auditor before a later saved-only check:
  select. The complete observations remain available without repropagation.

## Execution and observed result

The unchanged private cold entry ran `prepare-retained`, `run --authorize-native`
and then `audit` once. An exclusive operational supervisor retained separate
outer clocks, logs and dispatch/return receipts, including bootstrap and readback;
inner clocks alone were not treated as inclusive external measurements.

Fresh admission checked 44 original physical sources, four new maintained modules,
15 resource hashes, four Conda records, two repository inputs, pinned runtime and
full epoch coverage before collection. Independent saved review verified these
identities after execution. The raw request records the original input words,
107 historical nominal observations, settings and explicit replay associations.

Both 26-row profiles completed: **52 evaluations / 156 attempted and completed
arcs**, native process exit0 and `complete-comparison-only`. Every saved row has
three attempted/completed arcs and matches its stored plan. The producer passed
its first-baseline word comparison, physical/mass/settings/source gates and
reported zero within-profile baseline drift. These producer checks do not replace
the independent numerical audit.

| Measured interval | Seconds | Limit |
| --- | ---: | ---: |
| All preparation through collection start | 1.093935 | 120 |
| Shared physical collection | 396.882939 | 1200 |
| Original outer start through native return/readback | 398.090966 | 1320 |
| Independent audit through outer return/readback | 0.121987 | 60 |
| Entire operational campaign | 398.214950 | 1800 |

All original caps held. No native retry, changed grid, optimizer or model adoption
occurred. Native stderr retains the existing TudatPy `mass_rate.custom`
deprecation warning. No campaign processes or late/worker-error markers remained.

The independent audit exited2 with **`E22 audit: frozen plan`**. It produced a
failed completion receipt and no `audit.json`. It stopped before row arithmetic
and diagnostic verification. E22.3 therefore remains incomplete; recorded
secants and profile contrasts are not accepted as independently verified evidence.

## Cause and qualification gap

The [producer](../../src/space_nav/research_sensitivity.py) associates historical
nominal observations only with the nominal profile. The
[auditor](../../src/space_nav/research_sensitivity_audit.py) omits that profile
condition when constructing `historical_matches`, although its later replay
checks already apply only to nominal rows.

Saved-word metadata comparison, without regenerating the grid or rerunning the
auditor, identifies nine tighter rows: **26, 28, 31, 32, 35, 40, 44, 47, 51**.
For example row26 stores `[]`, whereas the auditor's unscoped history lookup
expects `[81, 94, 99, 100, 103, 104, 106]`. This explains the frozen-plan refusal;
it does not establish that all later numerical checks would pass.

The full cold-process artificial fixture had empty history. Worse, the separate
historical audit test manually assigned matches to baseline rows in both profiles,
endorsing the auditor's incompatible convention rather than checking a genuine
producer result. Native adapter tests exercised populated history separately.
Passing these disconnected cases did not cover their composition.

## Consequences and next bounded action

Preserve all native and failed-audit files and consumed claims unchanged. E22.2's
125 focused and full regression results remain historical facts, but do not
qualify the faulty populated-history audit path for another run.

The minimal repair is nominal-only matching in the auditor and a full 52-row
cold producer-to-auditor regression with nonempty historical data in both profile
schedules, plus correction of the manually constructed historical test. After
qualification, a distinct saved-data audit must retain original producer/source
identity and the failed audit receipt while identifying its corrected auditor.
That future audit performs no SPICE queries or integration. Neither that repair
nor a second audit was performed here; no native retry is authorized.

M3/task3.9, derivative fidelity, model adoption, target closure and mission safety
remain open. Automation stays PAUSED.

## Evidence and verification

[Outcome](experiments/0363-sensitivity-outcome.json),
[closed evidence capsule](experiments/0363-sensitivity-evidence.zip),
[independent saved review](experiments/0363-independent-review.json) and
[root transport/metadata review](experiments/0363-root-review.json).
The capsule retains all87 members including original raw data, claims, complete
logs, failed audit, operational supervisor and all48 measured package sources.

Runtime, tests and dependencies did not change. The qualified E22.2 test evidence
was reused by exact identity; no full/targeted tests or numerical audit were
rerun. Capsule integrity, preserved history/legacy/runtime, local links, scoped
diff and strict OpenSpec are checked for this evidence-only commit.
