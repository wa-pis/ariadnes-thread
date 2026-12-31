# CI755 scaling investigation and candidate

Actual CI755 failed at the speed norm for scale4096: `10.000000000002611` gate units versus10, a difference of2.611244553918368e-12 gate units (1470ulps;2.6112445539183685e-16m/s). The exact analytic optimum is correct. The unrelated2e-12 endpoint tolerance is not implied by either SLSQP's stopping criterion or the test's unchanged1e-10 objective-gap requirement.

CI755 ran historical first181 HEAD9cc084f6e8886dd7f779404722b3d7f0648a274b. The actual portable summary is12604passed,54skipped,1failed,532deselected in12503.36s. Admission passed; the tighter gap assertion followed the failing norm assertion and never executed. Original CI offset words, multipliers and gap were not retained, so this investigation does not invent them or certify that original result under the replacement test. [Actual run755](https://github.com/wa-pis/ariadnes-thread/actions/runs/52645456580).

The local experiment repeated all four scales three times against both frozen first181 and continuous183. On each platform the two source generations agree exactly and all repetitions are stable:

|scale|Mac norm errors, gate units|Linux norm errors, gate units|Linux exact true objective gap|Linux certificate gap|
|---|---|---|---|---|
|1/256|1.7763568394002505e-15,0|1.7763568394002505e-15,0|2.7755575615628914e-17|2.7755575615628914e-17|
|1|0,0|0,0|0|0|
|256|0,0|0,1.545430450278218e-13|3.858025010572449e-15|3.913536161803736e-15|
|4096|0,0|0,0|0|0|

The exact original4096 endpoint did not reproduce. The Linux environment uses the same Python3.12.14, NumPy1.26.4, SciPy1.17.1, pthread OpenBLAS0.3.34 and associated numerical-library Conda builds as CI;43of46package URLs match the389package CI lock. Three transitive packages differ. Linux is AMD64 user emulation on an ARM Colima VM, with a different kernel/glibc and CPU. Its default Barcelona BLAS kernel and forced Nehalem/Prescott kernels give identical selected words. Forced Haswell/Sandybridge fail NumPy's import sanity check before solving; those unsuccessful attempts remain retained. This isolates a test-contract defect and demonstrates platform-sensitive optimizer words, but does not identify a particular BLAS kernel as the cause of the original CI endpoint.

An independently authored standard-library Fraction oracle rederived all27constraints, supplied-dual stationarity/complementarity, exact weak lower bound, true analytic gap and norm rounding for all48saved proposals:48passed. Full offsets, original offsets, multipliers, raw SLSQP/dual returns and arithmetic certificates remain in the saved JSON. A false SLSQP success flag is not an admission criterion; several status8returns nonetheless produce independently certified selected commands.

The replacement test keeps all four scales and requires exact box/response feasibility and `0<=D<=Fraction(certificate.gap_fraction)<1/10**10`, where

```
D=(delta0+delta3)/4
  +(delta0**2+z1**2+z2**2+delta3**2+z4**2+z5**2)/8,
deltaj=zj+1, f*=1/4.
```

It reconciles fine/coarse norms with independently rounded affine residuals using adjacent binary64 squares, and rejects one-ulp bound violations, a feasible-0.999 nonoptimum, and inconsistent reported norms. This replaces the unsupported endpoint tolerance with an exact mathematical accuracy contract. The1e-10gap requirement and every physical gate remain unchanged; there is no skip/xfail. Candidate tests pass7on both Mac and Linux under both old1e-10 and proposed1e-12 solver margins; Ruff passes. Fresh full qualification and actual future CI success remain required.

The separate actual saved-scoped input also passes all three revised margin regressions on Linux. Its1e-12candidate has gap1.8173116718299336e-9 below unchanged1e-7, zero primal violation, complementarity1.8156426346411287e-9 and stationarity7.78894405475929e-12. Its reductions are **1.764011263847351 and4082.3718820562062 gate units**, respectively **17.64011263847351m and0.40823718820562065m/s** using unchanged10m and1e-4m/s scales. An earlier agent update mislabeled these raw reductions as SI; this report corrects the units and leaves the raw diagnostic unchanged. These are affine forecasts, not accepted physical progress. Full proposal and nine raw return records are retained.

No canonical edits, Git mutations, CI retriggers, claims, Tudat/SPICE imports or physical propagations were performed by this investigation. NumPy/SciPy numerical routines were intentionally used. Both temporary Colima sessions ended; no containers remain, every profile is stopped, configuration SHA1374ea24f1a46c5a99e1deb91dd8657a3b9ec7962224cadffebb6b27b1af2489 and original Docker context `colima-pg17-three-servers` match their initial values. Host wait4 receipts are identified as host resources and do not claim VM process CPU/RSS; the saved-input diagnostic separately measures its own Linux process.

CI756 remained in_progress at the final recorded API read for HEAD0c0adc26fe38b72b5de6f029a0ab75a600b87711; this is a snapshot, not a success claim. [Actual run756](https://github.com/wa-pis/ariadnes-thread/actions/runs/52715125954).

The JSON report pins all important primary evidence. Original network/probe/unsupported-core failures remain external. One failed GitHub download stderr contains a temporary signed download URL: publish the explicitly redacted copy and its original-byte descriptor, keeping original stderr external. Conda environment/cache directories are disposable runtime data and must not be published. Candidate and experiment author: custody_ci. Independent mathematical oracle author: ci_oracle_review.
