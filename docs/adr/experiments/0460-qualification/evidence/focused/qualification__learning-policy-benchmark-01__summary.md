# Retrospective E47 learning-policy benchmark

Protocol/addendum fixed before replay; four authentic accepted H-to-H secants, common saved E45 L-to-L bridge. All four canonical aggregate updates match saved matrices exactly. This is a known-data retrospective benchmark, not blinded prospective validation.

| Method | Fine all-column p error, m/normalized axis | Fine v error, m/s/axis | Fixed rho1.5 p directional error, m | Fixed rho1.5 v directional error, m/s |
| --- | --- | --- | --- | --- |
| endpoint_unstructured_good | 668139451.824 | 103.951653652 | 840734592.982 | 134.117237578 |
| endpoint_unstructured_guarded | 822008824.16 | 120.586482282 | 1599653490.04 | 226.203059557 |
| endpoint_unstructured_damped | 822008784.947 | 120.586481431 | 1599653292.93 | 226.203053092 |
| endpoint_structured_good | 586069742.329 | 82.2788992357 | 780957456.553 | 119.580012068 |
| endpoint_structured_guarded | 821823747.965 | 118.104774353 | 1605318507.27 | 223.027178628 |
| endpoint_structured_damped | 821823594.402 | 118.104751919 | 1605318056.17 | 223.02712539 |
| frozen_initial | 822008824.16 | 120.586482282 | 1599653490.04 | 226.203059557 |
| legacy_aggregate_good | 668139451.824 | 103.951653652 | 840734592.982 | 134.117237578 |
| partial_0_to_4 | 118526521.979 | 27.0980922674 | 177792601.178 | 44.5555095714 |
| directional_1.5 | 522435771.756 | 74.2530727963 | 1.65131501413e-07 | 3.24323775264e-14 |
| directional_2.0 | 507167407.836 | 72.1592073802 | 81536616.3625 | 9.36667552136 |
| full_observed | 0 | 0 | 0 | 0 |

Structured learning improves this benchmark modestly but leaves large errors. Old-root guard/damping mostly freezes a stale matrix; it must request validation rather than claim accuracy. Partial0–4 leaves5/6 stale. Directional/full comparators consume target information: exact fitted-direction/full-reference agreement is by construction, not independent success. Nearby other-direction errors remain substantial. No physical rank or nonlinear propagation guarantee follows.

The sandbox first run denied nice19 and remains retained. Identical run02 used verified nice19/single-thread BLAS and reproduced every score. Wall3.34s, user3.30s, system0.02s, RSS36,634,624bytes, from retained Darwin time-l output. No physical integrations, claims, checkout/proposal changes or328-sweep restart.

[Results](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/run-02/results.json), [verification](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/verification.json), [protocol](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/protocol.json), [addendum](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/protocol-addendum.json), [raw resources](/Users/agrudin/ariadna/e47-implementation-20261229/qualification/learning-policy-benchmark-01/run-02/stderr).
