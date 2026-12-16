# Current State

Updated: 2026-12-16 (Europe/Samara). Keep under60 lines.

## Next: a better numerical representation, before fitting
The ADR0404/0405 fixed-point precision question is complete with noncontraction.
Design/qualify a constant inertial origin per arc through the same shared engine,
keeping force models/global environment/public states SSB/J2000 and all physics
unchanged. This is a numerical hypothesis, not a proved cause or ready method.
No unchanged P0/P1/P2 replay, P3 tightening or optimizer. No user decision pending.

## Latest actual result
[ADR0405](docs/adr/0405-retain-partial-precision-and-complete-observations.md),
[outcome](docs/adr/experiments/0405-remaining-precision-outcome.json) and
[evidence](docs/adr/experiments/0405-remaining-precision-evidence.zip): frozenc148336,
ownerexit0/303.840508s/nullerror; fresh4evaluations/12arcs plus savedP0 with0newcalls.
P1/P2 repeat exactly; separate8996 saved checks PASS,117protected paths and
2285checkout members frozen. Original failedP0/tuple loss remain unchanged.
Scientific noncontraction: d0 arrival81.520270m/0.001969709m/s becomes
P1-P2 arrival191.922975m/0.004949547m/s; coast178.480096m/0.008374748m/s.
Departure difference0.012576198m/5.232422e-6m/s already precedes those boundaries;
it does not uniquely isolate the cause. P2 target7353487.598m/20.463657264m/s.
No convergence or closure; do not treat smaller requested tolerance as truth.

## Qualified runtime and scientific gates
Current72 runtime sources unchanged from qualified [ADR0404](docs/adr/0404-qualify-fixed-point-integration-precision.md):
10349portable/42existing skips/434live/Ruff/strict; original42+2 numerical
ancestry, separate factory extension, sevenSciPy/15resources/fourConda exact.
Observer19 cold/static/Ruff PASS; no full repeat for unchanged runtime.
P0-P2 recipes qualified; P3 unqualified. All-four10m/0.0001m/s/1e-6kg agreement
and1000m/0.01m/s closure gates remain. Model/science/safety flags false; M3 open.
Numerical consistency is not physical accuracy, derivatives, feasibility or safety.
User removes research quotas; automation ariadna-m3 PAUSED. No physical/newcandidate,
ML/later-milestone/UI expansion. Commit/push verified stages and continue here.
