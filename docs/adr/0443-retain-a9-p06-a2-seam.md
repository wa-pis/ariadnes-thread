# 0443 — Retain the A-9 / p06-a2 seam response

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted; preserve the outcome and stop.
- Measured revision: `19543c0ac03eb5525b1e06003b0d8a3ec355c6fb`.
- Scope: E40.3, `d0004-t0001`, fixed spacecraft, orbital family and force model.
- Related: [ADR0442](0442-design-a9-p06-a2-seam.md), [OpenSpec E40](../../openspec/changes/refine-physical-trajectory/tasks.md#e40--measure-the-a-9--p06-a2-seam-response).

## Observations

[Resource preflight](experiments/0443/preflight.json) admitted exact inputs
without a spacecraft arc. [Process](experiments/0443/process.json) ran for
3070.949 s and binds 185 files.

The [offline audit](experiments/0443/audit.json) accepted the byte and scope custody.
E40.3 retained **120 native arc attempts** across **29 baseline/stencil pairs** and one correction.
Disposition: `first-step-confirmed`. The baseline replay was retained and compared per side to E40.1.
Baseline at TDB `0x1.db69bc81d7d70p+29`: 1.710624098e+10 m, 1514.230601 m/s and 1.630269253e-10 kg (SI, SSB/J2000).

Fine normalized singular values: [98990124.72, 11479807.05, 9199268.268, 1966127.058, 928808.2887, 131542.3236].
Effective rank: **6 / 6**; empirical SVD floor 1767.896491; resolved condition 752.5344087.
Resolved signs agree: True. Resolved position/velocity blocks: [True, True].
Empirical noise floors: 1.41052992 m and 1.480621247e-07 m/s.
Both signed Jacobians and their separate block responses are recorded in the audit.

Column response per one normalized coordinate unit (physical row units):

| Control unit | Fine position (m) | Fine speed (m/s) | Coarse position (m) | Coarse speed (m/s) |
| --- | ---: | ---: | ---: | ---: |
| A-9 azimuth (1 deg) | 703112905.4 | 83.19866759 | 703125677 | 83.20094767 |
| A-9 elevation (1 deg) | 567370311.1 | 58.56653751 | 567374475.5 | 58.56756825 |
| A-9 duration (10 s) | 430274697.3 | 53.67443578 | 430274911.4 | 53.67446376 |
| Mars azimuth (1 deg) | 148359.3378 | 96.70425288 | 148358.328 | 96.70347785 |
| Mars elevation (1 deg) | 147861.9426 | 92.96069861 | 147860.9032 | 92.95990264 |
| Mars duration (10 s) | 27873.27671 | 13.32601743 | 27873.29184 | 13.3260201 |
| Mars cutoff phase (1 deg) | 403562.319 | 171.1443842 | 403556.4459 | 171.1413586 |

Normalized proposed offsets: (-1, -0.9999999937, 0.9999999076, -0.9996811796, 0.9999770716, 0.9576419477, -0.9998119292).
Active box bounds: [-1, -1, 0, 0, 0, 0, 0].
Fine predicted reductions: 1513091100 m and 272.6038975 m/s.
Coarse predicted reductions: 1513113461 m and 272.6051359 m/s.

Measured reductions: 1443010604 m (95.37% of fine prediction) and 274.688087 m/s (100.8%).
Remaining seam: 1.566323038e+10 m and 1239.542514 m/s.
Dry-mass reserve 193.7836104 kg; inbound hyperbolic screen True, radial -1317.785965 m/s, energy 5617564.651 J/kg, eccentricity 4.500839003.
Minimum ordered epoch margin 2624.516238 s; minimum elevation margin 1.326449831 rad.

## Interpretation

This is a local response experiment from fixed initial approximations.
It does not establish Mars orbit closure, full transfer feasibility,
physical validation against external truth or mission safety. Native
guard checks cover the sampled entries and histories. The experiment is
consumed; do not extend the optimizer or repeat the run under this record.
M3/task 3.9 remains open.

## Verification

A separate process reconstructed raw native state joins and coepoch ephemerides,
verified mass transfer, recovered signed Cartesian components, and
recomputed conditioning and block reductions from the retained data.
It did not run native dynamics or invoke a second optimization.
Byte custody, local links, diff and strict OpenSpec were checked. This
evidence-only update does not repeat the E40.2 software qualification.
