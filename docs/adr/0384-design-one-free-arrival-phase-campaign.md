# 0384 — Design one free-arrival-phase campaign with saved diagnostics

Date: 2026-12-14 (Europe/Samara)
Decision status: numerical recipe superseded by [ADR0386](0386-qualify-lsmr-for-free-arrival-phase-targeting.md); all other campaign clauses remain accepted
Implementation: not started; no initializer, optimizer, SVD or physical experiment run
Verification: documentation/source/identity review only; numerical qualification pending
Scope / milestone: M3; E29 implementation and one prospectively reserved trial; E30 diagnostics
Base revision: `841edff2d48308edecf33ef591384582dceba5d8`, clean dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e29-free-arrival-phase-campaign), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-run-one-qualified-free-arrival-phase-targeting-campaign), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting)
Supersedes: none; implements the boundary choice in [ADR0383](0383-allow-arrival-on-the-specified-mars-orbit.md), preserves all earlier episodes
Superseded by: [ADR0386](0386-qualify-lsmr-for-free-arrival-phase-targeting.md) for the numerical solver recipe only; remaining campaign clauses are binding

## Context, question and alternatives

The user's 2026-12-14 research proposal prioritizes the selected free Mars phase,
then interpretation of the resulting data, rather than a larger iteration cap.
Adopt that first campaign. Keep E31–E35 as conditional roadmap options, not an
automatic seven-experiment grant. In particular no different dry mass, lunar
phase, candidate, dates, force model, stack or tolerance is selected here.

Question: **from the actual E27 returned command, can one seven-variable solve
close the selected orbit-membership boundary, and what local evidence explains
its outcome?** A negative local result is not global nonlinear infeasibility.
Original F0 remains a separate problem; M3/task3.9 stays open.

Choose the installed TRF, original central physical derivatives and one analytic
phase column. A zero/random phase seed wastes available saved endpoint data;
choose a bounded deterministic initializer instead. A generic campaign DSL,
extra ad-hoc adapters, full basin search and native multiple shooting add scope
before this selected boundary is tested; defer them. Extend the maintained
research entry/producer/separate auditor, not the existing force kernels.

## Fixed inputs and authentic joins

| Operand | Exact retained identity and selected record |
| --- | --- |
| Original physical inputs | `0363-sensitivity-evidence.zip`, SHA256 `14f52942f981c84139cbc5a9c3bb44cec61c37ebcb69767e7f48c2ebb10bc375`; `episode/episode/request.json -> inputs`. |
| Actual seed | `0380-native-continuation-evidence.zip`, SHA256 `bcb14626f8f6a93da6bde14682f4bd4c47ee38ed9c7e6d4cbf1837246a73f23e`; `episode/episode/result.json -> rows[126]`, joined to actual return, repeat 139 and the independent complete audit. No best probe or callback substitution. |
| Mars body state M(tf) | [R1](experiments/0119-m2-reference.json), SHA256 `3606bb0a2af29a693a4c5192d88dcffd96a20a81b2d84771e916fbcdda7af8c0`; `runs[0].endpoints.arrival.body_state`. NOT the ideal spacecraft `states[-1]`. |
| Orbit and constants | Original request `inputs.native.prior.scenario.target_orbit` and unique Mars entry in `inputs.native.prior.environment.harmonic_fields`; shape radius 3389500 m, harmonic GM42828375815756.1 m^3/s^2. The 3396000 m gravity normalization radius is not the orbital shape radius. |
| Independent old boundary check | [ADR0136 data](experiments/0136-retained-boundary-audit.json), SHA256 `81d78ecf6e4e80b55e9d909f929a879b2e392667387ec2569632aa99a6b41063`; Mars `rows[1]`, including `stored_body`. |

Before arithmetic authenticate closed manifests, selected-member hashes, E27's
actual receipt/schema/source/audit joins and exact scenario/candidate/kernel
inventory equality between R1 and the original prior. Require the exact same
body/cutoff epoch and original target words. Retain the stored normalized e;
derive a by the existing shape-radius/altitude recipe and Q from stored angles.
Do not infer ephemerides from an ideal spacecraft point, recompute e from rounded
radii or query new SPICE to repair missing saved operands. Missing or drifting
inputs refuse before native work. The original 44 physical source,15 resource and
four Conda identities still govern actual evaluation and final resource checks.

## Boundary, chart and arithmetic

Use boundary identity `f0-free-mars-phase-v1` and method identity
`native-trf-free-mars-phase-v1`. Keep original six-word order exactly:

