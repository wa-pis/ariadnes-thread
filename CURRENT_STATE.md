# Current State

Updated: 2026-12-18 (Europe/Samara). Keep under 60 lines.

## Current: fixed-origin cutoff test designed

[ADR0412](docs/adr/0412-design-fixed-origin-cutoff-state-coast.md) completes E29.42 (archive arithmetic and design only).
The old T2/T3 arrival-ignition gap was 20.617568826 m / 0.000978752813306 m/s.
At departure cutoff the saved states differ by 0.612 mm / 0.460 µm/s and
−1.146e-10 kg (T3 minus T2 for mass). The signed decomposition leaves a
20.744876434 m remainder from the fresh common-entry T3 to the archived T3.
That remainder mixes the cutoff, origin and execution history.

[ADR0411](docs/adr/0411-retain-common-entry-t2-t3-coast-result.md) records the
one authorized E29.41 pair on `3265c25`: exact T2 replay and coeval T3−T2
of 0.127734865835 m / 6.10216014072e-06 m/s / 0 kg. All local gates and
independent saved-only checks passed; no whole-route or closure verdict.

Next: E29.43 qualify two roles with the same T3 recipe and fixed T2 origin.
A must replay the retained common-entry T3 exactly before B switches to
the saved T3 cutoff, re-expressed exactly in the same frame. E29.44 requires
separate retained authorization after qualification. No run is queued.
Automation PAUSED. M3/task 3.9 remain open. No changed resources, physics or gates.
