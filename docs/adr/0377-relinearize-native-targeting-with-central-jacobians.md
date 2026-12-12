# 0377 — Relinearize native targeting with central Jacobians

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within the renewed six-hour research authority
Implementation: E26.2 qualified; 127 targeted/8981 portable/413 live, Ruff PASS; E26.3 consumed as partial evidence in [ADR0378](0378-record-bounded-native-central-targeting.md)
Scope / milestone: M3, one nonlinear research campaign; no production adoption
Base revision: `a97730e97209c80edcfc385774a3cddacb19a211`
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e26-native-central-relinearization), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-relinearize-native-targeting-with-fixed-central-probes)
Supersedes / Superseded by: none; earlier episodes remain consumed and immutable

## Question, evidence and constraints

Can one nonlinear native solve with freshly measured central Jacobians move the
E25 command toward the fixed terminal state, and does its returned command meet
the unchanged terminal and numerical confirmation gates?

[ADR0307](0307-diagnose-saved-xtol-stop.md) found six tail directions with predicted
cost decrease but measured increase in the old one-sided TRF experiment. Its
`xtol` stop occurred far below its work caps. Increasing that cap alone does not
address the observation. [ADR0376](0376-record-first-prospective-central-command-progress.md)
demonstrates one useful prospective central-model step, with cost quality
0.9931723636812329, but still 115000040.25452517 m / 5013.402742046909 m/s miss.
Neither observation proves a derivative bound or fixed-target reachability.

The user explicitly resumed autonomous research after E25. The original window
ends 2026-12-12 18:05:31 Europe/Samara (14:05:31 UTC). Routine design,
implementation, qualification and one identified execution are authorized within
this contract. Fixed physical inputs, scientific gates and consumed episodes
cannot be changed by this authority.

## Options and decision

Choose one `native-trf-central-full-v1` campaign. A full-native SLSQP alternative
adds objective/constraint callback management without addressing derivative
measurement better. A handwritten trust-region solver adds unnecessary method
code. Another affine h/4 episode or the old one-sided TRF restart would leave the
diagnosed issue insufficiently tested.

Use the installed SciPy 1.17.1 `least_squares` once, with a callable central
Jacobian and its existing adaptive TRF globalization. The
[pinned API source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/least_squares.py)
supports a callable Jacobian; numerical probes inside that callable do not count
as solver `nfev`, so actual native work needs a separate cap. Inspect and pin the
installed source during qualification. A solver termination remains distinct from
terminal closure, including a callback stop or `xtol` success.

| Fixed item | Contract |
| --- | --- |
| Seed | Exact E25 proposal parameters and delivered controls, not an inverse reconstruction or best probe. |
| Seed evidence | `0376-prospective-trial-evidence.zip`, SHA256 `c303746b6ec17b8fc6a003e28c9bb4cb696054dbaa564a8a9b95fe103dda2909`. |
| Original inputs | `0363-sensitivity-evidence.zip`, SHA256 `14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375`; use its unchanged original native input bundle. |
| Physics | Same M2 candidate, initial/target states and epochs, spacecraft, forces, kernels and nominal/tighter numerical profiles. SI, SSB/J2000, TDB seconds since J2000. |
| Free variables | The original four TNW angles and two coupled duration fractions only. No free date, phase, mass, plane, force or target. |
| Solver coordinates | Original chart parameters directly; residual scales `(1000,1000,1000,.01,.01,.01)`. No old 600-second column scaling. |
| Solver recipe | `trf`, dense `tr_solver='exact'`, linear loss, `x_scale=(.25,.25,.1,.25,.25,.1)`, `ftol=xtol=gtol=1e-8`, `max_nfev=40`, no restart or multistart. |
| Differentiation spans | Fixed absolute original E22 full spans: `abs(h_hex[i])`, with axis 1 replaced by `abs(u16_hex)`. They differentiate the model; they are not a fixed step box. |

## Central batches, search and selection