`z = [az_d, el_d, f_total, az_a, el_a, f_split, psi]`.

The first six preserve the original inset bounds, h/u16 probes, coupled-fraction
mapping, strict above-dry mass and event/coast guards. Do not copy the reordered
presentation vector in the user's sketch into the native chart.
Initialize psi=0 with bounds [-tau,tau], tau the pinned binary64 math.tau.
Define u as the binary64 addition phi0+psi, then compute binary64 u % tau.
Map a result equal to tau, or either signed zero, to positive zero; otherwise
require 0 < phi < tau. Retain the operand, intermediate and canonical hex words.
This explicitly handles modulo rounding to tau for a tiny negative operand;
qualify that case as well as both sides of the seam. It is phase representation,
not clipping a physical control or relaxing a scientific gate.
This offset chart crosses the 0/tau seam without wrapping solver coordinates.
It covers the same physical circle more than once, not extra physical freedom.
No automatic recentering, alternate chart, restart or second solve on a bound.
Store unwrapped psi and canonical phi words. Predict steps with delta-psi,
never a difference of canonical phases across the seam. Construct/check T from
the delivered canonical phase at every point, including the final result.

Use ADR0383's single common T(phi) and derivative, SI/SSB/J2000, fixed TDB epochs:

```text
S = diag(1000,1000,1000,0.01,0.01,0.01)
R(z) = S^-1 * (F(x) - T(phi))
C(z) = R(z)^T R(z)/2
rho = p/(1+e*cos(phi)); rho' = p*e*sin(phi)/(1+e*cos(phi))^2
r'_PQW = (rho'*cos(phi)-rho*sin(phi), rho'*sin(phi)+rho*cos(phi), 0)
v'_PQW = sqrt(mu/p)*(-cos(phi), -sin(phi), 0)
dT/dphi = (Q*r'_PQW, Q*v'_PQW)
```

Do not change `inputs.target_state_si` or the native six-control row schema.
Keep its fixed-F0 residual/scaled words intact. Append a separate seven-variable
observation with phase, target, orbit residual and source-row identity. Use the
existing rounding order: SI difference rounded to binary64, then division by S;
retain all operands/hex words so the separate Decimal 90 checker can reconstruct
that policy. For all initializer selection, diagnostic cost and progress
comparisons, C is the exact sum of squares divided by two of the recorded
binary64 orbit-scaled residual words, as Fractions, not exact rescaling of SI
words. Supply SciPy the recorded binary64 R vector; retain its own rounded cost
as solver metadata, not as the exact comparison oracle. Scalar refinement
receives one binary64 rounding of this exact C. The independent Decimal 90
checker reconstructs residual words and uses a separate exact-rational cost/tie
check where needed; it must not confuse different rounding orders.
Zero-phase conversion at absolute phi=0 (not psi=0) must agree with F0
within 0.001 m/1e-6 m/s, but
never overwrite authoritative old target words with rounded reconstructions.

At each requested completed center, take all twelve fresh signed physical probes
with one frozen canonical phase shared by the center and every probe. Construct
the first six columns from the NEW recorded orbit-scaled residual words:
single-round the exact difference of those words divided by the exact actual
plus-to-minus parameter span. Preserve the existing actual-offset/secant
algorithm, not the old fixed-F0 residual values as derivative operands. Keep old
F0 fields intact for lineage. Target subtraction cancels in real arithmetic,
not necessarily bitwise after rounding; qualify both rounding/cancellation cases.
Append `-S^-1*dT/dphi` as the seventh column. This is a 6x7 hybrid approximation;
there are 12 additional native probes, not 14, plus separately charged centers.
No saved-J reuse, partial columns, new spans, finite-difference phase calls or
force simplification. Store both analytic operands and all physical probes.

## Bounded phase initializer — best evaluated point, not global argmin

Use only authenticated row 126's saved F(x), without physical integration.

1. Evaluate exactly 4096 grid phases from tau*k/4096, k=0..4095, using the fixed
   binary operations/canonicalization. Store every phase/target/cost and count.
2. Detect cyclic local-minimum plateaus by exact recorded cost equality; choose
   the smallest grid index per connected plateau. Bracket by the immediately
   adjacent points outside that plateau using unwrapped angles. If the entire
   grid is flat, keep grid 0 and perform no refinement.
