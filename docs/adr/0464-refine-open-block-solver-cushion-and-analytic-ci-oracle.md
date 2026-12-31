# 0464 — Refine the open-block solver cushion and analytic CI oracle

Date: 2026-12-30 (Europe/Samara)
Decision status: accepted; numerical/test and coordinate-custody remedies integrated; fresh qualification pending
Scope / milestone: E47.7 / M3 task 3.9; unchanged mission and physical gates
Base: [scoped result checkpoint](0463-retain-scoped-e47-response-and-certificate-refusal.md), published and actual-remote-verified `ea9676c41b8e8c8bee094aca5467e86aaec9e5b4`
Recorded repair source: 183 production files, digest `b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e`; prior numerical/test-only digest `db6cf45c…` retained separately
Related: [scoped method](0462-measure-scoped-e47-response.md), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [latest authorization](experiments/0463-scoped-response/authorization/user-request.txt)
Supersedes: open-block solver cushion and diagonal-fixture test oracle only; no historical Q, result, claim or scientific gate
Superseded in part by: [ADR0465](0465-select-e47-pareto-gains-with-conic-certificates.md) for prospective joint-open selection; this legacy numerical/oracle and coordinate-custody repair remains integrated
Implementation / verification: six integrated files, two production modules; prior numerical/test focused checks passed; coordinate-custody regression and affected112 focused checks/Ruff passed; genuine saved-parent static and cold/frozen-proposal admission passed; full/native qualification pending

## Context and separate findings

[ADR0463](0463-retain-scoped-e47-response-and-certificate-refusal.md) sealed the
original scoped measurement and genuine old-generation cold proof before this
source extension. Its admitted response, accepted center, radius and original
refusal remain immutable. The next numerical point was feasible but failed
the unchanged exact certificate: gap 1.816236565887532e-7 > 1e-7. The
[independent arithmetic review](experiments/0464/evidence/independent-oracle/followup-review-02.md)
reconstructs the obstruction: fine-position multiplier 1815.2316809251295 times
slack 9.999995388133178e-11 contributes 1.815230843764453e-7 by itself. Good
stationarity or solver success cannot compensate for this positive weak-duality
gap. This is a numerical error, not a measured lack of physical progress,
a restricted-subspace refusal, radius-shrink trigger or wider-coverage grant.

[CI755 primary evidence and RCA](experiments/0464/evidence/ci755/report.md)
retain a different failure on historical first181 `9cc084f6`: 12,604 portable
passes, 54 skips, one failure and 532 deselected. At objective scale 4096 the
speed norm was 10.000000000002611 gate units rather than 10 within 2e-12.
Its excess is 1470 ulps at 10, or 2.6112445539183685e-16 m/s. Small physical
size alone does not prove correctness. Proposal admission passed, but the
stricter test gap assertion followed the norm failure and never executed.
Original CI offset words, multipliers and exact gap were not retained; this
ADR does not certify that missing point under a replacement test.

The independent analytic proof confirms the exact diagonal optimum: both
block norms are 10 gate units (100 m and 0.001 m/s), with six uniquely fixed
relevant controls and one null coordinate. The old 2e-12 norm-point tolerance
is not implied by SLSQP `ftol=1e-16`, the production 1e-7 gap certificate or
the existing stronger test objective-gap requirement 1e-10. This is an
unsupported test contract, not evidence that the exact optimum is wrong.

Mac/Linux experiments cover all four scales 1/256, 1, 256 and 4096, three
repetitions and both frozen source generations. The [48 saved proposals](experiments/0464/evidence/independent-oracle/final-candidate-review-03.md)
pass independent rational feasibility, gap, KKT and norm-rounding checks.
Linux shows a scale-256 norm difference but does not reproduce the original
scale-4096 point. Its numerical Conda builds match CI; AMD64 emulation,
CPU/kernel/glibc and three transitive packages differ. Unsupported BLAS-core
import failures and cleanup evidence are retained. No particular BLAS kernel
or exact runner cause is attributed. This is not an exact replay of CI755.

## Pre-full saved-admission failure and implemented custody remedy

Before the full suite, the [actual checked `scoped-01` parent assembly](experiments/0464/evidence/pre-full-admission-failure/seed-assembly-process-01/process.json) exited 1 /
raw wait4 256 after 204.29271479199815 monotonic s and 195.825804 CPU s, maximum
RSS 1,616,953,344 bytes. The traceback reaches `seed.review_inputs` then
`model.audit`: reconstructed model bytes differ from the supplied model.
`seed._model_projection` removed `inputs.provenance.evidence`, but the admitted
coordinate model's `reference.observed_sha256` still hashes the complete inputs.
This is a genuine handoff defect exposed by retained data, not failed physics.

