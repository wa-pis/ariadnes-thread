# 0458 — Preserve interrupted balanced continuation and qualify durable recovery

Date: 2026-12-29 (Europe/Samara)
Decision status: accepted under the explicit post-reboot recovery authorization
Implementation: verified and qualified; distinct execution interrupted, checked partial in [ADR0459](0459-retain-coalition-terminated-recovery.md)
Scope / milestone: E46 interruption recovery / M3, existing seven-control method
Base revision: `7ab4ec64bf8cd1c2abcbbb391792894710b15055`
Related OpenSpec: [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-preserve-interrupted-continuation-without-replaying-consumed-authority), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; extends ADR0456/ADR0457 execution custody only

## Context and constraints

Read-only inspection found the canonical clean `dev` checkout at the base
revision, equal to actual remote `dev`. The separate `fix/ci-performance`
branch is outside this work. Mac boot time is Unix 1798451849; no E46 process
was found. The old `/private/tmp/ariadna-e46-balanced-retained-20261226`
directory is absent. Accessible workspace/home/temp/trash searches found no
physical campaign copy. The sole listed local Time Machine snapshot is after
this reboot. These observations establish an interrupted, unavailable package,
not an experiment with zero completed work.

The last public monitor at 2026-12-28 09:38:57.995183 UTC reports 312 completed
observations and an in-flight case312, with 40 controller event filenames
through event39. A logged accepted
pair at event34 reports 8,261,978,882.487957 m / 1.7312120806081918e-7 m/s and
151.29254464693088 kg reserve. Later reported T2 probes are not corrections.
The [detailed public reconstruction](experiments/0458-recovery-inventory-details.json)
recovers individual numeric excerpts for 278 T2 and 13 T3 observations, at least
822,717 newly attempted physical arcs, 13 logged accepted corrections and 12
explicit subsequent model admissions. Eight completed response refreshes are
inferable through case258. These are logged lower bounds where specified;
forward reuse prevents multiplying all 312 observations by 4,399.
Those are historical logged observations, not a fresh independent raw audit.
Without the original sealed physical files, their integrity and full profile
lineage cannot be established for reuse. The authenticated reusable accepted
baseline remains published E45.4. The complete raw package and exact final
pre-reboot progress remain unavailable; no stopped-process cause beyond the
reboot boundary is inferred.
The [scientific loss assessment](experiments/0458-recovery-public-evidence/scientific-loss-assessment.md)
also distinguishes 457,392 logged reused arcs, nine physical refusals, six
prediction contractions and the candidate-reserve tradeoff. Later work after
the last monitor is unknown. Scaled event norms are not SI observation values.

Public evidence, origin paths, sizes and SHA256 are preserved outside the
repository and macOS temporary roots at
`/Users/agrudin/ariadna/e46-recovery-20261228/`. Private session reasoning is
excluded. The original qualification `0baecce3d373af8842fda44e741c18a8cfe40d852a9fca50f3a327a9a993f71d`
has consumed run authority even though its temporary claim disappeared. Its
audit authority must not be spent on this missing package.

## Options considered

- Repeat the consumed Q, rename its output, change the temp root, or promote
  logged probes/centers without raw lineage: rejected; missing files do not
  create authority or physical evidence.
- Build a new storage service or resume native integrator state: unnecessary
  and outside the measured custody problem.
- Extend existing exclusive atomic publications with durable claims, directory
  synchronization, one active owner and saved-only prefix inspection; qualify
  one distinct recovery from the authenticated baseline: selected.

## Decision and rationale

Use the maintained E46 entry and existing file publication format. Native
execution must use a permanent output outside macOS temporary directories and
the canonical `~/ariadna/e46-state` registry shared across checkouts. Claims are
exclusive, durable, keyed by Q and operation, and never removed. Record the
lost episode's consumed run right with a permanent evidence-bound tombstone.
Check surviving legacy claims across checkout domains. Hold one nonblocking
OS run lease through preparation, calculation and final seal; process death
releases ownership but never restores consumed authority.

Use E46-specific atomic/directory synchronization rather than altering the
historically pinned shared publisher. Commit sealed arc directory metadata
before the next physical dispatch, completed observation trees before their
marker, and controller events before advancing the accepted state. Preserve
initial state plus the exact ordered event chain as the reconstruction source.
Retain raw partials and the original first failure; never resume `drive()`.

Provide a nonclaiming saved-only inspection/check route. Prefix replay must
apply the same independent scientific decisions to committed events and list
trailing observations/solver returns separately. A T2-only probe, incomplete
refresh or orphan return cannot advance the accepted center. A missing result
or process seal is an incomplete process, not zero work or success. Complete
saved verification must pass before the one-shot audit claim is acquired.
Monitoring must not mutate evidence, import scientific runtimes or dispatch.

