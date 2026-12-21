# 0432 — Qualify E33 native ignition and the isolated trial entry

Date: 2026-12-22 (Europe/Samara)
Decision status: accepted — implement ADR0431 and admit the isolated ADR0429 trial recipe
Implementation: qualified at the source inventory in the receipt; retained trial not started
Scope / milestone: E33.9 native qualification; E33.10 remains one separately recorded attempt
Measured base revision: `aeb4df5f3b97bc1651543b0edad7e6633154bb02` plus exactly the source bytes in the [qualification receipt](experiments/0432-e33-native-qualification.json)
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-check-the-selected-e33-physical-seed-and-capture-the-first-tnw-refusal), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e33--screen-saved-m2-alternatives)
Supersedes / Superseded by: none; implements [ADR0431](0431-bind-e33-getters-at-native-ignition.md) and preserves [ADR0430](0430-verify-e33-tnw-capture-offline.md).

## Context, options and decision

The real runtime getters are unavailable until Tudat has initialized the
coupled arc. Keep the existing arithmetic and check the first finite
readback against the pre-dispatch proof and schedule, rather than
substituting config states or performing a warm-up propagation. Require
the native v2 receipt and original exception; accept the earlier v1
receipt only for the existing artificial role.

Use one private isolated entry and a separate cold auditor. Authenticate
the exact Conda runtime, source files, pushed qualification and saved
archive before entering native preparation. Check the original kernel
order and full SPK positional chains, IAU text PCK rotations, exact
harmonic coefficients, collision resource, SRP and relativity. Cross-check
the two actual geometric state queries with a separate direct CSPICE call
within 1 mm and 1 µm/s. Take epochs from the archive and keep the original
candidate, mass, controls recipe, model and numerical thresholds. Consume
one output directory; keep the request, process exit or signal, raw stderr,
first error, completed profile rows and trial evidence. No repeat on failure.

## Evidence and consequences

- Four actual armed/disarmed native T2/T3 cases completed with exact
  state and direction parity; four deliberate radial counterparts
  retained matching native refusal and an independently replayed sidecar.
  The controls use a distinct artificial environment, without candidate
  propagation. Failure, mismatch and missing startup proof controls
  stop before attestation; a fresh child and offline auditor retain the
  resource refusal and reject tampered process evidence.
- The real resource-only check authenticated all 13 ordered kernel
  files and froze the independent geometric input states and deterministic
  seed. No candidate arc was integrated by that check.
- Frozen full test results: 10,835 portable passes and 42 historical skips; 517 live passes and 0 skips. Ruff and strict OpenSpec passed.
  Before/after source and runtime inventories matched. The test/manifest
  receipt SHA-256 is `5e1351dc67fa4a14739c24e1b41ded1faf2e017b70fb20cb496d04c0f0eca073`.

For E33.10 the worker may dispatch at most one T2, with one T3
conditional on a valid completed T2 and common phase. The subsequent
cold audit reads files only; any missing or inconsistent evidence
leaves the associated gate open. This qualification by itself establishes
neither trajectory agreement nor physical closure.
