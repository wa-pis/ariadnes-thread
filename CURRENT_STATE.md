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

## Next: prospectively qualify one further supported precision level
Contraction supports one further unchanged-command/three-arc precision question,
not an automatic unqualified T3/P3 or repeat of the consumed observations.
Define/qualify that successor before fitting or new native work. If unsupported
or contraction is lost, isolate coast integration using one identical saved
incoming state/epoch/mass before choosing short-segment refinement.
Current whole-route comparisons inherit different departure endpoints;
the first failing coast boundary alone cannot isolate local versus inherited error.
Computational checkpoints carry actual state/time/mass; they are not free route
corrections. Multiple shooting/physical TCM are not implemented by this campaign.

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
