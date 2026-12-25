# Measured E45 cost and next-campaign recommendation

E45.4 returned both forward profiles: **8,796 arcs, 911.553 s inner wall,
901.446 s CPU, 1.345 GB peak RSS and 1.454 GB retained payload before
process.json**. This is the aggregate of both profiles; no individual-profile
runtime is known. The outer wrapper's wider scope measured 1,106.09 s wall and
1,093.07 s combined user/system CPU. The independent cold audit is still
pending; await its positive result before the next design or scientific work.

Authenticated E41's different campaign needed 4,362.545 s inner wall for 154 new
arcs. Thus **4 versus 4,399 arcs is a topology ratio, not a 1,100-fold runtime
ratio**. A conditional linear projection of 28 *two-profile forward* workloads
at the observed E45 cost is roughly 7.09 h inner wall/40.7 GB payload, excluding
reverse branches, changed controls, audits and other overhead. This is neither
a measured batch nor a bound. Do not halve 911.553 s to invent T2 timing.

The preferred first continuation proposal needs **zero fresh native model
samples**: reuse authenticated fine/coarse J, the accepted secant/Broyden update
and complete saved partial current columns with the measured E45 signed baseline.
Use the existing SLSQP, separate frozen prediction audit and actual two-block
progress rule; current physical rank remains unknown. Spend a fresh full-ladder
T2 only on the promising correction, then full T3 if actual T2 progress passes.
Accept only after unchanged profile, native, physical and custody gates pass.

The existing four-arc E41 path remains an optional later screening/column-refresh
tool, not a prerequisite or acceptance proof. Its original epoch refusal risk
and fresh-source/campaign authority requirements remain. Measure its value if
model deterioration or closure precision calls for it; do not assume speed from
arc count or restart consumed E41.

Root-reported baseline differences are comfortably within the existing
same-profile gates (T2 0.2101 m/2.6661e-8 m/s; T3 0.1252 m/1.6553e-8 m/s).
Final T2/T3 agreement is 2.5852 m/3.9530e-7 m/s/2.7967e-11 kg. Unchanged
commands still leave a T2 seam of 14.3933 billion m/978.8659 m/s, with
189.25153835915376 kg reserve. This is a new numerical baseline, not a
correction, closure or physical-validation result.

Updated detailed review: `m3-multifidelity-strategy-review-01.md`. Only saved
process/result files were read; no project imports, tests, scientific calls,
replay, repository/index mutation or Git operation was performed.
