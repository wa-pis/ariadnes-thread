# Current State

Updated: 2026-12-16 (Europe/Samara). Keep under60 lines.

## Latest result: numerical contraction, speed gate still fails
[ADR0407](docs/adr/0407-retain-contracting-constant-origin-observations.md) completes
ADR0406's once-only fixed-command T0/T1/T2 campaign on clean632f7bf.
6evaluations/18arcs,327.927090s owner; exact repeats at all three profiles.
105protected paths/2294checkout files unchanged, final resources verified;
complete qualified independent audit and separate saved-row Fraction review PASS.
T0–T1 arrival disagreement36.363615m/0.000947380m/s contracts to T1–T2
5.671821m/0.000143216m/s. Coast5.274429m/0.000247731m/s. Position/mass gates
pass; coast/arrival speed fails0.0001m/s, so point consistency remains false.
Qualified-floor ends the qualified ladder; it is not an arithmetic-floor proof.
T2 actual delivered-target miss7353563.766m/20.460915m/s;
final mass500.0020467714661kg (about2.047g above dry mass).

## Next: implement and qualify the step-only successor; no run yet
[ADR0408](docs/adr/0408-design-step-only-precision-continuation.md), E29.36,
fixes T3 at half T2 initial/max steps, identical T2 tolerances and original gates.
Import authenticated saved T1/T2/repeats with zero calls; future fresh T3/repeat
is two evaluations/six arcs, after exact-source/native/cold/full qualification.
Explicit ID dispatch prevents aliasing unqualified P3. Native-Time accepted-step
evidence must establish ceiling enforcement; actual ceiling activity is unknown.
Design checks: baseline hashes/runtime72, independent reviews, links/diff/strict PASS.
E29.37 implementation/qualification and E29.38 retained use unstarted; no new tests/runs.
If unsupported/noncontracting/still failing, diagnose a fixed-entry coast before
subdivision. Computational nodes carry actual state/time/mass, never free burns.

## Software qualification and preserved history
[ADR0406](docs/adr/0406-test-constant-inertial-origins-for-precision.md):
[qualification02](docs/adr/experiments/0406-fixed-origin-qualification-02.json)
10435portable/42historical skips/462live PASS,2292files frozen,3783.862235s;
globalRuff/strict/diff,105pure/44campaign and2450saved-static checks PASS.
Only two readers differ from Q1; other70runtime files and physical inputs match.
Exact72-runtime, original40+3numerical+1engineering, old69diff5/prior72diff8;
15resources/fourConda/sevenSciPy unchanged. Original Q1/manifest-admission
failure/full01/Darwin cleanup/Ruff attempts remain immutable.
[ADR0405](docs/adr/0405-retain-partial-precision-and-complete-observations.md)
preserves the older noncontracting SSB ladder; no new SSB replay occurred.

## Scientific gates and authority
Original1000m/0.01m/s closure gates remain; model/science/safety flags false.
M3/task3.9 open. Numerical consistency is not physical accuracy or feasibility.
User removes research quotas; automation ariadna-m3 PAUSED; continue here.
No physical/newcandidate, ML/later-milestone/UI expansion. Commit/push verified stages.
