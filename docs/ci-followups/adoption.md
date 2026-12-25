# Production follow-up adoption

This separate runtime branch adopts the three patches prepared during CI
recovery. The completed recovery at `65f476e` and its final documentation commit
`a9745ac` remain evidence for their unchanged runtime sources. Their green result
does not qualify this new source revision.

## Verified result

Fresh engineering acceptance is complete on
`e1f75e2824568e8a89682631591316e847403e72` in
[run 51636754113](https://github.com/wa-pis/ariadnes-thread/actions/runs/51636754113).
All four jobs, including **Python quality and scientific tests**, explicitly
completed successfully. The [unified receipt](adoption-validation.json) links
the independently checked evidence.

| Actual check | Result | Elapsed |
| --- | --- | --- |
| Full portable | 11,804 passed / 53 unchanged skips | 5,414.868 s / 90.25 min |
| Full LIVE | 484 passed / 47 unchanged skips | 656.707 s / 10.95 min |
| Exact `make ENV=space-nav-ci-quality check` | rc0; original Ruff, portable and LIVE commands | 5,665.815 s / 94.43 min |
| Focused corrected checks | 598 passed / 5 archive skips / 2 live deselections | 66.48 s |
| Original historical E42/E43/E44 positives | 4 passed / no skips | 34.078 s total |
| Current-revision native component checks | 4 passed / no skips or timeouts | 72.472 s campaign wall; 65.063 s test subprocess total |

Make's actual portable and LIVE phases respectively report 11,804/53 in
5,008.61 seconds and 484/47 in 650.83 seconds. These are measurements from
different runners, not a causal performance comparison.

All 3,919 nonignored files, HEAD and clean status stay frozen throughout every
full run and the macro. File bytes authenticate against the measured Git tree.
All 35,519 portable and 1,549 LIVE phase events, starts and JUnit identities
agree. All three actual inventories match between regression runners and the
failed initial attempt: 11,857 portable, 531 LIVE, 52 archive. Make's original
quiet commands have full summaries rather than collected nodeid inventories.
All 150 original failed-log positions and both corrected clock cases pass.

Ruff, installed CLI, isolated package import, separate real TudatPy/SPICE smoke,
four historical Git revisions/21 objects, strict OpenSpec and clean diff pass.
All 12 direct dependency pins remain unchanged; each runner's actual resolved
package URLs/builds and explicit file are recorded in its own receipt.

## Scope and completion criterion

The campaign lock uses shared `/tmp` independently of `TMPDIR`. Its key,
permissions, `O_NOFOLLOW`, nonblocking `flock`, lifetime and unlocking are
unchanged. E24 native collection and the six E23/E24 parent/phase construction
sites round deadlines inward until both binary64 and exact rational elapsed
times satisfy the original caps. Earlier caller deadlines remain binding.

Public APIs, receipt schemas, independent auditors, scientific thresholds,
native epochs, kernels, physical parameters and retained evidence are unchanged.
This repairs existing contracts and opens no new OpenSpec change. Four of the
156 protected runtime sources change; all historical source maps and production
admission predicates remain immutable.

Acceptance includes applied-code success/error regressions, actual cold
artificial entry coverage, old-record auditing, Ruff, strict OpenSpec, and full
portable/live lanes plus exact developer `make check` on one frozen revision.
Full runs use independent Linux runners with the existing ceilings: 150 minutes
for portable pytest, 60 for live, and 180 for developer acceptance. Failed or
incomplete attempts remain evidence.

## Historical compatibility

Tests authenticate saved custody against real historical Git objects and
separately check precise current-source refusals. They do not repin old evidence,
broaden allow-lists or use historical clock metadata as current native authority.
Strict archive positive bodies remain unchanged.

The previously missing historical positives now pass on macOS arm64 using a
byte-preserving copy of the authentic prefix, without Conda relocation or
post-link installation. Each clean full checkout imports its original source:

| Qualification | Historical source revision |
| --- | --- |
| E42 | `19e3b38064edebe98212d762228ae1949981de66` |
| E43 | `32c1d17e474ff6bd83830e2828f4ffd509510036` |
| E44 | `238e52338bbcebedbbe14864c9e1595b4ed0935b` |

E44 also authenticates its literal original installed-prefix path. These old
qualifications cannot admit this changed runtime branch. No retained physical
experiment, mission optimizer or new E44/E45 phase is authorized by this work.

The [historical replay receipt](historical-replay.json) records four passes with
no skips: E42 saved admission plus its original genuine armed artificial
two-arc/audit test (30.748 s, four artificial arcs including the unarmed pair),
E43 cold saved admission (2.110 s), and E44 cold saved admission (1.220 s).
All 27 native pins, six Conda records and Python bytes match before each stage.
Only the copied prefix's editable install changes. The 35 named original-prefix
files, including its editable path, are unchanged before/after; this is not a
whole-prefix identity claim. Tests run at lower process priority with bounded
timeouts. This historical replay does not run E44 controller qualification or a
retained campaign.

## Current-revision native component checks

Four unchanged regression nodes also pass on a separate clean full checkout of
`e1f75e2`, using another byte-preserving copy of the authentic native prefix.
The [raw receipt](adoption-native-e1f75e2.json), its four JUnit files linked in
the unified receipt, and an [independent evidence audit](adoption-native-evidence-e1f75e2.json)
record no failure, error, skip or timeout:

- The original saved-admission negative preserves the actual current-source
  refusal, `E37: unrelated physical/source modification`.
- E42 completes two unarmed and two genuinely armed artificial native arcs.
- E43 qualifies the original bridge with 18 Time-only and nine genuine zero-ODE
  controls; its conditional hidden-copy limitation remains unchanged.
- E44 passes 24 Time and 24 zero-ODE controls, the original negative challenges,
  and 50 manufactured controller arcs across T2/T3. All 150 epoch witnesses,
  50 terminal capsules and 50 native-dependency records are retained; original
  independent endpoint, ballistic and profile audits pass.

All 3,919 checkout files stay frozen. Each stage authenticates 27 native pins,
six Conda records and Python bytes. The 35 named original-prefix files and the
35 named historical-copy files remain unchanged. Current source binding for
E42/E43 comes from the verified checkout, import and external source inventory;
E44 additionally embeds the full current 156-source map in native records.
These are artificial component checks, with lower process priority and bounded
timeouts. They transfer no historical scientific qualification to current
sources and establish no retained-case propagation, physical accuracy, target
closure or permission for another research phase.

## Isolation and verification

The first runtime change uses full clone `ci-production-followups`, based on
`a9745ac`. The sole stale-test correction and final qualification use a second
full clone, `ci-production-followups-clock-fix`, with the first clone kept frozen.
Both stages use branch `fix/ci-production-followups-65f4`; runtime source bytes
are identical between `6a0762f` and `e1f75e2`. Remote `dev` was checked before implementation
as `f78e1ef4ab3d77a6c9d65244a49dd88256b2321e`, with unchanged runtime sources
relative to the recovery base. No merge is performed.

Local pure checks use copy-on-write copies of the task-owned CI Conda prefix at
`/private/tmp/ariadna-production-followups-20261223/env` and `env-clock-fix`,
with real no-dependency editable installs and verified `python -IB` imports from
the respective clones. No Conda
post-link or resource installation runs. This derived local prefix is not an
exact historical replay environment. Full portable and LIVE qualification uses
independently provisioned GitHub runners; the genuine native component checks
above use separately authenticated macOS copies.

The original review proofs and source-hash receipts remain unchanged. Their
scripts intentionally require the original bytes; reproduce them from a clean
`a9745ac` checkout, not from this adopted runtime checkout. New pytest regressions
exercise the applied source directly.

Focused checks pass: 567 tests, with five unchanged archive skips, plus Ruff,
strict OpenSpec and an independent source/test review. The [local receipt](adoption-local.json)
records source hashes, JUnit digests, isolation and preserved initial harness
failures. Six strict historical archive-positive bodies and production
admission predicates remain unchanged.

The [exact-revision static receipt](adoption-static-e1f75e2.json) authenticates
the frozen clean clone. The [compatibility receipt](adoption-compatibility-e1f75e2.json)
checks the entire base-to-candidate patch except `CURRENT_STATE.md` against
`f78e1ef`, without applying it or merging. Its virtual executable tree equals the
measured tree and preserves all 30 upstream changed paths, research/OpenSpec
entries and upstream scientific status. This projection is not an executed
integrated qualification.

At final publication, `dev` advanced separately to
`fb627311d750ae4e7182b147f1996473387fe6a5`, adding a payload-planning example,
one test module and its status update. The [final upstream check](adoption-upstream-fb62731.json)
confirms no runtime, environment, tool, workflow or OpenSpec delta from `f78e1ef`
and no patch conflict except the deliberately excluded status file. These new
example/test additions are outside the measured tree and have not received
integrated qualification here. The original `f78e1ef` projection above keeps
its original scope.

## Preserved initial full attempt and test correction

Run `51619786463` measures `6a0762f`. Its full portable lane completed with
11,803 passed, one failed and 53 unchanged skips in 5,424.219 seconds. The
[independent failed receipt](adoption-portable-6a0762f.json) explicitly records
`accepted=false`; all 150 originally failed historical-log positions pass, all
35,519 phase events agree, and all 3,913 checkout files remain frozen.

The sole failure is the existing artificial-clock test's expectation that the
old overflowing 60-second deadline must still fail auditing. The applied runtime
fix correctly emits `560.000000014`, one ULP inside its old naive result
`560.0000000140001`. The test now independently checks exact and floating caps,
the next representable endpoint, the earlier caller minimum, successful original
auditing and unchanged source/receipt joins. Separate outward-request,
outward-receipt and expiry negatives remain unchanged. No runtime source changes
after `6a0762f`.

The [correction receipt](adoption-clock-test-fix.json) records 598 related passes,
five unchanged archive skips, two live deselections and independent review. This
focused result does not replace full source-bound qualification on the new SHA.

The [initial exact Make receipt](adoption-quality-6a0762f.json) independently
records the same sole failure: rc2 after 7,807.205 seconds, 11,803 passed/1 failed/
53 skipped in portable, with LIVE not executed after that failure. Its
[gate correctly failed](adoption-gate-6a0762f.json); the separately successful
[initial LIVE evidence](adoption-live-6a0762f.json) remains preserved. The fresh
complete green result above supersedes this failed acceptance attempt without
erasing it.

The final evidence-only stage changes documentation, JSON/JUnit evidence and
`CURRENT_STATE.md` after the measured `e1f75e2` revision. Runtime sources, tests,
tools, workflows and environment pins remain byte-identical to that green tree.
Runtime tests are not rerun for this documentation-only stage.