Preserve the complete coordinate model and its provenance during handoff;
retain the historical legacy projection. Do not recompute a more convenient
hash, weaken the auditor, manufacture a replacement predictor or repeat probes.
The implemented `seed._model_projection` now returns an independent deepcopy
of coordinate-observed/coordinate-invalidated models, preserving their complete
hashed provenance; legacy projection and all auditor predicates remain unchanged.
The evidence-bearing handoff regression produced three meaningful failures and
five passes on old source. It covers nonempty provenance, copy independence
and tamper refusal. Final source is now `b3e90d2a…`; affected112 focused checks and Ruff now pass. The [genuine saved-parent retry](experiments/0464/evidence/genuine-static-admission-02/actual-seed-assembly-02/result.json)
now passes the actual `NativeBoundary.parent_store`, `NativeBoundary.store`,
`seed.review_inputs` and `open_seed` reconstruction. Source/runtime before/after
bytes match; the admitted coordinate model and exact checked initial state are
preserved, radius1.5/cap0.125. It acquired no claim and called no optimizer,
new validation plan or native integration. This is static admission, not Q or
retained execution authority. New-source cold static/propose/check and real-store frozen-proposal admission now pass; full/native qualification remains pending. The earlier four-file60-pass result applies only
to its `db6cf45c…` generation and cannot qualify this further change. No full
suite started on that failed static-admission generation.

## Decision and mathematical contract

Production changes comprise the open-block solver constant and scoped seed
custody projection. For the numerical policy, reduce `SOLVER_INTERIOR` from
1e-10 to 1e-12.
This reduces an artificial solver cushion toward the same original cap; it
does not change the admitted feasible set. Keep closed-block cushion 1e-8,
exact certificate tolerance 1e-7, objective, all physical/domain caps, fine/coarse
closed-block constraints, noise/progress screens, measured scope/cap and trust
radius unchanged. The independent auditor still checks the original problem.
This recorded repair generation adds no adaptive solver, warm start, new
physical parameter or dependency; ADR0465 separately changes joint-open discovery.

Replace both uses of the diagonal test's unrelated coordinate/norm tolerance
with the same independent analytic helper. Preserve all four objective scales
and the existing stronger exact objective-gap requirement. With d0=z0+1 and
d3=z3+1, the true gap from the known optimum f*=1/4 is

```
D = (d0+d3)/4 + (d0*d0+z1*z1+z2*z2+d3*d3+z4*z4+z5*z5)/8.
```

Require exact represented trust/response feasibility and
`0 <= D <= Fraction(certificate.gap_fraction) < 1/10**10`. Reconstruct the
reported objective and lower bound independently, and reconcile fine/coarse
norms with the independently rounded affine residual through adjacent-float
squared intervals. The analytic dual witness proves the known optimum; no
production `passed` flag substitutes for it. Reject a one-ulp infeasible bound,
a feasible but suboptimal point, inconsistent norm and false-zero-gap receipt;
accept a feasible nonzero null coordinate. No skip/xfail or larger arbitrary
point tolerance is introduced.

Add the exact saved numerical-operand projection and high-multiplier regression.
Authenticate the saved historical refusal separately, instead of requiring a
new platform to reproduce historical optimizer words. The scalar quadratic
regression uses an independent exact-sign rational bracket around its cap
root and an objective lower enclosure, not an unrelated point-to-root tolerance.
The closed coarse-cap regression preserves the separate closed-block behavior.

## Alternatives, evidence and limits

Leaving the open cushion unchanged reproduces the saved obstruction. Blind
optimizer retries with identical inputs do not address it. Loosening the exact
gap, accepting solver success, changing physical tolerances or automatically
buying more probes are rejected. A general adaptive-margin algorithm is not
needed for this measured defect.

The saved Mac candidate has gap 1.8173116526387276e-9 under the same 1e-7
threshold; the Linux saved-input candidate also passes at approximately
1.8173116718299336e-9. Mac fine affine gains are 17.64011263847351 m and
0.40823718820562065 m/s; they are forecasts, not physical improvements. The
position gain is only about 0.00885 m above the unchanged five-noise floor.
The uncertainty envelope remains empirical and is not a curvature bound.
A more extreme retained scalar case still refuses at about 4.4998e-7;
a fixed cushion is not a universal convergence guarantee.

Meaningful revised regressions on old source produced two failures and one
unchanged closed-cap pass; candidate version03 passed all three. Independent
Fraction and exact-sign checks cover the saved inputs, scalar family, portability
revision and all 48 diagonal receipts. [Integrated canonical focused checks](experiments/0464/evidence/integrated-focused/focused-01/stdout)
passed 60 tests in 0.51 pytest seconds; actual wrapper monotonic elapsed was
0.6233090829919092 s, wait4 CPU 0.646372 s and maximum RSS 86,179,840 bytes.
Integrated Ruff passed. These are focused results, not a complete qualification.
All earlier failed/limited attempts and original artifacts remain retained.

