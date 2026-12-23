from pathlib import Path
repo=Path('/Users/agrudin/dev/my/ariadna')
adr=repo/'docs/adr/0448-design-native-terminal-time-roundtrip.md'
text=adr.read_text().replace('E43.1 design verified; E43.2 in progress, not qualified; E43.3 not started.', 'E43.1 verified; E43.2 implementation and qualification verified; E43.3 not started.')
old='Runtime suites were not repeated for E43.1. E43.2 artificial checks and\nnative-free retained admission pass; the first controlled qualification\nrefused before its first zero-ODE integration. The supported v2 backend is\nprospectively fixed, not yet native-qualified. Full suites and E43.3 have\nnot run; no source-sequence cause or endpoint repair is established.\n'
assert old in text
text=text.replace(old,'''Runtime suites were not repeated for E43.1. E43.2 is now qualified at the
exact source inventory in its [fresh receipt](experiments/0448-native-terminal-qualification.json),
measured on base `b6d86c637e77c6fb9ffd2410bbc7c8dece285e86` plus the retained
implementation diff. Final artificial checks passed 155 cases; retained
static admission authenticated 151 runtime sources and 27 installed pins
without native/scientific imports. The first custom-state qualification
refusal remains preserved separately; it was not retried or erased.

Supported v2 controls passed all 27 independent checks (18 Time controls,
nine manufactured zero-ODE simulator arcs). The separate cold audit of the
full-suite raw bridge passes with no TudatPy, SPICE, SciPy or NumPy imports.
Its identity bridge is **conditional-lossless-saved-domain**, never direct
internal observation. Each zero-ODE simulator was attempted and returned
once in that qualification lane; the earlier focused v2 lane is separately
retained, not silently counted as zero additional work.

Frozen complete portable qualification passed **11,241** tests, with 42
unchanged opt-in historical skips and 530 live tests deselected; full live
qualification passed **530**, with 11,283 deselected and no skips. All 3,486
nonignored checkout files, Git status and HEAD stayed identical across both
lanes. Outer portable wall/CPU were 3,813.315599/3,773.811725 s, maximum RSS
1,875,460,096 bytes; live wall/CPU were 620.589606/618.843885 s, maximum RSS
1,153,204,224 bytes (Darwin wait4 for each directly awaited pytest process).
[Raw results and snapshots](experiments/0448-qualification/verification/full-complete.json)
and [development failures/reviews](experiments/0448-qualification/development-and-reviews/e43-v2-final-entry-review.txt)
are retained without replacing earlier evidence. Ruff and strict OpenSpec
pass. No successful full lane was repeated on unchanged code.

The recorder remains default-off, and the original witness/error precedes
extra replay. A clone's mutation and `__iadd__` return are separate facts;
actual saved keys are never mutated. Actual save-step/seconds getters are
distinct from source-bound minor-step constructor arguments. Internal
arithmetic and Python-return-copy arithmetic remain separate. E43.3 has not
run; commit/push and independent remote verification are still mandatory
before its fresh preflight. There is no source-sequence attribution, epoch
repair, accepted failed endpoint or M3 closure at qualification completion.
''')
adr.write_text(text)
state=repo/'CURRENT_STATE.md'
text=state.read_text().replace('E43 controlled qualification passes; full suites next','E43.2 qualified; fresh terminal observation next')
text=text.replace('E43.2: 155 final artificial checks and native-free retained admission passed. Supported v2 controls: all 27 passed independent audit, including nine native zero-ODE arcs; full portable/live qualification remains pending. Installed custom-state TimeType refusal stays immutable.', 'E43.2: 155 final artificial checks, native-free retained admission and all 27 v2 controls passed independent audit; nine zero-ODE arcs. Full suites: 11,241 portable / 530 live passes, unchanged 3,486-file checkout; Ruff/strict pass. Installed custom-state refusal stays immutable.')
text=text.replace('Prior runtime qualified at 19e3b38: 11,086 portable / 529 live. E43.2 remains unqualified until frozen full suites, Ruff/strict and push.', 'The [fresh E43 receipt](docs/adr/experiments/0448-native-terminal-qualification.json) binds tested runtime/installed sources and conditional bridge. Next: qualified commit/push/remote verification, then one E43.3 preflight, fresh burn/conditional coast and cold audit. No endpoint repair.')
assert len(text.splitlines())<60
state.write_text(text)
tasks=repo/'openspec/changes/refine-physical-trajectory/tasks.md'
text=tasks.read_text().replace('- [ ] E43.2:', '- [x] E43.2:',1)
needle='Commit/push before retained capture; no E43.3 dispatch during qualification.'
assert needle in text
text=text.replace(needle,needle+' **Verified:** 155 final artificial checks, 27 controlled native challenges, 11,241 portable passes (42 historical skips) and 530 live passes (no skips); all 3,486 checkout files/status/HEAD frozen, Ruff/strict and independent reviews pass. The [fresh receipt](../../../docs/adr/experiments/0448-native-terminal-qualification.json) preserves the prior custom-state refusal and conditional bridge limits. E43.3 remains unstarted.',1)
tasks.write_text(text)
roadmap=repo/'openspec/ROADMAP.md'
text=roadmap.read_text().replace('It preserves the gate and distinguishes source consistency from direct internal attribution; no repair or new native work yet.', 'E43.2 is qualified: 11,241 portable and 530 live passes, 27 controlled challenges and independent cold bridge audit ([receipt](../docs/adr/experiments/0448-native-terminal-qualification.json)). The first custom-state qualification refusal is retained. The gate and conditional identity limits stay unchanged; E43.3 mission capture has not run and no repair is established.')
roadmap.write_text(text)
proposal=repo/'openspec/changes/refine-physical-trajectory/proposal.md'
text=proposal.read_text().replace('there are no artificial quotas. No native work, cause attribution, repair or\nfit occurred in this source-only design. E41/E42 remain consumed.', 'there are no artificial quotas. E43.2 qualification now passes 11,241 portable\nand 530 live checks, 27 controlled challenges and independent cold audit. The\nfirst controlled refusal remains immutable. No retained E43.3 mission work,\ncause attribution, repair or fit has occurred. E41/E42 remain consumed.')
proposal.write_text(text)
design=repo/'openspec/changes/refine-physical-trajectory/design.md'
text=design.read_text().replace('counts stay unknown; resource policy has no artificial campaign quotas.', 'counts stay unknown; resource policy has no artificial campaign quotas.\n\nE43.2 qualification is verified in [ADR0448](../../../docs/adr/0448-design-native-terminal-time-roundtrip.md):\n11,241 portable and 530 live passes, 27 controlled challenges and a separate\ncold bridge audit. Preserve the prior custom-state refusal. The supported\nseven-auxiliary-coordinate zero ODE is a qualification fixture, not a\nphysical mass model. E43.3 remains unstarted pending qualified push and\nfresh preflight; source consistency is not direct internal observation.',1)
design.write_text(text)