3. Refine each bracket, in grid-index order, with pinned SciPy 1.17.1
   `minimize_scalar(method='bounded', xatol=1e-12 rad, maxiter=100)`. At most 32
   brackets and 8192 total producer target-objective attempts, including grid,
   refinement and final readback checks. Charge attempts before work. Excess
   minima, nonfinite output, failed refinement or a cap refuses before native;
   no pruning, adaptive new grid, retry or failure-triggered fallback.
4. Grid points remain candidates even when a completed refinement is worse.
   Select the lowest exact C from recorded orbit-scaled binary64 words, using
   the fixed cost policy above, among all finite visited candidates; ties use
   canonical phase, then visit index.
   Retain actual scalar solver statuses, arguments, visits and returned points.

A successful local refinement is not a continuous global-minimum certificate.
The independent checker reconstructs all visited targets/costs, plateaus, counts
and selection, without rerunning any optimizer. The 8192 bound applies separately
to its replayed initializer observations. No chosen real phase is computed by
this design. The old P3 conic family is neither repeated nor used as this seed.

## One native solve and causal prediction policy

Use one SciPy 1.17.1 `least_squares` call, callable dense 6x7 hybrid Jacobian,
method=trf, tr_solver=exact, loss=linear, x_scale=(.25,.25,.1,.25,.25,.1,.25),
ftol=xtol=gtol=1e-8, max_nfev=18, verbose=0, sequential workers=None.
No regularization objective, new weights, adaptive floors or second seed.

Freshly propagate row 126 first and require the old endpoint/mass and fixed-F0
residual identities/replay to match the saved command. Initialize the new goal
residual against the selected phi0 separately. Each ordinary objective request
performs a native evaluation, even if only phase changes; no new cache is needed.
The initial seed and the first objective are separate native evaluations, as in
the existing entry. Count requests and actual propagations separately; no seed
reuse or new cache policy. Do not infer native counts from SciPy nfev.

Freeze each trial's latest completed center/matrix before physical dispatch.
Preserve genuine returned nonprobe identity, optimizer status/nfev/njev/active
mask/gradient/cost and all rejected observations. Do not choose a cheaper probe.
Two prediction/comparison tracks are mandatory:

- Joint orbit-goal track: compare R(F_center,phi_center) with R(F_trial,phi_trial)
  and the full J7 prediction. On both paired center replays use unchanged positive
  prediction, actual cost reduction>0.001, ratio>=0.25 and both SI blocks
  nonregressing. Label its result joint-boundary progress.
- Physical-command attribution: at the trial's same delivered phi evaluate the
  saved center/center-repeat and trial/repeat states, freeze a J6-only prediction
  from R(F_center,phi_trial), and apply the same thresholds. Call command progress
  only when this track and joint progress both pass. Phase-only fitting cannot
  earn command-progress credit. Original-F0 misses remain a third separate report.

Unavailable/nonpositive predictions are null-with-reason, not manufactured ratios.
Final closure is separate from cost/progress and solver success. Verify one actual
returned nominal repeat, corresponding center replay and seed replay. Only if the
nominal returned/repeated command closes, perform the tighter profile. Both
1000 m/0.01 m/s norms must hold at the same delivered phi; retain all four boundary
10 m/0.0001 m/s/1e-6 kg comparisons, strict mass/events/resources and independent
saved-evidence audit. No phase refit between profiles or state resets at joins.
A phase-only success could establish orbit membership, not a new maneuver or old
F0 closure. Profile agreement and arithmetic audit are not independent dynamics,
continuous safety or automatic M3/task3.9 qualification.

## E30 diagnostics from the same observations

No additional trajectory, optimizer or bound-relaxation solve. For every complete
center retain J6/J7 with both residual and control scales. Let D be the fixed
x_scale diagonal; analyze A7=J7*D and A6=J6*D[:6,:6]. These J matrices are already
S-normalized: never apply S^-1 twice. Use pinned NumPy 1.26.4 full SVD, at most 36
factorizations for 18 centers; record 6 singular values, U, full Vh, U^T R, raw
bound distances, scales and numerical rank threshold eps*max(m,n)*sigma_max.
Zero/rank-deficient cases have explicit null condition values/reasons, not JSON
NaN/infinity. A full-row-rank 6x7 matrix still has a right null direction; it does
not imply uniqueness or physical reachability. Canonicalize vector signs for
presentation only; equal-singular-value bases are not bitwise identities.

