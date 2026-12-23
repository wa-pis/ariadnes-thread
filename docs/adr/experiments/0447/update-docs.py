from pathlib import Path
repo=Path('/Users/agrudin/dev/my/ariadna')
adr=repo/'docs/adr/0447-retain-native-epoch-refusal-witness.md'
assert not adr.exists()
adr.write_text('''# 0447 — Retain the native epoch refusal and its exact operands

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted; preserve the single diagnostic and its limitations.
- Implementation: E42.2 qualified; E42.3 consumed and independently audited.
- Scope: E42.3, M3/task 3.9, fixed `d0004-t0001`, 2000/500 kg and two burns.
- Measured revision: `19e3b38064edebe98212d762228ae1949981de66`.
- Related: [ADR0446](0446-design-native-epoch-refusal-capture.md), [ADR0445](0445-retain-adaptive-seam-correction.md), [E42 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e42--diagnose-the-exact-native-epoch-refusal).
- Supersedes: none. Original gates and all historical evidence remain authoritative.

## Context and constraints

E41 stopped at case39's day-coast native epoch gate without recording its
rejected operands. E42 is the separately qualified observational recipe:
one fresh original T2 departure and its conditional day coast, in the same
full-span environment and order. The archive is a comparator, never a reset.
No optimizer, T3, long transit, reverse Mars branch or E41 continuation is
part of this diagnostic. There is no artificial resource quota.

[Static admission](experiments/0447/static-admission.json) and the
[native preflight](experiments/0447/preflight.json) passed against the clean,
pushed measured revision and committed qualification SHA256
`5ea6bdfd94e7ff6978a2519069ae16871956e298af7fdc62c062c2ef6c0fc0fd`.
Preflight prepared resources but attempted zero arcs. The single maintained
`run` then attempted exactly two arcs. No sources changed between qualification,
preflight, execution and the independent cold audit.

## Observations

The [process](experiments/0447/run/process.json) and sole separate
[cold audit](experiments/0447/run/audit.json) returned successfully.
Artifact validity, complete lossless capture and diagnostic assessment all
pass. The scientific outcome is **`epoch-refusal-captured`**; the day coast
is **incomplete**, with its original blocked profile and error preserved.
The audit's `scientific_assessment_complete` concerns assessment of this
partial diagnostic record, not a completed trajectory or successful epoch gate.

The fresh departure matches every archived case39 scientific field exactly,
including scheduled/native words, local and SSB endpoints, mass, origins,
ordered history and sampled guards. The [prefix receipt](experiments/0447/run/prefix.json)
is `true`. Its 16,999 saved history rows and 33,997 sampled checks match;
the fresh seven-component cutoff state, including mass, is carried into the
coast. Departure is complete; coast retains 1,228 history rows and 2,455
sampled checks, with no sampled guard rejection. Its final state is not
promoted to an admitted endpoint.

### First original failed predicate

All five earlier native epoch checks pass. The sixth, ordinal 5, is the
[day-coast end receipt](experiments/0447/run/epoch-capture/epoch-check-00000005.json).
It losslessly records these native Time components (periods are 3,600 s):

| Operand | Full periods | Seconds within period, binary64 hex |
| --- | ---: | --- |
| Actual | 272576 | `0x1.2dabd6ab00001p+11` |
| Expected scheduled constructor | 272576 | `0x1.2dabd6ab00000p+11` |
| Returned native actual − expected | 0 | `0x1.0000000000000p-41` |

Native equality returns the literal boolean `False`. The first original
predicate, `equal_is_not_true`, is therefore true and raises the unchanged
`ValueError: actual native boundary differs from the scheduled constructor`.
Later predicates are short-circuited; do not describe them as evaluated.
Both projected absolute labels have the same binary64 word,
`0x1.d3e8ab6af5aacp+29` TDB seconds since J2000, but that projection hides
the represented difference. All public states use SI, SSB/J2000.

The independent rational reconstruction finds **actual − expected =
+1/2,199,023,255,552 s = 2⁻⁴¹ s ≈ 0.454747350886 ps**, exactly one ULP
of this within-period seconds member. In this occurrence the separately
returned native subtraction and projected offset equal that same value;
its subtraction rounding error is exactly zero. The actual, expected and
difference operands each pass native scalar reconstruction equality,
native-zero subtraction equality and zero projection. No native operand
is inferred merely from its absolute float label.

This attributes the immediate predicate and magnitude of the **new**
occurrence. It does not locate the upstream operation that created the
extra ULP. The historical case39 has no equivalent operand witness, so
matching prefix and error text do not prove its exact operand difference.
No result establishes harmlessness, infeasibility or a safe repair.

## Options considered

- Accept the shared projected label, snap the epoch or relax equality:
  rejected; this would change the integrity gate rather than explain or
  repair the creation of the distinct native endpoint.
- Retry or continue the fit using the partial coast: rejected; the first
  diagnostic refusal is the recipe's stopping condition.
- Preserve the complete witness and design the next exact-epoch construction
  investigation from it: selected, without adopting a repair here.

## Decision and rationale

Retain raw histories, all six epoch sidecars, original first error,
qualification, preflight, stdout/stderr, process resources and the single
cold audit. E42.3 is consumed. The original inequality still refuses the
endpoint. E41's last accepted center remains case30; its strict seam is
unchanged at 14,393,288,539.423601 m / 978.8658704760733 m/s.
No correction, accepted optimization node or physical closure is added.

A next prospective recipe may inspect native endpoint construction and
qualify an exact-epoch-preserving solution while retaining the original
comparison gate, mission, force model and tolerances. It must distinguish
an upstream construction repair from merely relabeling or accepting the
rejected endpoint. No such repair or new native dispatch is authorized by
this result record alone; ordinary in-scope design remains covered by the
standing continuation authorization.

## Consequences and revisit conditions

The missing operand evidence is now available for a reproduced occurrence,
so the next investigation can test a specific representation discrepancy.
The two-arc path cannot establish strict Mars seam/orbit closure, full
trajectory numerical agreement, external physical accuracy or mission
safety. M3/task 3.9 remains open. Any changed implementation needs fresh
qualification and an independently audited prospective recipe; consumed
E41/E42 executions must not be replayed automatically.

## Evidence and verification

The [outcome record](experiments/0447-native-epoch-outcome.json) and
[retention inventory](experiments/0447/retention.json) bind immutable raw
artifacts. Process wall/CPU time was 75.570490 s / 73.145959 s, with
5,930,251 bytes in 15 files before the process and audit receipts. Peak
process RSS was 690,503,680 Darwin bytes. The external dispatch wrapper
measured 77.024432 s; the separate guarded cold audit measured 1.916584 s
wall / 1.840860 s CPU, peak RSS 444,579,840 bytes. Hardware admission reported
14 logical CPUs, 38,654,705,664 bytes physical memory and 227,564,548,096
bytes free disk before dispatch. No artificial cap was imposed.

Native per-query ephemeris counts were **not instrumented**, and preflight
elapsed time was not independently timed; both remain explicitly unavailable.
Two native arcs do not imply two ephemeris queries. This is a resource
observability limitation relative to ADR0446, not complete query accounting.
Do not repeat the scientific run to fill these missing metrics.
The [run stderr](experiments/0447/run.stderr) preserves one TudatPy mass-rate
deprecation warning; preflight and audit stderr are empty. No failure
traceback replaced the handled scientific refusal.

The cold audit executed the maintained isolated entry with TudatPy, SPICE
and SciPy imports forbidden; attempted and imported forbidden modules are
both empty. It independently reconstructed scalar witnesses and checked
original scientific history, guard, prefix, carry, source, resource and
file custody. Separate [factual](experiments/0447/reviews/factual.txt) and
[numerical](experiments/0447/reviews/numerical.txt) read-only reviews assess
the raw result without new native/SPICE work or a second production audit.
Raw pins, exact arithmetic, local links, JSON/diff and strict OpenSpec are
checked for this evidence-only stage. The successful E42.2 full software
suites and Ruff are not repeated on unchanged runtime/test sources.
''')

