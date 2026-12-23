# 0451 — Retain the exact-hour checkpoint coast

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted evidence retention under standing continuation authorization.
- Implementation/verification: E44.3 consumed once; separate guarded cold audit passes. Independent saved-evidence review and archival verification are recorded below.
- Scope: E44, M3/task 3.9; fixed `d0004-t0001`, 2000/500 kg, dates, forces/kernels, TNW, actual case39 commands, original T2/T3 words and all scientific/native gates.
- Measured revision: `238e52338bbcebedbbe14864c9e1595b4ed0935b`, clean and independently verified on actual `origin/dev` before dispatch.
- Related: [ADR0450](0450-design-exact-hour-checkpoint-coast.md), [E44 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e44--construct-exact-native-coast-endpoints), [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-construct-native-coast-endpoints-through-fixed-gated-checkpoints).
- Supersedes: none. Consumed E41/E42/E43 results and original refusals remain immutable.

## Context and constraints

E43 preserved a native day-end equality refusal of +2⁻⁴¹ s. ADR0450
selected a restricted endpoint construction: the original fresh burn,
23 fixed whole-hour endpoints and the original final same-hour partial
endpoint. Restarting adaptive integration is a new numerical method;
keeping T2/T3 settings does not make the old uninterrupted coast identical.

E44.2 qualified the actual optional maintained entry, controller, origin
reuse, local7/native carry and separate cold auditor. Both frozen full lanes
passed: 11,514 portable tests (43 explicit historical skips) and 531 live
tests without skips. The earlier qualification failures and two test-only
corrections remain preserved in ADR0450. No production gate, physical model,
scientific tolerance or consumed episode was relaxed to obtain these passes.
The qualification was committed, pushed and independently remote-verified
before fresh exact-input/source/resource preflight, which attempted zero arcs.

The declared question is whether this fixed case39 ladder reaches every
scheduled native boundary, including the original day endpoint, with exact
burn-prefix preservation and accepted T2/T3 agreement. This episode does
not include a new fit, long transit, reverse Mars branch or arrival burn.

## Options considered and decision

Retain the one prescribed run and its one independent cold audit. The run
answered the declared endpoint-construction question; no repeat or altered
checkpoint schedule is needed to classify its saved outcome. The rejected
snap/reset/relabel/interpolation alternatives and broader numerical backend
changes from ADR0450 remain unselected. This result authorizes no automatic
replay or expansion of the scientific recipe.

## Observations

The sole maintained invocation completes all **50 native arcs**: one original
burn and 24 coast segments for T2, then the same topology with a fresh T3
environment, burn, local state, mass and logical-coast origin. Each profile
accepts all 25 endpoints. The T2 original scientific burn prefix matches
its archived reference exactly. No first error or cancellation is present.

All **150 original native epoch checks pass**, and all 50 terminal capsules
are complete. Both capture sessions remain `armed`, with no failed witness
or capture error. All 46 whole-hour coast domains and both final same-hour
domains pass their restricted source proof; the two original burns use the
separate original-burn admission. Each profile reaches the original native
day endpoint `(272576, 0x1.2dabd6ab00000p+11)` exactly.

The independent cold audit accepts native/local7 joins, original scientific
guards, coast-mass constancy and install-once/validated-reuse origin custody.
No epoch snapping, state relabeling, local-state reconstruction by SSB
subtraction, origin rebasing or adaptive checkpoint search occurred.

All 25 T2/T3 endpoint comparisons pass the unchanged inclusive gates:

| Quantity | Maximum observed difference | Gate |
| --- | ---: | ---: |
| Position | 0.0044823975240341 m | 10 m |
| Velocity | 0.00000006464859335227998 m/s | 0.0001 m/s |
| Mass | 0.00000000005502442945726216 kg | 0.000001 kg |

The maximum position difference occurs at the day endpoint; maximum speed
difference occurs at burn cutoff. At the final endpoint, speed differs by
`5.318774437630798e-08 m/s`. These are differences between two prescribed
numerical profiles, not errors relative to a physical truth trajectory.

## Interpretation and limitations

The saved outcome is **`checkpoint-profiles-confirmed`**. Process success,
artifact validity, capture completeness, all reached native gates and full
profile agreement pass separately. This establishes that the qualified
fixed ladder works for this retained case39 one-day path under its pinned
source/API/environment authority. It does not repair the consumed E43 run
or prove arbitrary native endpoints or other checkpoint domains safe.

Terminal source-sequence attribution remains conditional on the qualified
hidden copy/rollback bridge. Saved adjacent native keys and clone replay
are observed; hidden C++ intermediate values are not directly observed.
`direct_internal_observation`, `physical_validation` and `target_closure`
remain false. M3/task 3.9 is open; the accepted case30 mission seam remains
14,393,288,539.423601 m / 978.8658704760733 m/s, without a new full-transfer
measurement in E44.

## Evidence and verification

The [outcome](experiments/0451-checkpoint-outcome.json) binds the
[retention index](experiments/0451/retention.json), compressed raw archive,
[original cold audit](experiments/0451/run-audit.json), [independent saved
review](experiments/0451/independent-saved-review.txt) and exact resource/claim records. The sealed run stays byte-for-byte
unchanged; its cold audit and outer logs remain outside its digest tree.
Every archived member is verified by path, size and SHA256.

The maintained audit ran once in a fresh isolated process with
TudatPy/SPICE/NumPy/SciPy imports forbidden and absent. It performed no new
SPICE query or integration. The additional saved-evidence review does not
repeat the maintained audit or scientific dispatch. The first external review
attempt used compact plan JSON where the plan contract requires indented
canonical JSON plus newline and failed immediately. Only the external v2
reviewer's encoding expression was corrected; original script/combined log,
corrected script/combined log and successful review remain in the
[attempt index](experiments/0451/review/attempt-index.json). Neither original
separate stream was captured, so none is fabricated. No run data, maintained
source, native dispatch or cold-audit claim was changed or repeated.

| Measurement | Elapsed seconds | CPU seconds | Peak RSS bytes |
| --- | ---: | ---: | ---: |
| Fresh preflight, zero arcs | 4.607685583 | 4.263196 | 544,948,224 |
| Directly awaited mission invocation | 159.506111208 | 159.300421 | 919,470,080 |
| Separate cold audit | 8.907901708 | 8.898584 | 738,426,880 |

The inner mission process reports 156.903201375 s and 156.643351 CPU seconds;
its payload accounting is 70,135,119 bytes excluding `process.json`. RSS is
the directly awaited process high-water value in Darwin bytes. Both profile
evaluators returned, so 50 attempted arcs are exact rather than a retained
lower bound. Ephemeris query counts were not instrumented and remain unknown;
arc count is not query count. No artificial research quota was introduced.

Runtime sources, tests, dependencies and the protected educational model
are unchanged from qualified `238e523`. The checkout remained clean through
the run and sole cold audit, before result documentation. Successful full
suites were not repeated on this unchanged runtime. Result checks cover
saved independent review, archive member/source digests, JSON, local links,
protected bytes, diff, Ruff and strict OpenSpec.

## Consequences and revisit conditions

E44.3 and its cold audit are consumed. Preserve the old refusal and this
successful new-method evidence separately. The next useful unit is a
prospective design for using the verified numerical construction in the
next mission computation, with explicit domain and scientific acceptance
checks. This record itself queues no fit, resumed E41, long transit,
reverse-Mars branch or arrival burn. Any wider numerical recipe needs its
own prospective scope and qualification; physical target closure remains
an independent obligation.
