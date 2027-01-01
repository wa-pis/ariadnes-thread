# 0466 — Retain the Pareto pair and select full-response validation

Date: 2026-12-31 (Europe/Samara)
Decision status: accepted for the next measurement scope under the standing campaign grant
Implementation / verification status: actual pair, genuine cold check and independent countersign passed; seed input review and maintained all-seven starting-plan admission passed; derived Q0466/final-Q cold admission and independent candidate review passed; canonical retention completed; publication and next execution remain pending
Scope / milestone: E47.7 / M3 task3.9, unchanged d0004-t0001 and seven controls
Measured revision: `6f523137e440defc64d8fa38eab77f4c5bedfa34`; unchanged 184-source digest `a2dbd04c513ac2e8624a7011015a4409db0223723071dc9c67c44a91973661de`
Related OpenSpec: [proposal](../../openspec/changes/refine-physical-trajectory/proposal.md), [design](../../openspec/changes/refine-physical-trajectory/design.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Related decisions: [ADR0465](0465-select-e47-pareto-gains-with-conic-certificates.md), [ADR0463](0463-retain-scoped-e47-response-and-certificate-refusal.md), [ADR0461](0461-first-correction-result.md); no historical evidence is superseded

## Context and constraints

The first physical Pareto pair used the published 184-source selector and
[Q0465](experiments/0465-qualification.json), SHA256
`8f545f127e81b882c4f39c2f3931509939c9d0d390282630b743acd6ff776e40`.
The finite scientific owner returned naturally with raw0/exit0; its owner audit
returned 0. The genuine original-context scientific cold check then returned 0
with identical before/after; its independent countersign passed 691,564 checks.
These checks establish their stated custody and accepted-parent consistency;
they do not establish final physical accuracy or orbit closure.

Keep the original mission dates, d0004-t0001, 2000/500 kg, seven controls,
engines/forces/kernels and TudatPy/SPICE. Full T2/conditional T3, positive fuel,
seam/profile 10 m /1e-4 m/s /1e-6 kg and actual unreset orbit 1000 m /.01 m/s
gates remain unchanged. The standing campaign continues without a new quota
or confirmation at this checkpoint.

## Measured pair and forecast comparison

| Receipt | Position residual, m | Speed residual, m/s | Position gain, m | Speed gain, m/s |
| --- | ---: | ---: | ---: | ---: |
| Prior accepted T2 | 8847136868.446993 | 15.090393837281411 | — | — |
| Actual Pareto T2 | 8847124243.405794 | 14.757633746443615 | 12625.041199307208 | 0.3327600908377952 |
| Prior accepted T3 | 8847136870.337421 | 15.090394134719013 | — | — |
| Actual Pareto T3 | 8847124245.296345 | 14.75763403731907 | 12625.041077225222 | 0.3327600973999426 |

Each gain compares its own T2 or T3 baseline. Gains use Decimal norms of exact
stored signed binary64 residual words; residual columns preserve recorded
scalar norms. Extra decimal digits describe arithmetic, not physical accuracy.

| T2 model | Position forecast gain, m | Actual minus forecast, m | Actual / forecast | Speed forecast gain, m/s | Actual minus forecast, m/s | Actual / forecast |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fine | 12635.838791131973 | -10.797591824764392 | 0.9991454788239035 | 0.32683188785503736 | +0.005928202982757797 | 1.0181383861338131 |
| Coarse | 12635.777150392532 | -10.735951085323475 | 0.9991503529258594 | 0.32680439254448573 | +0.005955698293309425 | 1.018224046032364 |

Fine/coarse are T2 model resolutions, not the physical T2/T3 profiles. The
saved comparison retains the separately computed stable-SI forecast replay.
Vector actual-minus-affine defect norms are 33.77858317520438 m /
0.006023773738096903 m/s fine and 34.020170420064474 m /
0.006073680275312232 m/s coarse; these differ from scalar gain errors.
The historical published 18.515978747 m /0.408234398031 m/s forecast and
repaired-legacy 17.640111816 m /0.408237188206 m/s forecast describe distinct
unexecuted points. The published point was refused before correction T2;
neither old point has an actual pair for a physical efficacy comparison.

The controller accepts both progress blocks and the profile pair.
All 4399 left-profile boundaries pass; maximum left disagreement is
2.44893522352595 m /3.838135554007711e-7 m/s. The right comparison also passes
(0.0010718841135679191 m /7.026645191691672e-7 m/s).
Cutoff reserve is 159.93371319719733 kg in both profiles, unchanged from the
baseline: reserve delta and extra fuel used are both 0 kg. Trust classification
is `measured-useful-progress`; radius stays 1.5. Both target blocks remain open.

## Accepted center, model and cost

The maintained result records one accepted step and
`explicit-new-validation-selection-required`, with `orbit_closure=false`,
`physical_validation=false` and current physical rank unknown. Its accepted
center is the exact seven-word `last_center_hex`:

```text
0x1.84824c7f80fa5p-3
0x1.2fd3b0cb3fe78p-3
0x1.58f0850577bb1p+11
-0x1.8e7e2c3db065dp+1
-0x1.ada442540d533p-4
0x1.8a45f5a3868cep+11
0x1.838b03a462b1bp+1
```

Only coordinates 3/4/6 changed; complementary controls remain fixed.
The prior coordinate response is invalidated at this new center:
`admitted=false`, `validation_required=true`, reason
`measured-scope-center-changed`. No old response column is admitted as a
new-center measurement.

| Resource scope | New / reused arcs | Elapsed, s | CPU, s |
| --- | ---: | ---: | ---: |
| T2 observation | 4399 /0 | 443.2980278749892 | 441.23242600000003 |
| T3 observation | 4399 /0 | 503.59884666698053 | 499.0294429999999 |
| Unique pair observations | 8798 /0 | 946.8968745419697 | 940.2618689999999 |
| Sealed run process | — | 1414.297617208009 | 1407.289957 |
| Separate preclaim admission | — | 362.07395229200483 | 344.20125799999994 |

Peak process RSS is 2101493760 B; per-case RSS is cumulative high-water, not
incremental memory. Ephemeris-query counts are unavailable. These scopes do
not include the separately recorded cold/assembly checks or future validation cost. Campaign
accounting is 22006 new arcs, two accepted corrections, zero physically rejected
correction T2s, one scoped refresh and zero full refreshes. The new all-seven
measurement is selected, not executed or counted as a refresh.

## Options, decision and rationale

- Repeat axes 3/4/6: insufficient to measure complementary 0/1/2/5 leverage.
- Measure only 0/1/2/5: insufficient for one coherent fresh seven-coordinate
  response while the old three-coordinate model is invalidated at this center.
- Measure all seven coordinates at the accepted center: selected by root in
  the pinned decision. Assess complementary leverage, full-model rank and
  predictive adequacy before another correction, using the maintained plan.

The actual [accepted seed](experiments/0466/actual-all7-assembly/accepted-e47-seed.json)
SHA256 `09af9f536219b1c59022bbc31448131b3e9d2fd01a12d7cfbdac4004d23adcf4`
and [starting plan](experiments/0466/actual-all7-assembly/starting-plan.json)
SHA256 `2dd1974c1411a25ae4504123be2f8bb8f5a043c24888c2c3f4ce203ab9415233`
were genuinely assembled through the maintained native-boundary parent/store
and seed-review route. Seed input review passed; the starting plan is admitted. Initial center/model/radius match the accepted prefix.
The model remains coordinate-invalidated and unadmitted; plan admission does
not admit derivatives or launch an episode.

The plan contains one baseline plus28 new signed observations: ±0.25 and
±0.125 on each of seven normalized coordinates. It sets no scoped local cap
and keeps global radius 1.5. Grouping actual forward-context controls gives17
fresh forward families:16 singleton families and12 arrival-only rows sharing
one family. Thus the conditional complete-row cost is
**17×4398 +28 =74,794 new native arcs**. Eleven within-episode forward
reuses represent48,378 dependencies; no old native observation-cache authority
is transferred. This is a prospective count, not measured execution or an
elapsed-time forecast. No new full refresh is counted yet.

Assembly returned raw0/exit0/empty stderr in 820.395598s wall/812.723984 CPU,
peak RSS 1841610752B. The [independent saved-output review](experiments/0466/reviews/all7-actual-review-01/report.json)
SHA256 `27daeeb91d4a443bf1bcf58ea86fd839954196fa6083a42094de7a5969118126`
passed 275 checks, including current184 source/runtime, exact accepted state,
all signed probes, family arithmetic and a clean published 6f checkout. This
review did not repeat the expensive maintained parent reconstruction. No
physical infeasibility claim, iteration estimate or campaign quota follows.

## Evidence, pending verification and continuation

The actual comparison SHA256 is
`157bccfb50914f1fd5e015eb40d1cc42e84e81194b9bd3b7afd5bf64f1fe2c2e`;
the root scope selection SHA256 is
`baca9ecbe9993be3b8cecd19c016c04c188a6dd3e39161e06b90d33dd7fedf4b`.
[Retained result evidence](experiments/0466/README.md) includes the verified
seven-part lossless run archive, selected original-byte JSON/events/solver,
all 64 outer-owner files, actual CI758/publication/preflight/execution receipts,
the genuine parent check and the full independent verification log. The 184
old-source files and all 133,970,421B of independent output are losslessly
archived with full disk extraction verification; original absolute descriptors
remain unchanged and external dependencies remain explicit.

The [preregistration](experiments/0465/first-physical-comparison-preregistration-01/comparison.md)
keeps primary/stable-SI arithmetic and distinct old points separate. Its
empirical curvature proxy and envelope are not physical error bounds.

| Gate or evidence | Actual status at the retained-result checkpoint |
| --- | --- |
| [Genuine parent cold receipt](experiments/0466/parent-check-01/receipt.json) | `0c32d7de019a5f97de7ad22f5e3c3b48b250adc9c407000b343f9f6c987992a7`; inner return0/1434.5229509590135s wall/1394.281272 CPU; outer raw0/1444.8310734170082s wall/1404.476451 CPU; before=after |
| [Independent parent countersign](experiments/0466/reviews/independent-cold/countersign.json) | `482acd7b11c20f75cc4f14085c8eb768c8dab05c588b33ae0d1b2f2f8f75c879`;691,564 checks/raw0/17.629267375014024s wall/17.602894 CPU |
| Actual all-seven assembly/seed/plan | [Result](experiments/0466/actual-all7-assembly/result.json) `c483c7cc96e1c7acffc6b2366b3ea4ba7b5e2c506c7dc4eef0467915775988f3`; seed input review 09af9f passed; starting plan 2dd197 admitted; model remains invalidated; conditional cost above |
| [Published document-map review](experiments/0466/reviews/derived-document-map/review.json) | `b1bf1239f076aca3f45166c6c5fdcbdba19f437d55ab848b9ea3b35383ffcf1c`; passes the 1771-change clean 6f map, before new 0466 retention/docs; final doc-only closure remains pending |
| [Distinct derived Q0466](experiments/0466-qualification.json) | `7ea618cabbc259cea01545c530f5574e6995bc60290c47f5ec671237b99f2c6c`; [actual result](experiments/0466/derived-q-actual-01/result.json) `6e0f738ed55d68016b8e04dd29efb62370210540d04ec8617c5db2cb09879887`; candidate validated |
| [Genuine final-Q cold admission](experiments/0466/derived-q-actual-01/final-q-cold-admission.json) | `52ab4e61db18e01e21d0e78c0eb012c4a88afd287b09fc1bbb6c06925dc60a3e`; genuine prepared base `71b46b0b8f18c19bdafe9244d32259bdb2b00227e258952fa9b253687e80527f`; actual initial action `model-validation`; unchanged custody |
| [Independent derived-Q candidate review](experiments/0466/reviews/derived-q-candidate-independent-01/report.json) | `aebb4aa643223d3ca47fa1feef27112c4f52875e07b412017d9e3a45d04c0be3`; pass, nine custody checkpoints, all64 original owner files rehashed and new-Q claim absent; no new execution authority |
| Result-stage publication/actual remote, four exact-head CI jobs, next preflight/native owner | Pending at 2026-12-31T15:09:23+00:00; no future HEAD or verdict is asserted |
| [Canonical retention](experiments/0466/retention-execution-01/result.json), links/diff/strict and doc-only closure | Retention raw0/exit0; exact Q bytes and original sources preserved; local links/diff/strict passed. Final independent document-scope review remains pending; runtime tests not rerun for prose |

The producer completed on clean published 6f and its reviewed 1771-change map
before canonical0466/docs retention. Producer e891/inputs945134 returned
raw0/exit0 with empty streams in1636.36193875s wall/1583.486314 CPU,
peak RSS2306670592B. It performed genuine runtime/SPICE preparation and
initial-action admission, with zero trajectory arcs, native collections or
claims consumed; its SPICE-query count is unavailable. Actual Full04
portable/live evidence and unchanged source/runtime are inherited, not rerun.
Original absolute descriptors remain unchanged; archival copies do not rebase
authority. Canonical retention completed with exact Q bytes and original sources
preserved; local links, diff and strict validation passed. The final independent
document-scope review remains pending. Then publish the coherent result/next-selection unit
together and obtain actual remote/CI/preflight receipts before execution.

The cold checker/countersign establish their stated accepted-parent custody; they cannot
turn affine forecasts, passing profiles or empirical envelopes into final
physical accuracy. Continue the full campaign automatically after actual gates,
with the selected all-seven measurement. Revisit scope if the maintained plan,
new measurements or model audit supply contrary evidence. E47.7/E47.7f/E47.7g,
model validation, actual unreset arrival, closure, physical validation and
M3/task3.9 remain open. Runtime tests were not rerun for this evidence/documentation stage.

The successor [ADR0467](0467-partition-portable-ci-with-an-exact-union.md) retains Full06/base Q `3fd4bc47…` and all-seven [Q0467](experiments/0467-qualification.json) `a2353412c29161eed1aa8c62fb23fd95deeadf0b7453faf1b3c1a705e777fa52` on unchanged 184-source `a2dbd04c…`/workflow `4255118e…`. Successor `1b5dfd01…` was published/actual-remote verified and its genuine zero-arc preflight passed. Exact-head [CI760](https://github.com/wa-pis/ariadnes-thread/actions/runs/53110471414) shard3 refused platform-dependent numeric errno IDs before pytest. [ADR0469](0469-stabilize-portable-errno-test-identities.md) retains the historical symbolic-ID repair and initial baseline. [ADR0470](0470-bound-artificial-test-consumer-lifetimes.md) tracks the later actual-target regression, bounded artificial-copy lifetime and their current qualification. Full07 never launched and its unexecuted plan was superseded. Original Q0465/6f accepted-parent, Q0466, Q0467 and published history retain separate authority. This historical checkpoint does not qualify the changed test tree, establish new all-seven measurements or close E47.7/f/g/h and physical closure; current gates and subsequent results are tracked in ADR0470.