The new Q binds the durable protocol and consumed parent authority, actual
changed source/runtime/collector pins and fresh qualification evidence. Publish
and verify it before scientific preflight/run. Start the distinct recovery
from E45.4 unless independently authenticated original physical evidence is
found before launch; logs alone do not admit reuse. Keep the candidate,
2000/500 kg vehicle, dates, forces/kernels, seven controls, ADR0457 objective,
full T2/conditional T3, original progress/10 m/1e-4 m/s/1e-6 kg gates and final
actual unreset orbit confirmation unchanged. No arbitrary research quotas or
periodic automation are introduced.

## Consequences and revisit conditions

The old episode remains consumed and interrupted. Unavailable native work must
be recomputed under distinct authority; custody repairs cannot recover absent
bytes. Directory synchronization has a measured overhead to retain, not a new
scientific threshold. Prefix validity, artifact completeness, process return,
accepted progress, target closure and physical validation remain separate.
Revisit reuse only upon authenticated original raw evidence; revisit the
scientific method only from measured proposal/response evidence.

## Evidence and verification

[Inventory preservation](experiments/0458-recovery-inventory.json) is complete;
its explicit lower bounds do not establish unavailable final accounting.
The [verification index](experiments/0458-qualification/verification-index.json)
retains the exact focused attempts, source review, raw full logs, native
packages, guarded replay, operational refusal checks and provenance.
The [publication checks](experiments/0458-qualification/publication-checks.json)
verify unchanged qualified source/test/environment inputs and local links
after the documentation update.
The [final staged checks](experiments/0458-qualification/publication-staged-checks-final.json)
preserve the full whitespace diagnostic: three verbatim raw diff/pytest
diagnostic files and that diagnostic report contain original whitespace.
A scoped check excludes only those four exact immutable evidence paths and
covers every other staged file. The earlier staged-check record is retained.

Artificial SIGKILL tests cover publication before/after atomic linking and
accepted-event/refresh boundaries, durable claims, process-death lease release,
duplicate ownership and loss of legacy temporary claims. Prefix/check tests
cover tampering, orphans, truncated rows, first failures and forbidden T3.
The final focused controller/store/reuse/progress group passed 104 tests;
the final recovery group passed 12 tests. The earlier cold entry/recovery
group passed 43 tests; the additional diagnostic-line parsing regression is
covered by the final complete suite. Authenticated saved-domain inventory
and guarded monitoring import no scientific runtime. Ruff passes.

Exact frozen `make CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda
ENV=space-nav check` passed 12,361 portable tests / 53 historical skips and
532 live tests / no skips. All 4,836 checkout entries, HEAD, status and raw
index remained identical. This qualified a frozen dirty implementation tree
based at `16c64a2`, not the clean sources of that base commit. Aggregate Make
cost was 9,735.044217 s wall / 9,549.546360 s CPU, maximum RSS 1,606,795,264
bytes; per-lane resources were not separately measured.

Same-generation manufactured fixed controls contain 8,796 controller arcs,
17,590 primitives and nine origin controls. The dynamic qualification is an
intentional 50-arc prefix with four primitives and two zero-ODE calls. Their
lossless raw archives are retained in 64 MiB parts; no native collection was
repeated. These fixtures qualify implementation boundaries, not mission
progress or full changed-mission propagation.

Independent review pins all 171 production modules: 167 unchanged, three
modified continuation modules and one new recovery helper versus ADR0457.
Scientific formulas, physical/numerical/model modules, gates and
`moon_to_mars.py` are unchanged. The new [Q](experiments/0458-qualification.json),
SHA256 `af71f3cfbc70b3737cc8e80daaa3b0a12034e70a0d7b69dadf8baa0a9520928d`,
binds these sources, durable protocol, consumed parent and fresh evidence.
One guarded saved-only receipt replay passed in 200.791598 s with zero
scientific imports, 94 byte-identical claims, no native recollection and no
run/audit claim consumption. Strict OpenSpec validation passes after the
publication text update; runtime suites are not repeated for documentation.

Earlier failures remain immutable: one incorrect test-only radius assumption;
two standalone cold-monitor refusals after loss of their temporary fixture;
and the first full attempt deliberately interrupted to correct the new
test's parsing of an existing cold-process diagnostic line. That attempt
preserves its partial 1,562-pass result and identical frozen checkout but is
not passing qualification. The successful full run uses a permanent dedicated
pytest fixture root; tempfile, HOME and claim domains were not changed.

Historical next action at qualification publication (executed; outcome in [ADR0459](0459-retain-coalition-terminated-recovery.md)): publish/verify the qualified tree, then run fresh exact-runtime,
SPICE/space/scientific preflight and one distinct recovery from E45.4 at
`/Users/agrudin/ariadna/e46-recovery-20261228/science-01/run`. The detached
observer retains resources and never schedules, restarts or limits research.
Live monitoring uses nonclaiming `inspect` and independent `check`; no
checkout/environment edits are allowed during execution. Qualification
establishes no new physical result; M3/target closure/physical validation stay open.
