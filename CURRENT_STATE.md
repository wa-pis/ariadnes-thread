# Current State

Updated: 2026-12-16 (Europe/Samara). Keep under 60 lines.

## Latest software result: step-only successor qualified, not run
[ADR0408](docs/adr/0408-design-step-only-precision-continuation.md), E29.37,
implements explicit T3 dispatch through the existing shared engine and CLI.
T3 halves T2 initial/max steps with identical T2 tolerances, physical inputs and gates.
Authenticated T1/T2 import needs zero native calls; future fresh T3/repeat is
only two evaluations/six arcs. Legacy recipes/admission and unqualified P3 stay separate.
Native-Time accepted-step evidence, cap activity and actual delivered-target misses
are independently checked; actual retained T3 behavior remains unknown.

[Qualification](docs/adr/experiments/0408-step-refinement-qualification.json):
10521 portable / 42 existing historical skips / 486 live PASS;
2302 checkout files frozen; 3963.623824 s. Global Ruff / strict OpenSpec / diff PASS.
Measured base `da5cb55`; exact implementation bytes pinned in qualification.
Artificial native oracles: 73 PASS; focused portable: 191 PASS;
final auditor/cold campaign: 121 PASS. Ceiling oracle uses a 21600.25 s
zero-RHS coast at epoch zero and retained-scale epoch, with T2/T3 caps 5400/2700 s.
Original analytic/time bounds, 72 runtime sources, 40+3+1 ancestry and input pins verified.
[Static admission](docs/adr/experiments/0408-step-refinement-static-admission.json)
checks the final qualification against actual saved parents without science.
Earlier interrupted qualifications and cleanup inventories remain in the
[evidence capsule](docs/adr/experiments/0408-step-refinement-qualification-evidence.zip).

## Scientific result remains ADR0407
[ADR0407](docs/adr/0407-retain-contracting-constant-origin-observations.md):
T0/T1/T2 exact repeats and contraction, but T1–T2 coast/arrival speed disagreement
0.000247731/0.000143216 m/s still fails the original 0.0001 m/s numerical gate.
T2 actual delivered-target miss remains 7353563.766 m / 20.460915 m/s;
final mass 500.0020467714661 kg (about 2.047 g above dry mass).
No retained T3, replay of retained T0/T1/T2 or new mission optimization/calculation.
Required live qualification includes existing real SPICE parity tests.

## Next and authority
E29.38 remains unstarted and requires explicit retained-run authorization,
fresh pinned admission and the qualified push. No automatic T4/P3 or failed retry.
If unsupported/noncontracting/still failing, diagnose a fixed-entry coast before subdivision.
Original 1000 m / 0.01 m/s closure gates remain; model/science/safety flags false.
M3/task 3.9 open. Numerical consistency is not physical accuracy or feasibility.
User removes research quotas; automation ariadna-m3 PAUSED; continue here.
No physical/new-candidate, ML/later-milestone/UI expansion. Commit/push verified stages.
