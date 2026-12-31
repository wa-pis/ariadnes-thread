# Independent P1–P5 and local support-bound review

The saved affine calculations reproduce. All five supplied points pass the
existing scoped box, represented-control, physical-domain, epoch, fuel and
prediction progress checks. They remain offline control points, without a new
production certificate or physical validation.

The accompanying [driver](check.py) authenticates the published countersign,
initial state, event0, event1 and base against Git blobs at
`ea9676c41b8e8c8bee094aca5467e86aaec9e5b4`. It also rehashes and reads all twelve
original scoped observation files and the original accepted baseline observation,
matching their exact saved hashes and the thirteen rows embedded in event0.
It checks every signed residual against left minus right endpoint states and
rebuilds every fine/coarse matrix word from the actual represented signed spans.
Column uncertainty formulas also reproduce exactly. The greatest direct SI
derivative versus gate-converted derivative rounding difference is
5.820766091346741e-11 in the respective derivative units.

The baseline signed residual is read directly from its hexadecimal SI words.
The Jacobian sign is `Jleft - Jright`; positive gain means a decrease of the
residual norm. Position rows are multiplied by 10 m and velocity rows by the
binary64 gate value 1e-4 m/s, exactly once. Rational square-root enclosures avoid
subtracting rounded billion-metre norms. This gives the original fine gain
18.515978747392527 m; the library receipt's normalized subtraction converted to
metres is 18.515979051589966 m. Their 0.304 micrometre difference is arithmetic
rounding, with no scientific discrepancy.

| Point | Fine position gain, m | Coarse position gain, m | Fine speed gain, m/s | Coarse speed gain, m/s |
|---|---:|---:|---:|---:|
| Original | 18.515978747 | 18.523798120 | 0.408234398031 | 0.408225930918 |
| P1 | 1027.000260969 | 1027.002658121 | 0.405021531724 | 0.405011087248 |
| P2 | 2595.877806857 | 2595.871755285 | 0.400023553317 | 0.400010017065 |
| P3 | 5731.688878999 | 5731.665947635 | 0.390034417845 | 0.390014734022 |
| P4 | 8869.442208410 | 8869.402379653 | 0.380036080457 | 0.380010185751 |
| P5 | 11833.705413580 | 11833.648855859 | 0.360276712080 | 0.360247654844 |

P5's more precise value is 11833.705413580 m; the supplied preliminary
11833.70540 m differs by about 14 micrometres. The material preliminary claims
are confirmed: P2 offers 140.196629207 times the original positional forecast
and retains 97.988693566 percent of its speed forecast. These ratios describe
only this local affine model.

Axes 0/1/2/5 remain frozen word for word. Active coordinates 3/4/6 each use
one degree per normalized unit; all nominal and represented offsets lie inside
the local infinity box 0.125. The largest nominal-to-represented offset
difference among P1–P5 is 1.271899252586195e-14. Global controller radius 1.5
does not enlarge this measured box. Every epoch word remains unchanged and
strictly ordered. Both elevations remain legal. Analytic reserve is
159.93371319792547 kg and represented-span reserve is 159.9337131971999 kg for
all these points; those domain calculations differ from the accepted physical
cutoff reserve 159.93371319719733 kg and do not replace it.

Both residual blocks are open. All points exceed fine five-noise progress and
coarse positive-progress gates, as well as the stronger original five-noise
caps on both resolutions. The position five-noise threshold is
17.631265956464865 m and the speed threshold is 4.1380537510327885e-6 m/s.
The existing structured uncertainty screen applies its margins only to closed
blocks. Here it passes without any active closed-block margin.

The scalar objective behaves consistently with its definition. Its value is
0.973313318864531 for the original point and 0.9738425666591541 for P2, so it
prefers the original. Original and P2 relative positional improvements are
2.0928780714842476e-9 and 2.934144509638439e-7 of the enormous current position
residual, while speed improves by about 2.7 percent. Equal normalized squared
residual terms therefore give the extra speed reduction much more objective
value than the available kilometre-scale positional gain. This explains the
selection mathematically; it does not establish that the policy is appropriate
for the campaign. P1–P5 are not proofs of Pareto optimality.

## Independent numerical endpoints and rigorous bounds

The driver independently formulates position maximization using a position
epigraph and both fine/coarse speed constraints where applicable. It runs four
deterministic starts with analytic derivatives. Every return, including failed
SLSQP attempts and statuses, remains in report.json. Numerical status is never
treated as an upper-bound certificate. Slightly interior numerical witnesses
are checked with exact rational squared norms.

