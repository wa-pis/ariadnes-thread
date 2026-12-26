# E46 balanced-objective source/API review

Reviewed exact current production bytes against published design commit 3f4918b and the immutable E45/E46 qualification source maps. No source/API blocker found. This is a source review; complete fresh test/native qualification, source freeze, receipt replay and a distinct authorized physical campaign remain separate.

## Exact scope

Three of 170 production files changed from the successful E46 recovery qualification: `research_e41/numerics.py`, `continuation.py`, and `continuation_entry.py`; the other 167 are byte identical. Relative to the E45 qualification there are seven reviewed existing-file changes (the six inherited ignition adapters plus numerics) and the same six new continuation modules. The historical E45 entry, whitelist and CI replacement table are byte identical. Both fixed collectors and the adjacent dynamic collector are unchanged.

The shared solver gains keyword-only `balance_blocks=False`, with strict boolean validation. False/absent returns the original objective operands themselves without division and adds no receipt field. True creates a temporary workview using each original gate-unit baseline block norm with floor one, dividing only the objective residual and corresponding fine-matrix rows. Original signed physical operands, fine/coarse model matrices, noise, D scales, constraints, trust domain, ray contraction, SLSQP options, 32-ULP continuation, raw return capture, and all acceptance helpers remain unchanged. Closed/zero blocks have a finite unit floor.

AST restoration confirms that removing only the explicit option/recipe/workview adapter recovers the original solve body; removing the sole recipe guard recovers the original physical prediction function exactly. The ledger body after workview setup is exact. `step_result`, original closure classification, update_radius, gradient/common helpers, and every physical source outside the declared proposal adaptation are unchanged. Producer and cold-controller bodies recover exactly after replacing their new adapter/guard calls with the old calls.

## Authority and receipt semantics

Maintained E46 uses the balanced wrapper by default. Every solver return, including unresolved response, represented-radius collapse and nonfinite solver stop, carries `objective_kind=relative-block-v1`. Both producer and cold replay require that exact recipe before generic prediction audit can take an early branch. The numerical auditor rejects wrong type or unknown recipe; legacy tagless callers/receipts retain their prior contract.

Cold ledger replay derives the weights/common/objective/analytic gradient from immutable original inputs and verifies exact arithmetic words, constraints, counters and continuation. Raw SciPy `fun_hex` and `jac_hex` remain authentic retained finite fields; this patch does not add an equality gate against recomputed values, which could misrepresent SciPy status9 behavior. Derived objective/analytic-gradient arithmetic remains distinct from raw optimizer return semantics.

The E46 entry changes only its current-source allowed existing-file set, adding numerics. Full source-map equality and a canonical, SHA-pinned independently reviewed exact compatibility record are still mandatory; adding a source name grants no execution authority. The old E45 admission remains restrictive. The companion JSON compatibility object is reconstructed exactly from the current source hash map and authenticated prior qualification fields, without importing or calling the maintained entry; root must compare it with the actual static inventory before qualification.

## Limits

No test, optimizer, native call, project/scientific import, receipt replay or claim was made by this review. Read-only AST comparisons and SHA256 checks are evidence of change scope, not runtime/default-parity test results. New artificial tests are visible but their qualification was not observed here; their sources may still change. Full portable/live/native qualification is pending. No new physical accuracy, current response rank, accepted correction or target closure is claimed. Existing cancelled and failed evidence remains unchanged.
