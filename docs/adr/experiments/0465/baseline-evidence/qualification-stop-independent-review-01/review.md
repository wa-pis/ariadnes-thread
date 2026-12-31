# Independent review of interrupted E47 qualification

The full Make qualification is **interrupted, not PASS**. The portable run completed with `12711 passed, 53 skipped, 532 deselected in 14078.49s`. The live run reached 54%; `after.json` and the full `result.json` do not exist. `make.stderr` contains exactly `make: *** [test-live] Terminated: 15\n`.

This review performed only bounded reads and wrote reports in this external review directory. It sent no signals, changed no launchd jobs or power settings, launched no tests or physical work, and wrote nothing in the canonical repository or qualification directory.

## Established signal path

The bounded OS log supplies direct actor evidence, beyond a timing association:

| UTC, 2026-12-30 | Evidence |
| --- | --- |
| 16:20:58.390405 | launchd: `Queried 2 attributed services: caller=loginwindow[407], coalition=21091`. The next records name the sleep job with PID 7460 and qualification job with PID 7349. |
| 16:20:58.393302–.393337 | Sleep job: `removing job: caller = loginwindow`; then `signaled service: Terminated: 15`. |
| 16:20:58.394031–.394051 | Qualification job: `removing job: caller = loginwindow`; then `signaled service: Terminated: 15`. |
| 16:20:58.420828 | Observer `cancel-request.json`: `signals: [15]`, worker PID 7354. |
| 16:20:58.447446 | Observer's `wait4` receipt for worker 7354: raw status 15, return code -15. |
| 16:20:58.448365 | launchd records observer 7349 exiting with `exit(1)`, then removes the one-shot job. |

The pinned `one_shot.py` installs Python handlers for SIGTERM and SIGINT. Its cancellation receipt is written only after a handler appends a signal, and the cancellation branch then attempts `os.kill(child.pid, SIGTERM)`. Thus the observer received SIGTERM; its own code attempted to forward SIGTERM to worker 7354. The worker's terminal receipt follows the cancellation receipt by 26.618 ms.

The immediate service-removal caller is **loginwindow**, and the service signal sender is **launchd**. The log explicitly shows attribution of both jobs to coalition 21091, which matches the interactive app's coalition in the launch plan. This is direct evidence for the service-attribution cleanup boundary in this episode. Different worker/observer coalitions and PPID 1 did not prevent that removal.

The bounded evidence does **not** establish why loginwindow requested removal, who initiated any upstream action, or whether the UI turn abort caused it. It does not establish a global coalition-wide kill. It does not individually identify each Make descendant's SIGTERM source. No conclusion is borrowed from an earlier E46 incident.

## Timeout and cancellation assessment

The actual command was local `make CONDA=/opt/homebrew/Caskroom/miniforge/base/bin/conda ENV=space-nav check`, launched by `run-full.py`, with worker 7354 and Make 7384. The run wrapper performs a blocking `wait4` without an elapsed-time limit and has no signal handler. The one-shot observer polls `wait4` without an overall deadline; its only cancellation trigger is receipt of SIGTERM or SIGINT. Its normal response to a failed worker is exit 1. The launch plist is manual, one-shot, `KeepAlive=false`, `RunAtLoad=false`, and `AbandonProcessGroup=false`.

The retained launchctl `exit timeout = 5` and the OS log's five-second cleanup scheduling concern termination cleanup after the signal. There is no five-second full-test deadline in these wrappers. The observer had run approximately 14,908.555 monotonic seconds before its terminal worker receipt.

Make and pytest configuration do not define a whole-run timeout. The separate GitHub workflow defines portable/live step limits of 300/60 minutes, job limits of 330/90 minutes, a 180-minute optional developer-check limit, and cancellation of superseded PR runs. `scripts/ci_runner.py` converts SIGTERM into its interrupt path and forwards SIGINT, then allows 20 seconds before SIGKILL. Neither that runner nor GitHub Actions appears in this local launch chain, so those definitions do not explain this termination. The direct launchd removal records do.

## Source and evidence integrity

Current read-only hashing found 183 Python sources with SHA-256 `b3e90d2a19c9179734c18caf7e5549e17f4e85d2f55c127ea45d427735243b2e`, exactly matching the retained before-snapshot. HEAD remains `ea9676c41b8e8c8bee094aca5467e86aaec9e5b4`. All seven external inputs pinned by that snapshot still match. Selected Make, pytest, CI and test-harness files also match their before-snapshot hashes. This current identity check does not replace the absent full after-snapshot or fabricate a full qualification result.

`findings.json` pins the source, wrapper, owner, plan, raw wait receipts, Make logs, final monitoring record, and OS log bytes. `launchd-targeted-events.json` retains the 33 relevant log objects with their original array indices from `launchd-threads.raw.json`. OS reads were confined first to a 25-second known-label/PID query, then a three-second query of the three launchd threads that named the jobs. The first sandboxed OS read was unavailable; a bounded read-only escalation succeeded. One intermediate query rejected fractional timestamp syntax and returned no events.

## Recovery recommendation — no recovery launched

Preserve this qualification directory and its raw portable/live output as interrupted evidence. Keep the completed portable result and frozen inputs available as evidence; do not rerun or relabel them in place. Do not construct a missing `after.json` or full `result.json`.

After the independently qualified step selector is accepted, create any new qualification as a distinct launch episode with a new output directory and label, rechecking the same source/runtime/input pins and existing required tests. Require fresh evidence for the intended owner's actual lifetime boundary, including launchd attributed-service behavior; PPID and separate coalitions alone did not cover the observed cancellation path. Preserve source, tests and CI while doing so. Keep any standalone live recovery result distinct from both the completed portable result and a complete new Make qualification; combining them must not turn the interrupted Make into PASS.

The interruption supplies no new physical campaign result or quota. Continuing the campaign remains contingent on the new qualified selector and applicable existing qualification boundary. This report does not launch it or propose a speculative source patch.