replacements={
 'docs/adr/0446-design-native-epoch-refusal-capture.md':[
  ('- Implementation: E42.2 implemented and qualified; E42.3 retained capture is unrun.',
   '- Implementation: E42.2 qualified; E42.3 consumed and independently audited in [ADR0447](0447-retain-native-epoch-refusal-witness.md).'),
 ],
 'docs/adr/README.md':[
  ('- [0446 — Capture the exact native epoch refusal](0446-design-native-epoch-refusal-capture.md) — accepted E42 observational design; unchanged gate, E42.2 qualified (11,086 portable / 529 live); one conditional two-arc retained capture remains unrun.',
   '- [0447 — Retain the exact native epoch witness](0447-retain-native-epoch-refusal-witness.md) — E42.3 independently audited; exact burn prefix, two arcs, day endpoint refused by +2⁻⁴¹ s native difference; no gate relaxation or fit.\n- [0446 — Capture the exact native epoch refusal](0446-design-native-epoch-refusal-capture.md) — accepted E42 observational design; E42.2 qualified (11,086 portable / 529 live); single retained capture consumed in ADR0447.'),
 ],
 'openspec/ROADMAP.md':[
  ('The retained E42.3 capture and resumed fit have not run.',
   '[ADR0447](../docs/adr/0447-retain-native-epoch-refusal-witness.md) retains the single E42.3 diagnostic: exact burn prefix, two arcs, six complete witnesses; day-coast end equality refuses a +2⁻⁴¹ s native difference hidden by absolute float projection. The cold audit passes; no fit or gate change. Next is a prospective exact-epoch construction investigation, not an E41/E42 replay.'),
 ],
 'openspec/changes/refine-physical-trajectory/proposal.md':[
  ('preserves the reviewed source identities and first oracle failure. E42.3 real\ncapture remains unrun and follows only after qualified push and preflight.',
   'preserves the reviewed source identities and first oracle failure.\n[ADR0447](../../../docs/adr/0447-retain-native-epoch-refusal-witness.md) retains\nthe consumed E42.3 diagnostic: exact fresh burn prefix, two arcs, six complete\nwitnesses, and a day-coast end refusal of +2⁻⁴¹ s despite equal projected labels.\nThe independent cold audit passes; no gate change or fit occurred. Next is\na prospective investigation of exact native endpoint construction.'),
 ],
 'openspec/changes/refine-physical-trajectory/design.md':[
  ('E42.3 remains unrun.',
   '[ADR0447](../../../docs/adr/0447-retain-native-epoch-refusal-witness.md) retains\nthe consumed E42.3 diagnostic and passing cold audit. The fresh burn prefix\nmatches exactly; day-coast end actual/expected native seconds differ by\n+2⁻⁴¹ s while their absolute projected words agree. Equality is literally\nfalse and the unchanged first predicate refuses. This attributes the new\noccurrence, not its upstream creation or historical case39 operands. No\nrepair, resumed fit or replay is adopted; a prospective recipe and new\nqualification are required. Native query count remains unmeasured.'),
 ],
 'openspec/changes/refine-physical-trajectory/tasks.md':[
  ('E42.3 remains unrun.', 'E42.3 is consumed in ADR0447.'),
  ('- [ ] E42.3:', '- [x] E42.3:'),
  ('No T3, optimizer, response completion, automatic retry or E41 continuation; scientific gates stay unchanged.',
   'No T3, optimizer, response completion, automatic retry or E41 continuation; scientific gates stay unchanged. **Retained:** [ADR0447](../../../docs/adr/0447-retain-native-epoch-refusal-witness.md); two arcs, exact prefix, six complete witnesses, `epoch-refusal-captured`, independent cold audit passed. The new day endpoint differs by +2⁻⁴¹ s natively; no upstream-cause/repair claim. Actual wall/CPU/RSS/disk/arc evidence retained; native query count unavailable. No retry or fit.'),
 ],
}
for relative, pairs in replacements.items():
 path=repo/relative
 text=path.read_text()
 for old,new in pairs:
  assert text.count(old)==1,(relative,old,text.count(old))
  text=text.replace(old,new)
 path.write_text(text)
