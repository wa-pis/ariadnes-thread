# E46.5 host interruption evidence — 29 December 2026

The immediate stop cause is proven: macOS LaunchServices/Dock application-quit cleanup killed both the E46.5 supervisor (PID 16226) and scientific process (PID 16236) as members of the ChatGPT/Codex application coalition.

Direct evidence:

- `process-kill-selected.log` records loginwindow selecting the application coalition at 08:43:49.087 UTC; Dock then selects both E46 processes and records successful `killPID` calls for both at **08:43:51.944 UTC**. This raw excerpt is displayed in the host's +04:00 timezone (12:43 local = 08:43 UTC).
- `app-launchd-selected.utc.log` records ChatGPT/Codex application PID 24757 exiting with code 0 at 08:43:49.078 UTC, followed by application PID 26684 launching at 08:44:04.834 UTC.
- `launch-and-exit-evidence.json` retains the existing launch and started receipts, mapping observer 16226 to scientific child 16236. The approved supervisor file's SHA-256 matches the launch receipt: `400e2f979cbfdca504af8b9e8e0e92efeab042182a967bd35aee1879ded4e037`. The exit receipt is absent; execution stderr contains only the existing tudatpy deprecation warning, and supervisor stderr is empty.

The copied supervisor source shows the lifecycle limitation. Line 49 creates a new POSIX session for the scientific child, but the OS kill records prove both processes remained in the application's macOS coalition. Lines 51–54 wait for the child and only then write the exit receipt. There is no signal handler or independent macOS service registration. Killing the observer and child together prevents the observer from completing its normal exit-receipt path. The original receipts explicitly disable automatic restart and periodic scheduling.

Nearby diagnostics do not establish a resource-limit stop of E46.5. The Codex disk-write report says `Action taken: none`. The 08:44:00 UTC Jetsam report identifies `BackgroundTaskManagementAgent` PID 967 with `per-process-limit`; neither E46 PID appears in its 881-process snapshot. Only selected fields and source-file hashes are retained here.

The host snapshot at 16:48:06 UTC confirms neither E46 PID exists, the Mac's boot timestamp is still 1798451849 (2026-12-28 09:57:29 UTC), and 244 GiB is free. This interruption was not a Mac reboot.

Unknown: why the application quit, who initiated it, and the exact numeric signal delivered to E46.5. The OS uses the internal `_LSForceQuitApplication` helper and records `hard=NO`; that does not by itself identify a user action or numeric signal.

Scope: host/process reads only, plus this new evidence directory. No scientific launch, SPICE import, integration, test, audit, restart, original-run mutation, or canonical repository edit was performed by this investigation. Query arguments and timezone details are in `log-query-metadata.json`.
