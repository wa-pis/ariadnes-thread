# Independent saved E47 step check

All arithmetic and binding checks passed. This check ran only the accompanying
stdlib driver, read saved JSON and read Git blobs. It ran no project helper,
project import, test, optimizer, native/scientific call or physical integration,
and changed no canonical repository file.

The countersign, initial state, event0, event1 and base bytes match published
commit `ea9676c41b8e8c8bee094aca5467e86aaec9e5b4` exactly. The event0 digest binds
initial.json; the event1 state digest is reproduced by replacing initial.model
with the admitted event0.model. Initial.model itself is the preceding unadmitted
response. Both the measured fine and coarse response matrices were rebuilt
exactly from the13 saved endpoint rows and their represented signed spans.

The accepted physical baseline remains8,847,136,868.446993m /
15.090393837281411m/s, with physical cutoff reserve159.93371319719733kg.
The numerical domain has active axes3/4/6, exact frozen complementary offsets,
local normalized cap0.125 and unchanged controller radius1.5. Computational zero
entries in the unmeasured complement do not establish absent physical response.

| Quantity | Published event1 | Distinct unpublished b3e proposal |
|---|---:|---:|
| Normalized offset axis3 |0.023378418028673655|0.02337033588237471|
| Normalized offset axis4 |-0.032235944663509784|-0.032235996015096725|
| Normalized offset axis6 |-0.021143743645672456|-0.021139104999325944|
| Objective |0.973313318864531|0.9733131390681166|
| Exact certificate gap, rounded |1.816236565887532e-7|1.8173116526387276e-9|
| Certificate tolerance |1e-7|1e-7|
| Certificate result |Fail|Pass|
| Fine affine positional gain |18.515979051589966m|17.64011263847351m|
| Fine affine speed gain |0.40823439803123185m/s|0.40823718820562066m/s|
| Fine positional gain above five-noise |0.8847130951251003m|0.008846682008645246m|

These gains convert the saved gate-normalized reductions using10m and1e-4m/s.
Rational brackets also verify the unrounded affine norms and show that both
fine and coarse forecasts satisfy the original caps. The new fine positional
gain exceeds the empirical five-noise17.631265956464865m screen by about8.85mm;
that screen is not a physical accuracy or curvature bound.

The exact convex supporting-hyperplane bound was reconstructed independently
from the binary64 operands with Fraction arithmetic. Its gap is the sum of
complementarity and the scoped box support term. Published values are
1.816131839294761e-7 +1.0472659277091628e-11; new values are
1.816245882188019e-9 +1.0657704507087454e-12. Exact gap fractions, lower bounds,
objective rounding, stationarity, primal feasibility, float operand receipts,
raw solver coordinate mapping, represented controls and reserve calculations
all reproduce their saved records.

The published point is feasible but remained `numerical-error`,
`uncertified-constrained-solution`, `candidate=null`, `confirmed=false`,
`t3=null`, `action=stop`. Successful raw optimizer status never admitted it.
The new point passes the existing restricted numerical criterion and is labelled
`certified-scoped-affine-proposal`; its cold receipt records zero physical
integrations and zero claims. It is a different point produced with changed
unpublished source digest b3e90d2a…, even though its JSON head field still names
the published checkpoint. It does not repair the historical event retroactively.

The stored numerical selection is consistent with its declared joint normalized
objective and restricted domain. This does not settle a changed scientific
step-selection preference: the latest user text is truncated and this review
does not infer its missing forecast claim or requirements. Neither certificate
establishes full-seven-control optimality, current physical rank, measured
trajectory progress, mission closure, source/native qualification or readiness
for a new physical correction. Existing campaign evidence remains preserved.

Full machine-readable details: [report.json](report.json), [pins.json](pins.json),
and the independent [driver](check.py).