The separate checker verifies orthogonality and normalized factorization residual
||A-U*Sigma*Vh||_F / max(1,||A||_F) <=1e-10, dimensions, ordering and recorded
rank policy; independently known
matrices qualify rank/zero/scale behavior. This is numerical self-consistency,
not a derivative-error or nonlinear-feasibility enclosure. Do not turn generic
condition-number ranges into scientific pass/fail gates. Derivative uncertainty
not measured by this campaign remains explicitly unknown.

At the seed and returned/replayed endpoint, subtract the same stored Mars state
and report osculating energy, angular momentum/eccentricity vectors, plane angle,
radial/transverse velocity, plane miss, mass headroom and ideal rocket-equation
headroom. Preserve units and null reasons for degenerate geometry. These are
pointwise diagnostics in a perturbed force model, not conservation laws, a
required extra delta-v, proof of capture or evidence that fuel alone is limiting.
Counterfactual bound-relaxation models A–E in the user proposal are deferred;
they require a separately named saved-data question and budget if still useful.

## Qualification and budgets

Implementation must reuse the maintained cold entry/admission/watchdogs, physical
evaluator/chart and separate checker with explicit new mode/schema identities.
Suggested existing-entry verbs are orbit-run/orbit-native/orbit-audit; do not
create a generic TOML campaign interpreter or relax E26/E27/E28 behavior.

Before retained use qualify:

- Independent orbital-state/derivative oracles at 80/100-digit Decimal, circular
  and inclined/eccentric cases, phase zero/periodicity/seam, prograde and mixed
  position/velocity-phase refusal. Existing state parity 0.001 m/1e-6 m/s; phase
  derivative parity 0.001 m/rad/1e-6 m/s/rad against an independently converged
  high-precision difference oracle. Oracle mesh/precision agreement must be at
  least ten times tighter; failure invalidates the oracle, not the gate.
- A known-feasible coupled synthetic finite-burn case reusing ADR0248/0249's
  uniform-field dynamics/independent analytic witness/RK4 replay. Define a
  synthetic terminal orbit marker by subtracting an independently computed
  orbit state at phi*=0.7 rad from the analytic witness endpoint. Use a=1e7 m,
  e=.2, inclination=.3 rad, RAAN=.2 rad, argument=.4 rad, mu=4e13 m^3/s^2.
  This marker is synthetic, not a SPICE body, and translates ONLY the terminal
  target; the fixed synthetic origin/TNW convention and uniform gravity of ADR0248
  remain unchanged. Seed physical durations 999/1001 s, with azimuth/elevation
  (.001,-.001,-.001,.001) rad, mapped to the original fraction
  chart; it is not the witness 1000/1000 s. Keep benchmark gravity/mass conventions
  and original independent replay gates. Retain its artificial-only shared 300 s,
  producer 210 s/auditor 60 s/finalization 30 s clocks (audit finishes by 270 s),
  400 residual callbacks, 1206 arc attempts, 1000000 producer RHS/300000 auditor
  RHS and 2 MiB evidence ceilings.
  These synthetic oracle limits do not increase the retained 239/717 allowance or the separate full-volume injected-chain test.
  Do not require unique recovered controls.
- A separate analytic full-row-rank 6x7 affine oracle and rank-deficient/zero cases
  with the real pinned SciPy solver, not a mocked success. Qualify the initializer
  on seam minima, equal/flat plateaus, multimodal/bracket and cap failures.
- Actual fresh cold-process chains, synthetic maximum 239 evaluations/717 arcs,
  18 full batches and 36 SVD slots; separately exercise admission/refusal at the
  8192 initializer ceiling (not a promise that a normal initializer uses it).
  Include malformed archive/schema/phase/source/receipt, strict dry mass,
  rounding/cancellation,
  timeout at startup/cleanup/final-write and durable first-failure cases.
  Inject only the evaluator/data boundary and actual existing solver seams.
- Targeted tests, frozen mandatory portable/live/Ruff checks, strict OpenSpec,
  independent source review, evidence retention and commit/push before retained use.

