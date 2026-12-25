# Saved-only review: practical continuation after E45

Scope: read-only repository/source/evidence inspection. No project, scientific,
native or SPICE imports; no tests, production admission/audit claims, optimizer
or propagation. Only stdlib JSON/hash/arithmetic was used. E45.3 remains a
prerequisite, not a result of this review. Repository: `/Users/agrudin/dev/my/ariadna`.

## Recommendation

Adapt E41's existing constrained affine SLSQP, separate frozen prediction audit,
two-block physical step admission and trust-radius logic. Start the new campaign
at the successfully rebaselined case30/31, using authenticated old response data
as an explicitly approximate chord/Broyden predictor. Do not spend 28 new full
forward ladders before trying a safeguarded correction. Keep numerical model
quality and current physical Jacobian rank as separate statuses.

The smallest useful implementation is a per-trial dynamic plan in the existing
E41 observation adapter, using a shared private forward-flight kernel derived
from E45. Keep the E45 selector, frozen plan, qualification and consumed claims
unchanged. A full branch cache, new optimizer, variational subsystem and cheaper
unqualified coast method are not needed for the first corrected trial. Add finer
prefix reuse only when actual E45/candidate measurements justify it.

## Authenticated observations

All 399 ADR0445 retention digests were independently hashed with zero mismatch.
The accepted case30 T2 seam is 14,393,288,539.423601 m /
978.8658704760733 m/s / 1.6484591469634324e-10 kg; cutoff reserve is
189.25153835915376 kg. Case31 T3 has 14,393,288,536.86498 m /
978.8658700196405 m/s / 1.9258550310041755e-10 kg.

Only node0 has a full paired-width response: resolved rank six, smallest singular
value 132369.49764139034, empirical floor 1701.3140463889854, scaled condition
682.1874386344722. These diagnose the previous center in the declared metric,
not the current center. Node1 at case30 retains seven complete perturbations:
all four departure-azimuth samples and elevation coarse plus/minus and fine plus.
Fine-minus elevation case39 is incomplete and has no residual or right half.
It cannot be filled with a one-sided substitute or reconstructed as a measurement.

The accepted normalized secant is approximately (-1,-1,+1,-1,+1,+1,-1).
The old fine matrix's vector prediction defect over that step was
70,719,217.3803873 m and 3.3908987674791513 m/s; actual *norm reductions* were
94.923847% and 100.721665% of prediction. These are different diagnostics.

## Minimal stale predictor

Use the existing normalized coordinates D=(1deg,1deg,10s,1deg,1deg,10s,1deg)
and residual row units (10m three times, 1e-4m/s three times). Separately update
the saved fine and coarse matrices using standard good Broyden:

    B_new = B_old + ((y - B_old*s) * s^T) / (s^T*s)

Here s uses the exact emitted continuous command differences; y uses the saved
signed residual difference between the two accepted centers. Preserve inputs,
formula, binary64 outputs and provenance so the independent prediction process
can reconstruct the update without optimization or propagation. Recenter the
affine residual at fresh E45 case30. Do not treat the E45 numerical baseline
shift as a new physical control secant.

Saved-only holdout comparison at node1 shows this Broyden predictor's local
vector-change errors are 8.4–15.6% in position and 16.3–21.6% in speed across
the seven complete perturbations. The old/current azimuth central columns
differ by 15.46% in gate-scaled norm; Broyden reduces this to 13.61%. This supports
testing a guarded coarse predictor, not precision closure. Replacing the complete
azimuth column with its authenticated current fine/coarse central columns uses
available information. The elevation coarse pair is an additional diagnostic;
its missing fine partner must stay explicit. Dual coarse/fine agreement alone
does not quantify staleness.

The approximate model needs its own admission/status field, not a fabricated
`current_rank_resolved=true` copied from node0. The existing numerical solve and
prediction arithmetic are reusable, but E41's hard requirement for 29 fresh
rows/rank six must be prospectively changed in the new campaign decision.
Qualify the new predictor on artificial nonlinear problems, model deterioration,
closed blocks and saved partial-stencil inputs. All original physical admission
and closure gates remain unchanged.

