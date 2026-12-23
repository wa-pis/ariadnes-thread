from pathlib import Path
repo=Path('/Users/agrudin/dev/my/ariadna')
adr=repo/'docs/adr/0449-retain-native-terminal-time-roundtrip.md'
assert not adr.exists()
adr.write_text('''# 0449 — Retain the native terminal-time reconstruction

- Date: 2026-12-23 (Europe/Samara)
- Decision status: accepted evidence retention under standing continuation authorization.
- Implementation/verification: E43.3 consumed once; separate cold audit and two saved-evidence reviews pass. No repair implemented.
- Scope: E43, M3/task 3.9, fixed `d0004-t0001`, 2000/500 kg, dates, forces/kernels, TNW, commands, T2 profile and all gates.
- Measured revision: `32c1d17e474ff6bd83830e2828f4ffd509510036`, independently verified on `origin/dev` before dispatch.
- Related: [ADR0448](0448-design-native-terminal-time-roundtrip.md), [E43 tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e43--identify-the-native-terminal-time-round-trip).
- Supersedes: none. Consumed E41/E42 evidence, scientific criteria and native equality remain unchanged.

## Context and constraints

E42 retained a complete day-end native mismatch of +2⁻⁴¹ s but lacked its
saved predecessor. E43 qualified the optional adjacent-key recorder,
source-sequence rational oracle, conditional copy/rollback bridge and actual
cold entry. Its [qualification](experiments/0448-native-terminal-qualification.json)
passed 11,241 portable and 530 live tests, plus 27 controlled challenges;
the first custom-state qualification refusal remains immutable.

This observation preserves the full-span environment/order and performs
one fresh original case39 T2 burn and its conditional day coast. Fresh state
and mass carry and exact archived scientific burn-prefix comparison are
mandatory. Additional proofs follow the sealed original decision/witness;
failed endpoints cannot become accepted. No artificial resource quota was
introduced, and no fit, repair, T3, transit, reverse branch or retry occurred.

## Options considered and decision

Retain the complete observation and its independent saved-only audit; this
answers the declared source-sequence question. Repeating the consumed run
or accepting its equal projected float label would not preserve that
question or its exact gate. Neither action was performed. A new endpoint
construction method requires its own prospective design and qualification.

## Observations

Fresh preflight passed at the clean, pushed qualified revision. Exactly two
mission arcs were attempted. The burn completed and matched the archived
scientific prefix exactly. Both compressed scientific arc files are also
byte-identical to E42's corresponding files. The coast preserves the same
original `ValueError: actual native boundary differs from the scheduled constructor`.
The maintained process returns successfully with a blocked scientific row;
its success is distinct from endpoint acceptance.

All six epoch witnesses are complete; the first five pass and the day-end
witness (ordinal 5) refuses native equality. Its actual split Time is
`(272576, 0x1.2dabd6ab00001p+11)` versus scheduled
`(272576, 0x1.2dabd6ab00000p+11)`. Their difference is exactly
`1/2199023255552 s` (about 0.454747350886 ps); native subtraction adds no
rounding error. The absolute float labels still agree.

Two terminal capsules are complete and independently source-consistent.
The burn has 16,999 saved keys and adjacent tail ordinals 16,997/16,998;
the coast has 1,228 and tail ordinals 1,226/1,227. Full row digests, actual
native adjacency/count/order, unchanged saved keys and sealed epoch operands
bind the observations. Actual save-every-step/disabled-seconds getters stay
separate from the source-bound minor-step constructor receipt.

For the day coast, the saved predecessor is
`(272575, 0x1.cf39a6a4bf8aap+10)`. The pinned source sequence gives:

1. Exact mathematical remaining duration:
   `9148968433484715/2199023255552 s` (about 4160.469158471058 s).
2. Scalar terminal step: `0x1.040781ac501d6p+12`, rounded upward by
   exactly `1/2199023255552 s` on this 53-bit ABI. The exact duration is
   the midpoint between `...1d5p+12` and `...1d6p+12`; nearest/even selects
   the upper, even-significand word.
3. Step-Time construction and component addition reproduce the observed
   terminal `(272576, 0x1.2dabd6ab00001p+11)` exactly. The reconstructed
   minus observed difference is zero; the scheduled target still differs.

The fresh native clone agrees with this independent rational sequence.
Explicit `__iadd__` mutates the clone and returns `None`; those observations
are recorded separately. Original saved keys remain unchanged. The burn
control capsule has zero scalar rounding residual and lands exactly.

## Interpretation and limitations

The declared diagnostic question is answered: **the captured saved
predecessor and qualified source sequence reproduce the extra component
ULP**. This supports scalarization as the mechanism in this new observation
**conditional on the qualified hidden copy/rollback identity bridge**.
The hidden C++ predecessor and intermediate values were not directly
observed. These are source-modeled intermediates, not internal telemetry,
and they do not prove an unobserved historical E41/E42 causal chain.

Artifact validity, process success, capture completeness and both
source-consistency checks pass. Both conditional bridge attributions pass;
direct internal observation is false. The day endpoint remains refused;
strict seam/orbit closure, physical validation and M3/task 3.9 remain open.
No numerical harmlessness, endpoint repair or new command pair is claimed.

## Evidence and verification

The [outcome](experiments/0449-native-terminal-outcome.json) binds the
[retained files](experiments/0449/retention.json), exact qualified sources,
[raw cold audit](experiments/0449/run/audit.json), both native capsules,
separate stdout/stderr and the original witness/error. One cold JSON audit
completed with no TudatPy, SPICE, SciPy or NumPy imports. Independent
[numerical](experiments/0449/independent-numerical-review.txt) and
[custody/source-semantics](experiments/0449/independent-custody-review.txt)
reviews read retained bytes only; neither repeats the maintained audit.

Fresh preflight outer wall time was 5.925780416 s, with zero attempted arcs.
The mission invocation took 78.163584958 s, CPU 77.990677 s and peak direct
child RSS 794,476,544 bytes. Its inner measured process was
76.015879292 s / CPU 75.696081 s. The separate cold audit took
3.590240125 s / CPU 3.415447 s / RSS 477,544,448 bytes. RSS uses Darwin
bytes. Exact file/byte totals and resource records are retained; native
ephemeris query counts were not instrumented and remain unknown.

Runtime sources/tests are unchanged from the successful qualification.
No full suite was repeated. Result verification covers independent reviews,
JSON/digests, local links, protected bytes, diff and strict OpenSpec. A
saved-data display-only `dict_keys` serialization failure before retention
is separately recorded; no scientific file or dispatch was changed by it.

## Consequences and revisit conditions

E43's observation is complete and consumed; do not repeat its run or cold
audit. Preserve E41/E42 and the first control failure. Advance to a
prospective source-supported method for constructing the scheduled native
endpoint while keeping the same physical problem and acceptance gates.
Check exposed API feasibility before new implementation or propagation;
no repair, optimizer or further native recipe is authorized by this result
record itself. Ordinary design work remains within standing project scope.
''')
p=repo/'docs/adr/README.md';text=p.read_text();p.write_text('- [0449 — Retain the native terminal-time reconstruction](0449-retain-native-terminal-time-roundtrip.md) — E43.3 consumed and independently audited; source-consistent scalar-step rounding reproduces the extra ULP under a conditional bridge; endpoint still refused, no repair.\n'+text.replace('E43.3 mission capture remains unstarted, no repair.','E43.3 result retained in ADR0449; no repair.',1))
p=repo/'docs/adr/0448-design-native-terminal-time-roundtrip.md';text=p.read_text().replace('E43.3 not started.','E43.3 consumed and independently audited in [ADR0449](0449-retain-native-terminal-time-roundtrip.md).',1)
text=text.replace('E43.3 has not\nrun; commit/push and independent remote verification are still mandatory\nbefore its fresh preflight.', 'This qualification preceded commit/push and independent remote verification.\n+E43.3 subsequently ran once after fresh preflight; [ADR0449](0449-retain-native-terminal-time-roundtrip.md)\n+retains its complete source-consistent reconstruction and unchanged refusal.').replace('\n+','\n')
p.write_text(text)
p=repo/'CURRENT_STATE.md';text=p.read_text();start=text.index('## Current:');end=text.index('## Prior: E40.3')
current='''## Current: E43.3 reproduces the terminal rounding mechanism

[ADR0449](docs/adr/0449-retain-native-terminal-time-roundtrip.md): one fresh burn/coast and one cold audit completed on qualified `32c1d17`; exact archived burn prefix and both scientific arc files match E42. Run/audit consumed; no repeats.
Two complete adjacent-key capsules are source-consistent. The coast's 4160.469 s terminal step rounds upward by exactly 2⁻⁴¹ s and reconstructs the observed native endpoint. This is conditional on the qualified copy/rollback bridge; hidden C++ values were not directly observed.
Six complete epoch witnesses: five pass, final equality still refuses. Original ValueError and saved keys remain unchanged. No repair or accepted failed endpoint.
E43.2 qualification: 11,241 portable / 530 live passes, 27 controlled challenges, frozen checkout, Ruff/strict; [receipt](docs/adr/experiments/0448-native-terminal-qualification.json). Runtime/tests unchanged; no full rerun.
Native invocation 78.164 s; independent cold audit 3.590 s, forbidden scientific imports zero. Query counts unknown. [Raw evidence](docs/adr/experiments/0449/retention.json) and independent reviews retained.
Next: design an exact native-endpoint construction method using exposed APIs, preserving commands/model/gates; no new native run or fit is queued by E43.
E41/E42/E43 consumed. Last accepted case30 seam remains 14,393,288.539 km / 978.865870 m/s; M3/task 3.9 open.
Automation remains active under standing continuation authorization, without artificial quotas; scheduler is authoritative.

'''
text=text[:start]+current+text[end:];assert len(text.splitlines())<60;p.write_text(text)
p=repo/'openspec/changes/refine-physical-trajectory/tasks.md';text=p.read_text().replace('- [ ] E43.3:', '- [x] E43.3:',1)
needle='No repair, fit, T3/transit/reverse branch, consumed E41/E42 replay or automatic retry; original gates remain authoritative.'
assert needle in text
text=text.replace(needle,needle+' **Verified [ADR0449](../../../docs/adr/0449-retain-native-terminal-time-roundtrip.md):** two fresh arcs, exact prefix, six complete epoch witnesses (five pass), two complete source-consistent terminal capsules. The coast scalar step rounds +2⁻⁴¹ s and reproduces the refused native endpoint under the qualified conditional bridge; no direct internal observation. One cold JSON audit and two saved-evidence reviews pass; process/capture success is separate from unchanged endpoint refusal and open M3/task 3.9. Runtime unchanged; full tests not repeated.',1)
p.write_text(text)
p=repo/'openspec/ROADMAP.md';text=p.read_text().replace('E43.3 mission capture has not run and no repair is established.', '[ADR0449](../docs/adr/0449-retain-native-terminal-time-roundtrip.md) retains E43.3: two fresh arcs, exact prefix, two complete source-consistent terminal capsules and passing cold audit. Scalar terminal-step rounding reconstructs the +2⁻⁴¹ s endpoint difference under a conditional identity bridge. Original equality still refuses; no direct internal observation or repair. Next is source-supported exact-endpoint construction design; strict M3 closure remains open.')
p.write_text(text)
p=repo/'openspec/changes/refine-physical-trajectory/proposal.md';text=p.read_text().replace('first controlled refusal remains immutable. No retained E43.3 mission work,\ncause attribution, repair or fit has occurred. E41/E42 remain consumed.', 'first controlled refusal remains immutable. [ADR0449](../../../docs/adr/0449-retain-native-terminal-time-roundtrip.md)\nretains the sole E43.3 observation: two complete source-consistent capsules\nand a passing cold audit. Scalarization reproduces the refused endpoint\nunder the conditional bridge; no direct internal observation, repair or fit.\nE41/E42/E43 remain consumed. Design exact-endpoint construction next.')
p.write_text(text)
p=repo/'openspec/changes/refine-physical-trajectory/design.md';text=p.read_text().replace('physical mass model. E43.3 remains unstarted pending qualified push and\nfresh preflight; source consistency is not direct internal observation.', 'physical mass model. [ADR0449](../../../docs/adr/0449-retain-native-terminal-time-roundtrip.md)\nretains E43.3 after qualified push and fresh preflight: exact prefix, two\nsource-consistent capsules and a passing cold audit. Scalarization accounts\nfor the observed +2⁻⁴¹ s under the conditional identity bridge; the original\nendpoint gate still refuses. Source consistency is not direct internal\nobservation. No repair or new native recipe follows automatically.')
p.write_text(text)
