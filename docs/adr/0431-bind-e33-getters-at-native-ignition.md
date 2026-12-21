# 0431 — Bind the E33 getters at native ignition

Date: 2026-12-21 (Europe/Samara)
Decision status: accepted — separate native settings from runtime getter evidence
Implementation: [qualified in ADR0432](0432-qualify-e33-native-ignition-and-entry.md); original startup order observed with capture disarmed
Scope / milestone: E33.9 native qualification and the E33.10 execution gate
Measured revision: `5efb34dc31dce4bbd47ac77d7a6c249006910fda`
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-selected-e33-physical-seed-and-capture-the-first-tnw-refusal), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Amends [ADR0429](0429-design-first-e33-physical-trial.md) only for the native binding sequence; preserves the [ADR0430 refusal](0430-verify-e33-tnw-capture-offline.md#native-qualification--pre-dispatch-getter-refusal).

## Context and options

ADR0430 verified the actual stationary origin and coupled local initial
state. It could not read either current-state getter before propagation.
TudatPy defines [`Body.state`](https://py.api.tudat.space/en/latest/dynamics/environment.html#tudatpy.dynamics.environment.Body.state)
as a runtime state in the global frame, separate from the ephemeris.

The [controlled startup observations](experiments/0431-native-startup-observations.json)
cover T2/T3 and both named powered arcs, each for 0.125 s with a synthetic
constant central ephemeris. These are native calls through the shared
entry with capture disarmed and a passive readback around the callback;
the inputs are not the retained candidate. On each arc, two early
callbacks had a NaN epoch and unavailable state. The first call with
readable states had the ignition label and both expected six-state
vectors bit for bit. An earlier diagnostic that assumed ordinal 0 did
not produce a readback. The fixture establishes an observation point,
not armed-capture parity or a fixed count of startup callbacks.

Keep the pre-dispatch checks which are observable before dispatch.
Reject substituting configured or ephemeris values for the actual
runtime getters. Reject a throwaway propagation to initialize the
environment: it would make the instrumented entry differ from the
candidate's first and only execution.

## Decision and rationale

1. Before dispatch on each powered arc, verify the installed engine
   claim, source and qualification identities, actual stationary
   SSB/J2000 origin, coupled local initial state and its canonical SSB
   reconstruction. Freeze the named central body's independent
   geometric SSB reference at ignition. This proof declares a pending
   runtime binding, without reading either current-state getter.
2. On the first finite callback with both validated raw states, use
   those existing operands. Before entering the basis builder, compare
   the callback's epoch label and both states bitwise against the
   pending proof. A successful comparison binds that invocation,
   including its ordinal, with no second getter read, state rewrite
   or add-back. The label is a startup attestation, not a native
   accepted-step key. Nonfinite startup probes retain legacy guidance
   behavior and cannot attest or publish. Do not expect any particular
   startup ordinal. An early finite invocation with invalid getters
   or a mismatched attestation refuses this scope; its failure cannot
   be cured by a later invocation. A successful native return with
   no attestation also refuses the arc.
3. Only this initialized binding permits the original basis trace and
   the exclusive first eligible refusal sidecar. A first-call basis
   refusal is eligible when that same call attests its states. Keep
   original arithmetic, thresholds, failure precedence and first
   publication consumption. Missing or failed attestation is binding
   evidence, not a basis witness. Coast remains disarmed. Version the
   native evidence; retain the old artificial bindings and their audit
   support. Cold audit checks the startup identity, exact operands,
   chronology, and all prior replay/partial-result gates.

The user directed completion of E33.10. The retained experiment remains
one T2 and at most one conditional T3 on the exact ADR0429 inputs,
unchanged tolerances, no retry and no optimizer. No retained dispatch
until native geometry/force admission, armed binding, actual cold
runner, independent auditor and full test gates have qualified.

## Consequences and verification

Qualify the same entry in a fresh process on both named bodies and
profiles with a nonzero offset: compare armed and unarmed complete
arcs and deliberate radial refusals, using actual getters. Check
exact startup and result parity, fixed frame and threshold words,
failure/partial custody and cold replay of the witness. Synthetic
wrong state/epoch, missing attestation, bad identity and I/O controls
must refuse at the appropriate boundary. No startup count assumption,
witness on success, fallback, second trajectory solve or hidden
change to dynamics. If a valid qualified binding cannot be demonstrated,
stop before E33.10 and retain the failing case.

The controlled observations used no SPICE, no retained candidate state
and no armed capture. No E33.10 resources, seed or result were produced
by this decision. The observation does not establish physical closure.