p=repo/'CURRENT_STATE.md'
t=p.read_text()
start=t.index('## Current:')
end=t.index('\n## Prior:',start)
t=t[:start]+'''## Current: E42.3 captured the exact native epoch refusal

[ADR0447](docs/adr/0447-retain-native-epoch-refusal-witness.md): two arcs, exact fresh case39 burn prefix, six complete witnesses; cold audit passed.
Day-coast end native equality refuses +2⁻⁴¹ s (about 0.455 ps), hidden by the same absolute float label.
This attributes the new predicate/magnitude, not the upstream creation or historical operands.
[Outcome](docs/adr/experiments/0447-native-epoch-outcome.json) preserves errors, scalar proofs and resources; native query count unmeasured.
No gate relaxation, repair, fit or retry. E41's accepted case30 seam stays 14,393,288.539 km / 978.865870 m/s.
[ADR0446](docs/adr/0446-design-native-epoch-refusal-capture.md): unchanged sources qualified, 11,086 portable / 529 live; no full-suite rerun for result docs.
Next: prospective native endpoint construction investigation and qualified exact-epoch solution; E41/E42 consumed.
Automation follows standing continuation authorization, without artificial quotas; M3/task 3.9 remains open.
''' + t[end:]
assert len(t.splitlines())<60
p.write_text(t)
print('Updated ADR0447, six current records and ADR index; CURRENT lines',len(t.splitlines()))