Every proposal still needs separate fine/coarse two-block prediction checks,
exact represented fuel/epoch/angle constraints and actual T2 propagation.
Accept only at the existing physical block criteria (closure, or >5 noise units
and >=25% of positive fine predicted reduction), positive reserve, eligibility,
mass/native/TNW/guard gates. Complete the exact accepted point's fresh T3/profile
review before further correction. Update the predictor only with accepted
fully qualified secants. No approximate matrix establishes target closure.

After inaccurate completed predictions, retain the rejection and contract the
trust radius. Refresh actual response directions when empirical prediction
quality no longer supports progress, a closed block is threatened, required
precision approaches the measured noise/model errors, or represented selection
stalls. A full central response is a scientifically justified escalation when
it resolves a demonstrated modeling/rank question, not an automatic per-center
tax. A measured fresh response is required before claiming current physical
rank. Native/guard/custody/profile failure stops for diagnosis, rather than
being assigned an objective value. Avoid iteration/time/native quotas.

## Exact dependency partition and topology counts

Controls: departure azimuth/elevation/duration; arrival azimuth/elevation/duration;
Mars cutoff anomaly. For the present topology, one forward profile is one burn,
24 day-coast segments and 4,373 transit-coast segments = 4,398 arcs. It has 4,395
whole-hour endpoints and two same-hour partial coast endpoints.

For 28 T2 central perturbations (four per control) with the baseline already
available:

| Work | New forward arcs under exact qualified reuse |
| --- | ---: |
| Departure azimuth/elevation/duration, twelve distinct prefixes | 12*4398 = 52,776 |
| Arrival angles and target anomaly, twelve probes | 0; baseline forward identical |
| Arrival duration, four probes within present final hour | 4 new partial-hour tails |
| Total | 52,780 versus naive 123,144 |

The four arrival-duration perturbations are +/-2.5s and +/-1.25s. Ignition is
572.653... seconds into native hour 276948, so they share the 4,397-arc prefix
through the last exact hour. This count assumes explicit authenticated raw
local7/origin/native-key prefix reuse; today's E45 entry does not authorize it.
Without tail reuse but with whole-forward reuse for arrival angles/anomaly,
the count is 16*4398=70,368. No baseline, reverse, profile confirmation,
failed trials or independent audit costs are included in those forward counts.

Reverse dynamics depend on arrival controls, anomaly, ignition epoch and exact
cutoff7. Cutoff mass is actual forward mass minus q*(cutoff-ignition). Both burn
durations couple it. Even direction-only departure changes alter *numerically
integrated* mass words: case30 cutoff is `0x1.58a03268b120ap+9`, while cases32–35
all have different cutoff mass words. Thus reverse reuse is conditional, not
an unconditional zero-column shortcut. Up to 28 fresh reverse arcs remain in
a fully refreshed stencil. T3 always freezes the T2 cutoff7 and carries its
own forward mass; never regenerate T3's target from T3 mass.

One general mixed-control candidate at the current topology costs 4,399 native
arcs for T2 (forward+reverse), plus 4,399 for its required same-command T3
verification if T2 is accepted: 8,798 total, before any rejected trials. This
is a topology count, not measured runtime. If a changed duration crosses an
hour boundary, generate and bind the actual count rather than preserving 4398.

Holding departure controls fixed would make arrival-only candidate trials very
cheap after qualified prefix reuse (one reverse/profile if ignition unchanged,
one partial coast plus reverse/profile if duration moves within the same hour).
This is an optional later constrained-subproblem experiment with the same SLSQP,
not a claim that four arrival controls can close six seam components. It is not
necessary for the minimal first continuation.

## Variable plans and endpoint constraints

Current `ignition_contract.plan` explicitly rejects every trial except `_TRIAL`;
`ignition_flight.evaluate` calls that plan and hardcodes origin changes at 1/25.
Neither its authority nor its accounting can simply be widened. The lower
`research_propagation._run_sampled_arc` already supports caller epochs/endpoints,
raw local6+mass, original origins and install/reuse bindings. It also permits a
fresh environment's origin installation with an authenticated nonzero local
state; such cached-prefix continuation still requires prospective qualification
and cannot be mislabeled as uninterrupted native-object identity.

