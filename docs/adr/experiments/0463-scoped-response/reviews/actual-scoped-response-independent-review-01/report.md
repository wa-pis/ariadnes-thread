# Independent actual scoped response review

The committed response and first proposal are internally consistent with the reviewed calculation contract. All **85 independent arithmetic checks passed**. This countersign does not turn the refused proposal into an accepted correction.

Reviewed run: `/Users/agrudin/ariadna/e 47-science-20261230/scoped-01/run`; committed refresh event 0 and first attempt event 1. The review used only saved JSON/source bytes and Python standard-library arithmetic. It did not import project modules, scientific libraries, run tests, invoke an optimizer or ODE, call native propagation, signal a process, or write to the canonical repository or run. Prior authorship: **none in this thread**.

## Measured scope

The accepted baseline is reused with 12 fresh complete signed T2 rows, in exact order: axes 3, 4, 6; coarse plus/minus then fine plus/minus. Commanded normalized widths are 0.25 and 0.125. All controls 0, 1, 2, 5 remain byte-identical to the accepted center; their represented offsets are exactly zero. All 13 plan points reproduce their represented words, normalized offsets and physical Domain margins, including exact-rational analytic and represented mass reserves.

The global radius remains 1.5. The measured scope has active coordinate box halfwidth 0.125; its unmeasured complement remains undefined and constrained to exact zero. Actual finite-difference denominators use represented signed spans, including binary 64 rounding, rather than assuming that commanded widths were represented exactly.

Both endpoint matrices and their residual difference were independently reconstructed exactly. The left endpoint is unchanged against the accepted baseline in all 12 rows: all 24 block comparisons have zero error. Its measured active derivatives and even responses are zero. The right endpoint has nonzero position and velocity columns for every measured axis; these position columns were retained.

| Right endpoint axis | Fine position column norm | Fine velocity column norm | Fine/coarse position disagreement | Fine/coarse velocity disagreement |
| --- | ---: | ---: | ---: | ---: |
|3|16430.369901214937|1062491.3415787746|0.1132375853464297|8.469080803039686|
|4|15757.327713693692|971809.9580226005|0.11268324777328953|8.444930477001703|
|6|44065.48462891935|1851451.9673676318|0.5456795452012104|28.321354443679095|

Column units are gate units per normalized control: position gate 10 m; velocity gate 0.0001 m/s. Full vectors and their uncertainties are in `countersign.json`.

Retained residual and endpoint noise reproduce exactly as position 0.3526253191292973 and velocity 0.008276107502065576 gate units. The inherited noise floor was preserved. The fine/coarse uncertainty, absent-dependency screen, fixed-endpoint baseline screen and signed even-response diagnostics reproduce exactly. The three saved SVD witnesses satisfy their arithmetic orthogonality/reconstruction checks. The measured-scope surrogate rank is 3, condition 160.18720786339316 and resolution floor 40.111118356703415. These are properties of the saved empirical affine model within this scope, not physical or full-seven-control rank.

The complete row counters sum to 4410 newly attempted arcs and 48378 reused native dependencies, consistent with one 4398-arc fresh forward family plus 12 reverse arrivals and 11 within-episode forward reuse families. These are independently summed saved counters; raw native custody was not re-audited here. The baseline is historical, not a newly integrated center T2/T3 pair.

## First numerical proposal

Event 1 correctly stops with `numerical-error` / `uncertified-constrained-solution`. Its candidate, T3, profile and next model are all absent. The accepted center and baseline T2/T3 remain unchanged; `accepted_steps=0`.

The represented affine problem, exact Domain inequalities, two-resolution block caps and restricted box were rebuilt independently. The exact-rational certificate matches every saved field, including the exact gap fraction:

- Feasible: true; primal violation 0; objective 0.973313318864531.
- Lower bound 0.9733131372408744; gap 1.816236565887532 e-7 exceeds the unchanged 1 e-7 tolerance.
- Fine-position complementarity contributes 1.815230843764453 e-7.
- Coarse-position complementarity contributes 9.009955303079514 e-11.
- Restricted-box stationarity correction contributes 1.0472659277091628 e-11.
- Active/full gradient stationarity infinity norm 7.058067684018267 e-11.

The exact fine-position quadratic constraint value is approximately-9.999995388133178 e-11, multiplied by 1815.2316809251295. This strict-interior complementarity explains almost all of the failed gap. The weak-duality bound itself is mathematically valid: for nonnegative multipliers and convex inequalities, the Lagrangian supporting hyperplane gives a lower bound by minimizing its linear part on the restricted box. Zero halfwidths remove any asserted freedom in unmeasured coordinates.

The exact represented affine caps already hold at this point. Fine/coarse predicted block norms and useful-progress screens also reproduce and pass. Those forecasts are not measured physical improvements. A tighter numerical interior could reduce the observed complementarity floor while preserving caps and certificate tolerance, but this review performed no further search and does not establish that a refined numerical point passes. Any repair needs its own exact certificate. This failed certificate is **not** a certified restricted-subspace refusal and does not justify coverage expansion by itself.

## Scope and custody limits

The review binds source digest `9 e 7 a 49634 a 9579 ddd 48964212347 bf 720 bf 416 a 3 f 61 ca 257 fba 26 f 50763 d 394 c`, qualified head `0 c 0 adc 26 fe 38 b 72 b 5 de 6 f 029 a 0 ab 75 a 600 b 87711` and Q SHA256 `26 aeb 75 f 091 ff 7 a 532 ff 3 d 423952 ea 6 e 45 fb 7 cb 151 c 5 c 4 a 965 c 93 d 23 a 363 cc 7 b` to the request and independently hashes the four reviewed production files against their pins. It does not independently establish actual remote state, full source/Q membership, recursive historical custody, raw native validity or owner lifecycle. All reviewed input bytes remained unchanged across this arithmetic review.

The local cap, retained noise, fine/coarse disagreement and even response are empirical screens, not physical error or curvature bounds. Diagnostic rows establish neither accepted trajectory movement, physical validation, final actual unreset arrival, closure, mission safety nor global feasibility. The campaign remains open.

Artifacts: `countersign.json` records all 85 checks, file SHA256/lengths, row summaries, full columns, screens, SVD arithmetic and exact gap decomposition. Both committed reviewed events are copied without modifying their originals. `independent_check.py` contains the independent calculation and uses exclusive creation for its result files.