The final `b3e90d2a…` generation passed [112 affected focused tests](experiments/0464/evidence/final-focused/focused-02/stdout)
in 61.33 pytest seconds; actual wrapper monotonic elapsed 61.456564042 s,
wait4 CPU 61.389708 s. Final Ruff also passed. The saved-parent retry subsequently passed: outer actual wait4 raw0/exit0,
568.9818862089887 monotonic s,568.902642 CPU s,1,723,744,256 bytes maximum RSS
and empty stderr. Its internal recorder reports568.2461271670036 elapsed s and
568.167998 CPU s; the scopes are distinct. Neither result constitutes complete
qualification or actual science. The [independent final source/API review](experiments/0464/evidence/independent-oracle/source-api-review-05.json)
pins both changed production files and181 unchanged sources without relaxing
hash, physical, owner, claim or audit gates.

The [prior four-file numerical/test scope](experiments/0464/evidence/prior-db6-generation/files/source-scope.json)
is one production constant, the analytic test update, one new regression file
and its saved operand fixture. That generation changed one production module. The [final six-file scope](experiments/0464/evidence/integrated-current-files/source-scope.json)
adds the narrowly scoped seed remedy and evidence-bearing coordinate handoff
regression; only optimization.py and seed.py differ among 183 production files,
and the other 181 are unchanged. Fresh full portable/live/source/native
qualification must bind this final183
inventory; ADR0462 Q `26aeb75f…` cannot authorize this source. After fresh Q,
publish, verify actual remote and actual hosted CI, perform zero-arc scientific
preflight and immediately continue a distinct admitted episode from the checked
scoped parent under the standing grant. Do not repeat its 12 measured probes
without a measured reason or restart consumed `scoped-01`. Revisit the numerical
method if the unchanged certificate continues to refuse; any scope expansion
still requires its scientific contract.

## Actual pre-full cold and frozen-proposal checks

The [retained pre-full packet](experiments/0464/pre-full-checks/result.json)
preserves the actual three cold processes: static/propose/check each exited0
with raw status0 under their mode-specific import guards, unchanged183-source
inventory and zero physical integrations or claims. The saved proposal has
exact certificate gap1.8173116526387276e-9, zero primal violation and passing
unchanged tolerance1e-7; it remains a restricted affine forecast.

The separate maintained-store frozen-proposal verifier passed actual
`prepare_initial_action` and recursive seed reconstruction without an optimizer
or native dispatch. Its outer wait4 receipt is exit0/raw0,353.770678624991
monotonic s/353.712444 CPU s/1,592,377,344B maximum RSS/empty stderr. The
initial state/source/runtime stayed exact. Independent rational arithmetic
reconstructs the certificate and raw solver ledger; this admits the saved
proposal for qualification, not execution or physical progress.

## Interrupted full and prospective successor

The183-source `b3e90d2a…` frozen full passed12711 portable tests,53 historical
skips and532 deselections in14078.49s. Live was terminated before its terminal
verdict; `make` retained `test-live: Terminated:15`, and the observer's actual
worker wait status is15/returncode-15. Targeted OS evidence records loginwindow
requesting attributed-service removal, then launchd SIGTERM to observer7349,
its cancel handler and forwarded termination of worker7354. The upstream cause
of loginwindow's request remains unknown. No final `result.json` or `after.json`
was produced, and no complete full/Q success is claimed.

A distinct quiescent preservation snapshot matched the original before snapshot
exactly:9804 checkout files,183 sources, index, runtime, external inputs and
permanent claims. The temporary caffeinate job exited and its assertion/job
cleanup passed with actual exit0/raw0. Original logs/fixtures/cancel/owner proof
remain preserved. [ADR0465](0465-select-e47-pareto-gains-with-conic-certificates.md)
now supersedes prospective joint-open selection under the new user plan; the
old frozen proposal is held. A changed selector requires fresh qualification,
including an owner-attribution/lifetime proof beyond PPID/coalition separation.

## Custody and current status

The [retained member manifest](experiments/0464/evidence/retained-members.json)
pins compact primary CI logs/artifacts, all requested scale/platform records,
failures and cleanup, independent calculations, original/candidate raw numerical
returns, scalar stress and revised red/green regressions, both prior and final integrated file scopes,
focused logs and the genuine failed admission/remedy regression and [actual checkpoint publication proof](experiments/0464/evidence/checkpoint-publication/published.json).
Original absolute identities are preserved. Environment/cache directories and
whole old-source/qualification trees are not duplicated. The failed download's
original signed-URL stderr stays external; only its [redacted copy](experiments/0464/evidence/ci755/quality-artifact.zip.stderr.redacted.txt)
and [redaction descriptor](experiments/0464/evidence/ci755/download-error-redaction.json)
are published. Provenance hashes preserve the distinction from original bytes.

This ADR records implemented numerical/test and handoff repairs, not complete
qualification, CI success or a physical outcome. First accepted T2 position
8,847,136,868.446993 m, speed 15.090393837281411 m/s and reserve
159.93371319719733 kg remain unchanged; global radius 1.5 and measured scope
3/4/6 with cap 0.125 remain. E47 totals stay 13,208 new arcs, one accepted
correction and zero physically rejected correction T2s. Campaign/E47.7/M3/task
3.9, successor correction, actual unreset orbit, closure and physical validation
remain open. The explicit user grant requires continued work after qualification,
without another approval, arbitrary iteration quota or periodic schedule.
