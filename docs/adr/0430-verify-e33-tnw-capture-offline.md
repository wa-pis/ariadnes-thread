# 0430 — Verify the E33 fixed-seed path and TNW capture offline

Date: 2026-12-21 (Europe/Samara)
Decision status: accepted — retain scoped artificial qualification of ADR0429
Implementation: artificial, portable and live regressions complete; native capture binding blocked before dispatch
Scope / milestone: E33.9 offline in M3
Reviewed base: `4176407ff1fdd64241daf297bb401ef00fd08de7`
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-selected-e33-physical-seed-and-capture-the-first-tnw-refusal), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; records the implementation of [ADR0429](0429-design-first-e33-physical-trial.md).

## Context and decision

The original M2 archives identify `d0004-t0001`. They cannot furnish a
native TNW witness or M3 trajectory. Reuse the production guidance basis
and fixed-origin runner with an optional recorder; keep the existing
artificial-only ADR0425 receipt unchanged. An observation after unwind
could miss the exact operands; applying a local origin offset to states
already reported in SSB would change the guidance experiment.

The [private admission](../../src/space_nav/research_e33/admission.py)
authenticates six fixed bytestring roles, all four candidate records and
the normalized scenario and ordered kernels. It freezes one seed after
an injected **artificial** resource receipt and independent geometry and
chart checks. It refuses to admit a native resource receipt. No new
ephemeris, search or optimizer supplies any of these inputs.

The [collector](../../src/space_nav/research_e33/trial.py) uses a
single-use campaign and an explicit evaluator. It checks T2's guarded
boundary evidence and fixed-origin scope, then selects the one common
Mars phase from T2 and evaluates T3 with the unchanged seed. A terminal
miss alone does not block T3. The independent
[trial auditor](../../src/space_nav/research_e33/audit.py) recomputes
agreement, closure and mass/handoff checks from the stored words, and
replays the phase trace. Exact coepochs rely on the retained native
equality receipts, not on reconstructing native time from UTC or a
rounded callback label. The evidence reports each decision separately.

The [recorder](../../src/space_nav/research_e33/tnw_capture.py) binds after
the addressed fixed origin and coupled settings exist, before dispatch.
It requires the independently pinned qualification identity and actual
origin/SSB getter proof. The first eligible refusal consumes the single
publication attempt even if the no-replace write fails. The original
exception chain, basis refusal and partial boundary evidence are
separate from file publication. The
[witness auditor](../../src/space_nav/research_e33/tnw_audit.py) uses
independent arithmetic and checks the raw words, trace, origin, ordinals,
scope, cause and digest; it never imports the recorder or guidance
builder. A completed armed run reports no observed refusal. Missing,
corrupt or unverified witness evidence is not a reproduced refusal.

## Evidence and limits

- Pinned CPython 3.12.14 Conda environment. Focused offline checks:
  **110 passed, 2 live deselected**. This includes admission tamper
  cases, cold audit, real callback/install/origin wiring with fake
  dispatch, repeated callback labels, original error/read parity,
  consumed I/O failure, closure and miss, and coepoch refusal. In the
  artificial radial case the independent auditor reproduced the
  `separation` refusal at ordinal 1 even though both callback labels
  were the same. Corrupt witness bytes preserved the first error and
  yielded incomplete capture.
- The canonical portable run was stopped at **6,476 passed, 14 skipped,
  508 live deselected** with no failures reported before interruption
  (36 min 19 s). Full portable qualification was still open at that point. The earlier
  scratch-checkout run was invalid for cold import tests: isolated
  processes resolved the editable package in the canonical checkout,
  which produced source-inventory mismatches. Ruff, link/diff checks
  and strict OpenSpec passed.
- At the offline checkpoint, native getter semantics, live qualification
  and E33.10 were still pending. No SPICE, integration, or scientific
  candidate trial was run in that phase.
  No claims about physical closure, numerical convergence, mission
  safety or M3/task 3.9 completion follow from the artificial evidence.

## Full portable regression — 2026-12-21

One unsharded `pytest --offline` run on revision
`4560cbfadf5ef8e1b56c6d0bd44577ee2f1be987` completed in the pinned
CPython 3.12.14 Conda environment. It ran from the canonical checkout,
clean at the same revision before and after. The [qualification
receipt](experiments/0430-e33-9-portable-qualification.json) records exit
code 0 and **10,830 passed, 42 historical replay skips and 508 live tests
deselected** in 56 min 43 s. The JUnit result has 10,872 distinct test
cases and agrees with the terminal summary. The earlier interrupted
run remains separate evidence. Per-test temporary paths were kept on
failure only to limit disk use; the selection was unchanged.

The actual native origin and getter semantics, armed capture on a
controlled fixture, native result custody and required live regression
were still separate gates. This run did not use SPICE, integrate a
trajectory, or execute E33.10. No physical closure or safety claim follows.

## Native qualification — pre-dispatch getter refusal

The controlled synthetic fixture used the actual E33 recorder, shared
powered-arc construction, TudatPy engine and nonzero stationary origin.
It used a constant synthetic Moon ephemeris and no candidate state or
SPICE queries. At the point where the recorder requests its binding
proof, the native SSB/J2000 origin and the coupled **local** initial
translation match the fixture exactly. The reference Moon ephemeris
is readable. The actual `Spacecraft.state` and `Moon.state` getters
both raise `TudatError`: they are "only valid during a propagation."
The [receipt](experiments/0430-e33-9-native-gate.json) preserves both
responses and the first exception. No arc was dispatched, no witness
was published and no TNW basis refusal was observed.

This result isolates the unmet gate: the current binding requests
runtime getter evidence before TudatPy initializes those getters.
Reading the ephemeris or copying the configured state would not prove
what the callback sees. The existing refusal was preserved; armed versus
disarmed native parity and the cold audit of an actual native witness
were not reached.

The full unsharded local live regression passed all **508 tests** on
`b60421e`, with no skips or failures. This includes the existing native
fixed-origin guidance controls during propagation with capture disarmed.
Those checks cannot substitute for qualification of the armed binding.
The portable test sources and model are unchanged. E33.10 did not run.

Before another controlled attempt, design how to prove configured
origin and local state before dispatch, and prove the real getter frame
at a native initialization point where the getters are valid, before
any armed witness is accepted. Keep the two claims separate and refuse
on missing or inconsistent evidence. No change to the model, tolerances
or capture acceptance is made here.
