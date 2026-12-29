# Prepared first-science binding producer

`prepare-first-science.py` is prepared, **not executed**. Its only possible children are read-only Git queries and `launchctl print`. It imports no physical libraries, creates no claim/lease, and contains no bootstrap/kickstart/native-run execution. It writes only one newly selected persistent external episode. Source181 fingerprint must remain `5cf7123d737fd45e293f722a1b57cba6349876753cfeefbee50239e09565569e`; a prospective successor is refused.

Call only after the actual full result/observer exit, successful retention, Q commit/push, actual remote verification and actual native preflight return0. The current full Make is still running at preparation time. The standing full-campaign request SHA256 `0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa` explicitly supplies authorization without another user question.

Producer SHA256: `19f0d5e2baa0d1ec5cd84e78a427594de00fba92b640a84975f220dde29c407e`.
Static review: `prepare-first-science-static-review.json`, SHA256 `20f9bba311ec1f0257251a4c7f781cb4fcf963860d7e1a7ce3667cd020e9408c`. Validation was AST/literal pins/read-only API inspection only; zero production imports or child commands.

Create a canonical project JSON input file outside the checkout. Fields are exactly:

```json
{
  "schema": "ariadna-e47-first-science-preparation-inputs-v1",
  "qualification": {"path": "/Users/agrudin/dev/my/ariadna/docs/adr/experiments/0460-qualification.json", "sha256": "ACTUAL_Q_SHA256"},
  "standing_authorization": {"path": "/Users/agrudin/ariadna/e47-implementation-20261229/qualification/authorization-update/user-request.txt", "sha256": "0ec011e3683b7f7f61d45bc5812e7a16602d5dce934f3a824a0e70e10d152efa"},
  "publication": {
    "head": {"path": "/ABSOLUTE/HEAD_PROCESS/process.json", "sha256": "ACTUAL_PROCESS_SHA256"},
    "remote": {"path": "/ABSOLUTE/REMOTE_PROCESS/process.json", "sha256": "ACTUAL_PROCESS_SHA256"},
    "qualification": {"path": "/ABSOLUTE/SHOW_Q_PROCESS/process.json", "sha256": "ACTUAL_PROCESS_SHA256"}
  },
  "preflight": {
    "process": {"path": "/ABSOLUTE/PREFLIGHT_PROCESS/process.json", "sha256": "ACTUAL_PROCESS_SHA256"},
    "receipt": {"path": "/ABSOLUTE/ACTUAL_NATIVE_PREFLIGHT.json", "sha256": "ACTUAL_PREFLIGHT_SHA256"}
  },
  "episode": "/Users/agrudin/ariadna/CHOOSE_EXISTING_CAMPAIGN_PARENT/CHOOSE_FRESH_EPISODE",
  "label": "org.ariadna.e47.science.CHOOSE_FRESH_LABEL",
  "app_pid": 12345
}
```

Replace placeholders and app_pid with the real fresh interactive app PID. The campaign parent must already exist; the episode and launchd label must be unused. Hash the final canonical input bytes, then root may invoke:

```text
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12 -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/prepare-first-science.py /ABSOLUTE/INPUTS.json ACTUAL_INPUTS_SHA256
```

The publication and preflight process descriptors must be genuine outputs of pinned `record-process.py` SHA256 `b7d274d67ff72a63fc49eaa6afb94fe29b23c892a8cbaa46e8307d0c3db1aca6`, preserving original request/start/spawn/stdout/stderr. Publication argv are `/usr/bin/git -C REPO rev-parse HEAD`, `ls-remote [--heads] origin refs/heads/dev`, and `show HEAD:docs/adr/experiments/0460-qualification.json`. Native preflight argv is the pinned Python `-IB -m space_nav.research_e47.native_entry preflight RECEIPT REPO Q QSHA`. All must have returncode/raw_wait0, no forwarded signals/error and matching current runtime; preflight must start after all publication proof starts. Current clean dev/origin-dev/committed Q bytes and actual remote stdout must all name the same HEAD. No network or Git mutations are performed by this producer.

It rechecks all current inventory fields,181 sources, runtime, raw lifecycle proof, canonical unchanged absolute helper path and a fresh app identity whose executable/hash matches the qualified app. Owner source SHA256 is `d8da57d560ea4b51dcf9e7490d5a7318b2cd87fdc151dcb89f28fca2a29a3c86`; helper SHA256 is `4377f14cd96f3c063137270c3b67726a0cc7330125b4f038f19c5a9927cc8f15`. It refuses a consumed current Q run claim or matching legacy claim. Actual native admission still owns definitive claim/lease checks.

Outputs under the fresh episode are `supervisor/plan.json`, `supervisor/confirmation.json`, `supervisor/job.plist`, and `preparation.json`. Plan.argv has exactly11 elements, ending with `--confirmation PATH`; the plan pins Q/proposal and only the confirmation path. The subsequent canonical confirmation binds the plan SHA, Q SHA, proposal SHA and original standing grant, with `machine_execution_binding:true` and `new_human_exact_proposal_approval_claimed:false`. The helper later appends actual confirmation hash and plan path/hash. This prevents a Q/plan/confirmation hash cycle. No fabricated new human approval is claimed.

The plist has RunAtLoad=false, KeepAlive=false, LaunchOnlyOnce=true and no schedule/restart policy. The generated preparation records separate commands for root to execute and verify:

```text
/bin/launchctl bootstrap gui/501 /ACTUAL_EPISODE/supervisor/job.plist
/bin/launchctl print gui/501/ACTUAL_LABEL
/bin/launchctl kickstart gui/501/ACTUAL_LABEL
```

Root must verify the loaded job is idle and has no PID before the separate manual kickstart. No command above is executed by preparation. The producer does not prove absence of a conflicting campaign, reserve the lease, establish later app identity or create a power assertion; recheck actual launch prerequisites and let native owner/lease/admission enforce them. A separate fresh PID-bound sleep inhibitor can be prepared after the real owner PID is known, without wrapping the qualified argv. Preserve partial preparation failures and choose a new episode; never overwrite/reset old rights. This first181 job ends after its frozen pair as a durable campaign checkpoint. Continuing model validation/terminal reuse requires the separately reviewed and qualified successor implementation.