Freeze a broad inset of the original physical chart, not a local h/4 box. For
each axis set the lower bound to `nextafter(float(L+h), +inf)` and upper bound to
`nextafter(float(U-h), -inf)`, forming `L+h` / `U-h` exactly before the one float
round. Preflight all 64 corners for canonical angles, positive burn/coast,
representable event epochs and strict dry-mass feasibility. These checks do not
prove collision freedom; actual native guards remain authoritative.

At each Jacobian center, use the already completed matching nonprobe objective.
Preflight all twelve ordered axis 0..5 plus/minus probes before dispatch. Form
each parameter as exact center +/- h followed by one nearest-even binary64 round.
All other words remain fixed. Measure twelve fresh native objectives and form
each column as exact `(r_plus-r_minus)/(x_plus-x_minus)`, rounding once to float.
Record exact offsets, matrix words and row IDs. Do not silently shrink, clip,
wrap, use a one-sided substitute or reuse an incomplete column.

Before each nonprobe native trial, freeze the prediction from the latest complete
central batch and its actual delivered displacement. If none exists, retain a
null prediction with reason. Record this as an independently checked secant-model
diagnostic, not SciPy's unlogged internal quadratic model or trust-region ratio.
Internal valid trials may trade position against velocity or fail local progress;
retain their signed outcomes. Invalid domain, mass, epoch, collision, nonfinite
or native work stops immediately, without an invented penalty residual.

Record every objective and accepted-iterate callback. A callback may stop only
after an accepted nonprobe point meets nominal terminal limits; preserve SciPy's
actual callback-stop status. Select only the optimizer-returned command joined
to its last matching completed nonprobe row. Missing return, a native/budget
failure or an unmatched return permits no fallback to a best probe or callback.
Best measured probes are recorded separately and never selected.

## Independent result and scientific decisions

First replay E25 under the admitted nominal model and require exact saved state,
residual, scaled-residual and mass words before the solver. After a normal solver
return, freeze and repeat its command nominally, replay the selected prediction's
center if one exists, and replay the E25 seed last. Require unchanged nominal
replay gates of 10 m / 0.0001 m/s / 1e-6 kg. Compare the selected repeat against
its original complete row; retain the exact delivered commands and mass ledger.

Reconstruct local predictions and signs independently with Decimal90. Preserve
the original local progress criteria: actual reductions >0.001, quality ratios
>=0.25 and both actual SI blocks nonregressing against both corresponding local
center baselines. The final center replay supplies that second local baseline.
Global improvements against the two E25 seed baselines are reported separately;
never divide a global seed reduction by an unrelated local predicted reduction.
Absent/nonpositive prediction means null ratio with reason, not a fabricated pass.

Only if the returned nominal repeat closes, evaluate the same frozen command
with the existing tighter profile. A confirmed research closure requires both
profiles <=1000 m / 0.01 m/s, all four boundary differences <=10 m / 0.0001 m/s /
1e-6 kg, valid mass/coast/event ledgers, final resource verification and a passing
independent evidence audit. Keep closure, local usefulness, numerical comparison,
physical accuracy, continuous safety and M3 qualification separate. No operational
result or physical-accuracy claim is adopted by this experiment.

## Work, time, qualification and stop rules

At most one solver invocation, 40 nonprobe solver evaluations, 20 complete central
batches (240 probes), one initial seed replay and four reserved confirmation
objectives: **285 native evaluations / 855 attempted arcs**. Reserve confirmation
capacity before another trial or whole central batch. Count failed attempts and
partial arcs explicitly. Do not trust `nfev` as the native work count.

Use preparation <=120 s, shared physical collection <=1200 s, native phase
<=1320 s, independent offline audit <=60 s and inclusive parent <=1500 s. The
parent deadline is also truncated by the user's remaining window before dispatch.
E25 measured about 2.3–3.1 s per objective: 285 such observations suggest roughly
656–884 s, leaving measured planning headroom. This is not a runtime guarantee.
Native preparation, final resource reads, process startup, raw writes, audit,
actual stdout/exit/receipt readback and cleanup consume their declared clocks.

