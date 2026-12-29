# Final retention order — prepared while live Make remains active

This is a future runbook. No command below has been executed by this preparation. Current portable lane passed 12606 / 53 skipped / 532 deselected in 8699.23s; live lane and the observer remain authoritative pending results. The standing user grant SHA256 `0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa` already authorizes the full campaign after qualification/publication/preflight; no new user confirmation is required.

1. Wait for root to authenticate `result.json` exit_code0/frozen_checkout true, byte-identical before/after, pinned logs, both summaries with cross-deselection, observer-exit child returncode/raw_wait0, original observer gone and launchctl last exit0. Keep the exact canonical frozen tree/index/HEAD/claims. **Do not apply the queued documentation amendment, delivery02 or commit anything before retention.**
2. Run the read-only validation below; it additionally authenticates current complete snapshot/permanent claims, runtime/current181 sources/source review and one same-generation fixed+dynamic LIVE package pair. It imports no science and performs no native collection/claim. Retainer itself repeats these checks plus raw controlled/lifecycle/terminal auditors. If full job was already booted out, its last-exit evidence must first be separately retained; this validator intentionally expects the still-loaded completed full job.
3. Only on root's actual full-exit signal, run the PID-bound auxiliary cleanup. It verifies original observer exit, no matching caffeinate PID/assertion, boots out only the unique power job and verifies print113. Preserve its finished/result.json.
4. Generate a **new exclusive** final config/index; check ready_for_retention true, pending empty, frozen result, final source/runtime/review03/cold03/real-seed03/lifecycle03 pins and truthful attempt index. The first physical execution remains pending; Q retains retained_executed false.
5. Run the retainer once. It rechecks all exact frozen prerequisites before its first checkout write, reuses the final full run's same-generation native packages, copies complete atomic cold ledger, all configured evidence and <=64MiB repo-relative package parts, then performs maintained saved-only entry.receipt replay before writing Q. It neither claims nor propagates mission science. Existing output is refused; do not delete or overwrite a partial/failing attempt.
6. Authenticate printed Q SHA, retained members, suite-summary and frozen source181 inventory. Root can then apply final factual documentation/authorization updates and publish the qualified first181 generation; preserve that generation unchanged for later genuine parent replay. Publication and standalone check/preflight/owner launch get their own actual resource/process receipts. A campaign successor still requires corrected R1/R2 and validation/unreset bridges plus its own qualification; delivery01 is prospective only.

Exact commands below use the pinned CPython3.12.14 executable and -IB. Commands requiring OS observation/launchctl may need the already-authorized sandbox escalation. Run each sequentially and inspect its exit status. `set -C` makes raw stream targets exclusive; if a filename exists, select a fresh attempt suffix rather than overwrite evidence.

```sh
set -C
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12 -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/validate-full-for-retention.py > /Users/agrudin/ariadna/e47-implementation-20261229/qualification/root-final-validation-01.stdout 2> /Users/agrudin/ariadna/e47-implementation-20261229/qualification/root-final-validation-01.stderr
```

After root has confirmed actual full + observer exit, cleanup only the power auxiliary:

```sh
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12 -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/authorization-update/temporary-idle-sleep.py finish
```

After cleanup PASS and the root's frozen verdict:

```sh
set -C
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12 -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/prepare-retention-config.py --final --root-frozen-verdict-confirmed --label final-01 > /Users/agrudin/ariadna/e47-implementation-20261229/qualification/prepare-retention-final-01.stdout 2> /Users/agrudin/ariadna/e47-implementation-20261229/qualification/prepare-retention-final-01.stderr
```

Inspect `/Users/agrudin/ariadna/e47-implementation-20261229/qualification/retention-config-final-01.json` and `failure-evidence-index-final-01.json`, then:

```sh
set -C
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12 -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/retain-e47.py /Users/agrudin/ariadna/e47-implementation-20261229/qualification/retention-config-final-01.json > /Users/agrudin/ariadna/e47-implementation-20261229/qualification/retention-final-01.stdout 2> /Users/agrudin/ariadna/e47-implementation-20261229/qualification/retention-final-01.stderr
```

Expected outputs: repository `docs/adr/experiments/0460-qualification.json` and `docs/adr/experiments/0460-qualification/`, external final config/index/raw stdout/stderr, and `sleep-inhibitor-full-01/finished/result.json`. Do not describe measured dirty-tree source as having existed in the base commit6a08ca2; retain the exact measured181 source fingerprint5cf712 and before.json provenance.