| Saved affine problem | Exact-feasible positional lower witness, m | Rigorous upper bound rounded upward, m |
|---|---:|---:|
| Fine, no speed restriction | 35932.040493302 | 35932.090118364 |
| Coarse, no speed restriction | 35931.827278665 | 35931.876901948 |
| Fine, speed does not worsen | 15787.543282577 | 15787.543341912 |
| Coarse, speed does not worsen | 15787.348808357 | 15787.349096410 |
| Joint worst-case position, both speeds do not worsen | 15787.348808424 | 15787.349096410 |

The no-speed witnesses worsen speed by about 7.619 m/s and are deliberately
excluded from admissible correction claims. With the original five-noise
speed progress retained on both resolutions, an exactly feasible joint witness
still yields at least 15787.321559222 m position improvement. This is a
saved-model calculation.

For any vectors with `||a|| <= 1`, `||b|| <= 1`, and multiplier `lambda >= 0`,
the supporting inequalities for the two norms give, for speed-nonworsening z,

    Delta_r <= P - a.r + lambda*(V - b.v)
               - (A^T*a + lambda*B^T*b).z
            <= P - a.r + lambda*(V - b.v)
               + R*||A^T*a + lambda*B^T*b||_1.

The multiplier has units seconds, making every term metres. Its sign must be
nonnegative. Neither rank nor uniqueness of an optimum is required.
The supplied coarse z0=(0.125,-0.00396519,-0.08986387) and
lambda=6585.1752468 s give a rigorous upper bound
15787.357603385 m, confirming the proposed approximately 15787.36 m result.
Using those same coarse witnesses on fine gives the valid but looser
15789.810534219 m bound; independently computed fine witnesses tighten it as
shown in the table.

All bound arithmetic is exact Fraction arithmetic over the finite saved
operands. P and V use rigorously upward square-root enclosures. The support
vectors are rational and their norms are proved at most one by exact squared
comparisons, avoiding any assumption that rounded normalized vectors are unit
vectors. Full rational witnesses and upper-bound fractions are retained in
[certificates.json](certificates.json). The coarse bound is a conservative joint
bound because any jointly feasible point satisfies the coarse speed constraint,
and joint worst-case position gain cannot exceed coarse position gain.

35.932 km is only about 4.0614e-6 of the current 8.847e9 m residual; the joint
speed-preserving bound is about 1.7845e-6. These are limits on this particular
affine response and this local box. They are not global physical limits and
cannot be converted into a linear iteration-count prediction.

## Nonlinear uncertainty remains unbounded

Fine/coarse agreement of first derivatives supplies no bound on unmeasured
cross terms or higher-order behavior. The saved symmetric probes permit a
diagnostic diagonal even-response proxy: each axis's measured even residual is
scaled by `(z_i/h_i)^2` and summed, omitting cross terms.

| Point | Fine column envelope position/speed | Fine diagonal even proxy residual norm position/speed |
|---|---|---|
| Original | about 3.24 m / 0.000108 m/s | 6.538 m / 0.004020 m/s |
| P1 | 3.864 m / 0.000131 m/s | 9.384 m / 0.005720 m/s |
| P2 | 4.832 m / 0.000167 m/s | 15.311 m / 0.009302 m/s |
| P3 | 6.762 m / 0.000238 m/s | 32.660 m / 0.019895 m/s |
| P4 | 8.696 m / 0.000310 m/s | 57.397 m / 0.035104 m/s |
| P5 | 9.914 m / 0.000361 m/s | 79.978 m / 0.048739 m/s |

These are residual-vector norms, not necessarily errors of the scalar norm
gain. The P2 proxy's speed scale already exceeds the approximately 0.00821 m/s
affine speed tradeoff from the original point. It is not a rigorous bound or
a predicted physical outcome. Cross terms are unmeasured, so no finite physical
forecast-error guarantee follows from these probes. A claimed physical
equivalence between the affine alternatives would be unsupported.

No project helper or module was imported or executed, no native or physical
integration ran, no claim was consumed and no canonical repository file was
changed. NumPy/SciPy were used only for the offline numerical witness search.
Machine-readable findings, all numerical attempts, exact gain enclosures,
represented controls, domain margins and input pins are in
[report.json](report.json), [certificates.json](certificates.json) and
[pins.json](pins.json). Review02 remains preserved separately.