| Resource | One prospective E29 campaign ceiling |
| --- | --- |
| Solver requests | One native TRF call; <=18 ordinary objective requests, <=18 complete or attempted 12-probe batches. Initializer refinements are separately counted as above, not native restarts. |
| Native work | <=239 attempted evaluations /717 attempted arcs: 1 fresh seed +18 objectives +216 probes +4 reserved confirmations. Before every dispatch/batch reserve returned-repeat, center-last, seed-last and conditional tighter slots; partial/failed work counts. |
| Time | One 1500 s inclusive parent from before all input admission. Preparation including initializer/reference checking/native setup<=120 s; shared physical collection<=1200 s; native owner including preparation<=1320 s; independent offline audit<=60 s. Final fsync/readback/cleanup must be observed before the parent deadline; no phase/clock reset. |
| Additional data | New phase/Jacobian/diagnostic JSON+logs<=16 MiB; retain native snapshot and original archive/read/source safeguards. Qualify peak output/full volume before admission; no byte-cap calculation framework or evidence deletion. |
| Science changes | Zero changes of original 44 physical files, kernels, numerical profiles, vehicle, epochs or lunar state. No new M2 search or extra burn. |

The 239 count is a ceiling, not a promised workload. E27's 142 evaluations/426 arcs
and 395.459233 s parent time support only a rough size comparison; the user's
~11-minute extrapolation is not a deadline guarantee. Tighter/near-body runs,
startup, audit and data retention can cost more. The 1500 s prospective budget is
not a renewed six-hour window or permission to replay any consumed experiment.

This stage performs zero scientific arithmetic/initializer/SVD/optimizer/native/
SPICE/integration work. It accepts design and ordinary reversible implementation/
artificial qualification next. One retained E29 execution remains expressly
reserved until qualified push, explicit execution instruction and fresh inputs,
resources, available time/disk, exclusive namespace and exact current source
admission. Stop the first failure without invalid penalties, fallback, clipping,
retry or automatic successor; preserve stdout/stderr/partial data and the actual
return. Normal nonclosure is research evidence, not an exception or pass.

## Conditional continuation and practical horizon

| Observation | Next option, not an automatic launch |
| --- | --- |
| Both final gates and confirmation pass | Stop search; E35 independent dynamics/error/safety qualification under existing M3 requirements. |
| Both actual blocks improve by an order of magnitude | A progress signal, not mission acceptance; review E30 before justifying any further same-model work. |
| Only position/cost improves, or bound/conditioning dominates | Use the saved diagnostics; they do not prove which hypothesis causes the failure. |
| Energy remains a justified hypothesis | E31 separate vehicle/branch study requires user's choice. Preserve physical burn seconds when renormalizing after dry-mass changes; branch loss is not minimum required mass or global impossibility. |
| Departure geometry remains a justified hypothesis | E32 free lunar phase at fixed epoch versus actual waiting/retiming are different initial-state problems requiring choice. |
| Seed candidate appears unsuitable | E33 other candidates need their own epochs/body states/provenance and declared screening metric, not old M(tf) reuse. |
| Measured sensitivity supports transcription change | E34 comparative artificial/native design;19 unknowns/18 translation defects with derived masses/times, mandatory unreset replay. |
| Process/audit defect | Preserve failure, repair and requalify; no repeat of the consumed scientific episode by default. |

The deliverable of the next implementation is a qualified reusable 7-variable
path; the following one trial answers a bounded local question. Neither is a
promise of full mission closure,99% accuracy or a 5.8-hour solution. Later vehicle,
phase/candidate changes and broad budgets from the attachment remain options,
not activated requirements or a new stack. Keep documentation to one campaign
decision and its eventual result, not an ADR per adapter.

## Evidence and sources

Read [ADR0380](0380-record-confirmed-native-continuation.md),
[ADR0382](0382-record-the-saved-affine-box-exclusion.md), ADR0383 and the original
boundary/benchmark records. Independent read-only reviews checked exact saved
operand locations/joins and the method/scientific scope. No new target state or
phase was derived. [Document verification](experiments/0384-document-verification.json)
records source hashes, user-proposal hash, links/strict/diff and preservation of
runtime, all old evidence and open obligations. Runtime tests are not rerun for
this design-only stage; existing qualification is retained, not a new result.

The pinned [SciPy 1.17.1 least-squares source](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_lsq/least_squares.py)
supports callable dense Jacobians/TRF and distinguishes LM's m<n restriction.
Its [bounded scalar implementation](https://github.com/scipy/scipy/blob/v1.17.1/scipy/optimize/_optimize.py)
is local minimization, not a global certificate. [NumPy 1.26 SVD](https://numpy.org/doc/1.26/reference/generated/numpy.linalg.svd.html)
defines full-factor shapes; [NASA's ideal rocket equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/ideal-rocket-equation/)
only supports ideal propulsive-headroom diagnostics. These sources motivate the
method; they do not establish this mission's feasibility or numerical accuracy.
