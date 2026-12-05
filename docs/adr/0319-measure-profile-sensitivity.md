# 0319 — Measure numerical-profile sensitivity once

Date: 2026-12-05 (Europe/Samara)
Decision status: E15 evidence accepted; new H/16 measurement proposed, not authorized
Implementation: one qualified tighter episode and one independent saved audit complete
Verification: actual receipts, source/input/resource identities and independent review
Scope / milestone: M3 finite-response research; no runtime adoption or F18 closure
Base revision: `6caca3905c7ec89e949a5bfd352764b12531937c`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-angular-response-and-numerical-profile-sensitivity), [design](../../openspec/changes/refine-physical-trajectory/design.md#angular-numerical-profile-proposal-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

The user approved the diagnostic existing tighter bundle on the same six commands
in [ADR0317](0317-separate-response-and-numerical-profile.md).
[ADR0318](0318-qualify-profile-comparison.md) qualified the adapter/auditor before
this one E15 episode. Physics,13kernels, spacecraft, initial/target states and
epochs, dates/phases/planes, solver settings and1000m/0.01m/s mission closure stay
fixed. Retained nominal0316 is used without repeating its propagation or audit.
Only the explicit diagnostic numerical bundle differs; it is not adopted as nominal.

## Options considered

- Repeat nominal0316, add scales/axes or restart optimization: excluded by the
  approved six-command contract.
- Execute the qualified tighter-only comparison with fresh admission and a
  separate saved audit: selected and completed once.
- Explain persistent span dependence by integration error alone, declare a better
  profile or continue the optimizer from these data: unsupported; do not infer it.

## Execution and verified evidence

Fresh file-based admission authenticated the exact qualified archive,13Python
sources plus the unchanged saved guard, raw0306/0316 inputs, six plan/control/hex
rows, production source/context, Conda records and15physical resources, including
13kernels. Recorded process preflight found no matching competing process. A separate prelaunch
review passed. Native rows used fresh environments and normally registered
standalone tighter runs, each1control/3attempted/3completed arcs, with all three
actual integrator-settings entries independently checked.

The single episode completed6objectives/18arcs in80.075730666s physical and
80.238417959s external, below120/180s. One independent Decimal60 saved audit passed
in0.064509167s external under60s. First/last tighter baseline state and mass are
word-identical: replay differences0m/0m/s/0kg. Full argv, stdout/stderr, first-error
and timing receipts are retained; both native and audit wrapper/child process
groups were recorded absent after return. Postrun source/input/resource hashes and resource mtimes match.
No retry, extra scale/axis, mixed-profile hybrid, cost model, optimizer or command
selection was executed. Qualified sources/guards were not modified.

## Observations and limited interpretation

The first tighter endpoint differs from retained nominal by326.785192402m and
0.00166500783523m/s, with mass difference−1.08457243186e-10kg. These cross-profile
values are outputs, not same-profile replay failures. All six signed state/mass
differences and profile-specific signed secants/remainders are retained.

| H/4 minus H centered-secant vector | Position norm (m/rad) | Velocity norm ((m/s)/rad) |
| --- | ---: | ---: |
| Retained nominal | 84,445,085.6707 | 12,554.5970364 |
| New tighter | 85,484,874.8136 | 12,554.8396808 |
| Tighter vector minus nominal vector | 3,327,679.05267 | 18.7057321036 |

The last row is the norm of the vector difference, not a difference of norms.
The changed bundle produces observable endpoint and finite-response differences,
but the H/H4 dependence remains in both profiles. This observation does not
exclude common numerical errors or establish nonlinearity as the unique cause.
Coefficients, tolerances and step controls changed together; the result cannot
isolate tolerance alone, identify the accurate profile, prove convergence or
bound a true derivative/physical error. No scientific accuracy threshold is added.

The tighter baseline still misses the target by115634364.07315864m and
5013.442684179249m/s, with final mass600.5947859205144kg. The unchanged mission
closure and admissible-command-pair goal remain unmet. F18, strict M3, independent
physical qualification,99% and mission safety are not established.

## Proposed next measurement and reserved decision

The smallest useful next question is: how does the componentwise centered-response
change D(H/16)−D(H/4) compare with retained D(H/4)−D(H), including separate position
and velocity norms? A third measured span adds information beyond the two retained
spans. It does not have a new pass/fail threshold for derivative accuracy or
convergence and does not by itself justify optimizer continuation.

Propose, without implementing, preparing real commands or running it:

- Use the original nominal profile and the same archived81 baseline, angle axis1,
  physical source/model/resources/vehicle/initial/target epochs and other five
  parameter words. Let H be the same signed saved increment used in0316.
- Freeze exactly four rows: baseline-first, x0+(H/16)e1, x0−(H/16)e1,
  baseline-last. Qualify actual rounded offsets/control/hex words; reject zero,
  collapsed, nonfinite or out-of-domain coordinates. Never assume rounded symmetry.
- Use each new first nominal baseline alone for its secant/remainder. Require it
  to replay retained0316 nominal baseline, and last to replay first, under unchanged
  inclusive10m/0.0001m/s/1e-6kg gates. No tighter-to-nominal replay gate is introduced.
- Limit a future episode to4objectives/12attempted arcs within unchanged shared120s,
  external180s and one60s independent saved audit. Keep fresh per-row1control/3+3
  arcs, complete actual nominal settings, mass/rocket/time/source ledgers, all logs
  and cleanup evidence, first-failure stop and no retry.
- After explicit approval, first minimally adapt and qualify the retained worksheet/
  auditor and four-row caps on manufactured data, review/check/commit/push; only
  then fresh exact admission permits one physical episode and one saved audit.
  No new profile, axis, optimizer, hybrid, Richardson estimate, command selection
  or adoption follows automatically. Do not repeat the successful H/H4 episodes.

This new scale is outside the completed same-six-command authorization in ADR0317.
Automation ariadna-m3 is PAUSED for the user's concrete decision to permit this
one additional measurement. Approval is not inferred from earlier automation or
tighter-profile approval. If declined, preserve E15 and select a different path;
never silently run another scale or substitute settings.

## Evidence, verification and consequences

[Result](experiments/0319-profile-response-result.json),
[full raw sources/inputs/logs/receipts/audit/reviews](experiments/0319-profile-response-evidence.zip)
and [documentation verification](experiments/0319-doc-verification.json) retain
identities, counts, timing, all signed outputs and separate dimensional norms.
Raw result SHA256:`03fd68662306e1220c98f0455ad8947de7d47bdbe106fb36c492e6f383030d02`;
audit:`61867c0b7a1f6a3ea68aacd9b1ac1e424e62ea523b898fc8eb892d9267813623`.
Independent exact-source/result and next-proposal review passes. Archive CRC/
manifest/pins, links/anchors, protected history, legacy file, diff, applicable
Ruff and strict OpenSpec pass. Runtime/tests/CI/dependencies remain unchanged;
portable/live pytest, earlier E14/E11/E12 qualifications and successful native
experiments are not repeated. Historical ADR/evidence and moon_to_mars.py are intact.
No H/16 plan arithmetic, implementation, physical execution or new SPICE query
for that proposed measurement occurred. Only the approved E15 six rows ran.
