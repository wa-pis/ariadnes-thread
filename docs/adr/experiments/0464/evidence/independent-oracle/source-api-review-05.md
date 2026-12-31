# Independent final source and API review

The exact current source/API change passes this read-only review. This is not a
full, native, cold-seed or qualification verdict. The machine-readable review is
`source-api-review-05.json`, SHA256
`1ff76cab2b8b98dcb73fee8650490aef57b3605d8fdd4a639ab384c3cfb1a84d`.
Its `compatibility` is literally the actual maintained inventory's object, and
the file uses the canonical JSON encoding required by `entry.reviewed_sources`.

The actual 183-source inventory hashes to
`b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e`.
All 183 named files independently match their byte pins. Compared with the
admitted scoped parent's 183-source map
`9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c`,
there are exactly two changes, `optimization.py` and `seed.py`; there are no
additions or removals. All other 181 sources, including physics, model/auditor,
native entry, owner and parent check, retain their original bytes.

The numerical change remains the reviewed `SOLVER_INTERIOR` reduction from
1e-10 to 1e-12. The closed-block interior remains 1e-8, the gap criterion remains
1e-7, and physical gates and primal/dual certificate checks are unchanged.
The earlier independent numerical/oracle reports remain bound by digest in the
JSON review. This review did not repeat an optimization run.

The seed change returns an independent full deepcopy for `coordinate-observed`
and `coordinate-invalidated`. The legacy observed/surrogate projection body is
textually unchanged. `model.audit` still rebuilds from the saved operands and
requires exact encoded equality, including recursive audit of an invalidated
model's admitted prior. The change neither recomputes a stale digest as a waiver
nor changes admission, validation, source compatibility or cache policy.

The preserved genuine failed assembly demonstrates the cause precisely. Its
checked coordinate model contains 52,853 evidence entries in each copied
provenance map. Its original input digest equals the saved reference,
`a976e2ea81ceef4b31063c8254a048656fc95d1b7fd2fff0d428714a32b9b700`.
The failed seed differs from that model only by deleting
`inputs.provenance.evidence` and `provenance.evidence`; the resulting input digest
is `19c10ce062296920b1599f5482d1296f7dfcb3f343d230aa21370ad6c3048813`.
The new branch preserves the complete hash-bound input. Retained evidence is a
map of file identities, not a native cache or dispatch permission. Original
receipt/context/raw custody checks and empty new-cache behavior remain intact.

The handoff regression now constructs nonempty evidence provenance before model
construction. Its new checks require exact projection identity, independent
mutable copies and rejection of altered input evidence for both coordinate
kinds. The existing maintained seed/open/initial test now carries evidence and
still checks scope, center, radius, admission/validation state, no native calls,
empty cache and unchanged parent files. The original E46-only restriction,
undefined-column tamper refusal and later raw-custody mutation refusal remain.
The saved root execution logs show meaningful old-source RED (3 failed, 5 passed
in 16.51s) and current focused GREEN (112 passed in 61.33s). These are retained
runtime observations, not executions by this reviewer.

Revision-04 successor preparation is consistent with the final source map.
The assembler, verifier and cold runner differ from their previously reviewed
versions only in their source pins; the config producer differs from revision03
only in that pin. The retainer also pins the resulting new cold-runner hash.
The original 16 retainer helper ASTs remain identical; copied retainer/config
templates match byte-for-byte. The guard is unchanged. The countersign fix
remains present: the seed and config must contain the exact `5d0196d8...`
descriptor, actual report bytes are authenticated before the first Q write,
copied directly into retained evidence, and bound by original and retained
descriptors in the suite summary. No new source or authority exception was
introduced by repinning.

This reviewer previously reviewed the oracle, margin/test candidates and
successor interfaces, but did not author the seed fix, its regressions or the
successor scripts. The earlier interface review did not establish actual scoped
model roundtrip; the genuine failure supplied the missing evidence condition.
This review used only source/diff reads and standard-library byte, hash, JSON
and AST checks. No project module, test, optimizer, prepared program, native
engine or ODE was executed or imported; no canonical file, Git state or claim
was modified.

The new genuine seed assembly, static/propose/check, fresh full, native packs
and lifecycle/qualification remain pending in this review. Their actual runtime
receipts must establish success independently. Supporting identities and exact
read-only checks are in `source-readonly-checks-05.json`, SHA256
`ed087c4ff01a94bb2f68ec7a9743d4d5f39235b3779a0acbd26255bec934ac8a`.