Reuse maintained `prepare_trial`, chart/domain checks, native three-arc engine,
process-group watchdog and active before-read parent watchdog. Leave E24/E25
behavior unchanged. Add one maintained solver, independent trace audit and cold
entry, not an archived adapter chain. Authenticate the two closed input capsules,
their context/seed/audit/receipt joins, current source inventory, the original 44
physical sources, 15 resources and four Conda records. Write every completed or
failed attempt durably before further work so a killed process retains evidence.

Before retained execution qualify the complete artificial cold path, real SciPy
call with multiple central batches, full 285-row data volume and caps, affine/
nonlinear/zero/cancellation/rounded-offset oracles, bounds and unavailable probes,
seed/return/prediction provenance, mass/settings/count/clock/finalizer failures,
partial output, callback stop, false solver success and independent audit. Then
targeted tests, frozen full portable/live checks, Ruff, strict OpenSpec and push.
Test injection is at the evaluator/data boundary; no preloaded-module shortcut.

Consume one E26.3 only after qualification, fresh input/resource admission and
sufficient remaining window. Stop at first failure, exhausted budget or completion;
retain raw return, first error, best observations and all partial evidence. No
fallback, automatic retry or second seed. An unclosed result is not infeasibility.
Further numerical work needs a new bounded hypothesis under the renewed authority;
a fixed scientific-contract change, missing access or deadline pauses automation.

## Verification and revisit conditions

Three independent read-only reviews support central relinearization, original
physical checks and separate local/terminal classifications. Design preparation
performs no new point, optimizer, native call or SPICE query. Check links, source/
evidence facts, unchanged history, diff and strict validation before committing.
[Design verification](experiments/0377-design-verification.json) records these
checks and installed SciPy source identities; runtime tests are not repeated for
this documentation-only stage.
Implementation and E26.3 results remain unverified until their stated checks pass.
Success would establish one confirmed fixed-model research trajectory; failure
would identify this bounded method's observed limitation, not settle reachability.

## Implementation qualification

The three maintained modules implement one native solver, separate Decimal90
trace auditor and actual isolated solve/audit entry. Original E24/E25 and the
44 pinned physical sources remain unchanged. No archived implementation executes.
The original0363 and exact seed0376 capsule inventories, actual cold receipts,
source/factory/SciPy identities and context joins are checked before dispatch.

[Qualification record](experiments/0377-qualification.json),
[closed source/test/check evidence](experiments/0377-qualification-evidence.zip),
[targeted log](experiments/0377-targeted-tests.log),
[full log](experiments/0377-required-tests.log) and
[independent review](experiments/0377-independent-review.json) pin all six new
source/test files. 127 targeted, 8981 portable and413 established live
checks pass;42existing exact-archive checks remain opt-in. The required full
command exits0 in 1019.304s with identical before/after HEAD,
status, diff and hashes of every tracked/untracked nonignored checkout file.
No documents, staging or source files mutate during this full qualification.

Manufactured checks include a real SciPy nonlinear solve with several fresh
central batches, the actual cold-process entry and independent auditor, full285
rows/855 arcs/20-batch data, exact asymmetric rounded offsets, zero/cancellation,
returned-versus-probe joins, both center baselines, exact gate boundaries,
conditional tighter/four-boundary agreement, failed partial native work,
unrepresentable event epochs, dry mass, clocks, resources and durable I/O.
Atomic exclusive fsynced snapshots preserve each attempted/completed work item;
late source/readback failures retain raw evidence and never promote closure.

The live lane verifies established native/SPICE boundaries, not E26.3. No new
retained E26 optimizer, physical candidate or scientific propagation was run.
[Implementation document checks](experiments/0377-implementation-verification.json)
cover links, source/evidence/history preservation, diff and strict validation.
After qualified push and fresh resource/window admission, the existing authority
permits one identified E26.3; its scientific result remains unverified.