The simplest new dynamic plan applies the same whole-hour construction separately
between burnout/day and day/ignition, with the original logical origin transition
at day. Omit a zero-length partial when a stop is exactly an hour. Bind plan,
trial, actual count/order, capture scope and source authority before dispatch.
Preserve raw local7, mass, prior actual endpoint key/next actual initial key,
and original immutable origin values. Never reconstruct local position by
subtracting SSB coordinates or rebase at numerical checkpoints.

Generic odd native partial remainders remain unsupported by the qualified lemma
and have counterexamples. However these fixed mission absolute binary64 epochs
lie between 2^29 and 2^30 seconds, hence on a 2^-23-second grid. Exact subtraction
of integer-hour origin gives a remainder with at most 35 significant bits, so
the resulting binary64 remainder word is even. A new per-trial stdlib Fraction/
floor/parity check can prove this restricted property before scientific work;
it should not claim a generic odd-target extension. Actual saved predecessor
domains must still pass after original epoch gates. A partial-domain or burn/
reverse endpoint refusal remains a real stop.

Hourly splitting is a proven sufficient numerical construction under the
current 53-bit native Time final-step path, not a physical requirement. Removing
checkpoints is conceivable only with a new sufficient construction proof and
qualification. T2 max coast step is 5400s, so fewer long segments do not inherit
the adjacent-hour lemma automatically. Projection equality, snapping, epsilon
stops, interpolation, time reset, reduced profile max step, retries from refused
endpoints and generic odd endpoints are not safe shortcuts. The installed API
exposes full simulators/histories, not mutable native final-step hooks.

## Variational equations

Installed source exposes `SingleArcVariationalSimulator`,
`create_variational_equations_solver`, custom estimatable parameters and custom
analytical/numerical acceleration partials. This is a real available API; no
runtime feasibility or correct Ariadna sensitivity has been demonstrated here.
No project variational integration path or seven-control parameter registration
exists. Ariadna's TNW direction is a Python custom inertial-direction callback
depending on vehicle/Moon/Mars state; a variational wrapper does not establish
its state/control partials. Duration changes also need moving-boundary terms,
mass coupling, target-anomaly derivatives and consistent joins across checkpoints.
It would introduce meaningful new mathematical and qualification work. Defer it
until measured propagation cost and poor surrogate convergence establish a
specific benefit; it is not the simplest immediate continuation.

## Measured prior costs; E45 mission costs remain unknown

E41 campaign process: 4362.544916s wall / 4360.694052s CPU; 154 new native
attempts plus four authenticated archived T2 arcs; 288,736,209 retained bytes
in 386 pinned files before process/audit receipts. Outer dispatch 4367.491928s;
separate audit 47.082474s. These are authenticated ADR0445 measurements, not an
E45 runtime model.

The five ADR0451 retention-file hashes/sizes, including its 16,551,791-byte raw
archive, also match. Its original mission process records 50 arcs,
156.903201375s wall / 156.643351s CPU, peak RSS 919,470,080 bytes and
70,135,119 payload bytes. Directly awaited outer run: 159.506111208s /
159.300421s; separate audit 8.907901708s / 8.898584s. Different scope and
prefix dominate these costs; do not linearly extrapolate 50 to 8796 arcs.

ADR0452 manufactured 8,796-controller-arc qualification and its large evidence
package are engineering measurements, not real-mission runtime. E45 mission
wall/CPU/RSS/disk, propagation/guard work, drift from old baseline and real
per-correction cost must be measured from E45.3 and the next campaign. Native
SPICE query counts are unknown unless instrumented; arc count is not query count.

## Principal retained failure contracts

- E41 stopped at the first incomplete native probe; no residual/right half exists
  for case39 and its consumed recipe cannot be resumed.
- E42/E43 captured a distinct native endpoint +2^-41s despite the same projected
  absolute float. Native constructor equality, zero difference and projected
  word predicates cannot be replaced by float-label comparison.
- E44/E45 proofs are restricted to actual adjacent native predecessor domains;
  minimum-step settings, passing one endpoint or manufactured controls alone
  do not prove the retained mission domain.
- Source/API identity and old/new compatibility must be explicit; historical
  receipts are not fresh dispatch authority and differing hashes cannot be
  whitelisted away.
- E45 is one fixed numerical rebaseline, not a new optimum. Physical validation,
  strict seam closure, forward orbit confirmation and M3/task3.9 remain separate.
