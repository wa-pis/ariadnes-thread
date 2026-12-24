# Integration into dev

The user authorized merging the completed CI recovery and production follow-ups
into current `dev`, then checking the actual post-merge CI. This integration
starts from `fb627311d750ae4e7182b147f1996473387fe6a5` and merges
`f61b012acbe743af1c2b2918b9f33b37397da67b` without rewriting either history.
The prior [qualification](adoption.md) at `e1f75e2` remains separate evidence;
it does not establish success of the combined checkout.

Only `CURRENT_STATE.md` conflicts. Its current upstream E45 design, consumed
research history, scientific limitations, automation status and independent
payload prototype are preserved. The integration status is added above them.
No protected runtime source, existing test, workflow, tool or environment byte
is altered while resolving the merge. All 156 runtime sources must match the
qualified source branch exactly. Upstream example files and its 21 payload
planning cases remain intact.

Focused local integration checks use a separate task-owned copy of the CI
prefix, a fresh editable install, and verified isolated imports of this checkout.
The ordinary push workflow must then measure the actual merge commit and finish
all four jobs successfully: Ruff, full portable, full LIVE and the mandatory
`Python quality and scientific tests` gate. The projected inventories are
11,878 portable cases, 531 LIVE cases and 52 archive cases; only actual collected
inventories and reports establish the final counts. Existing skips and admission
guards remain unchanged. The push workflow does not request the optional exact
Make replay, so the prior source-branch Make result is not a merged-revision claim.

The checkout remains frozen throughout full CI. Logs and receipts are kept
outside it, and the final handoff identifies the exact merge SHA and successful
GitHub run. Failure evidence is retained if repairs are needed. This is
engineering integration; it authorizes no retained physical propagation,
optimizer, scientific baseline change or research-stage promotion.

The [pre-commit local receipt](dev-integration-local.json) records Ruff and strict
OpenSpec success, 242 isolated non-UI passes and a separately passing unchanged
UI diagnostic. The first normal payload attempt had 20 passes and an initial
AppTest 15-second timeout; its failed JUnit is preserved. The fresh isolated UI
process passed every assertion in 0.75 seconds with the original timeout. The
initial worker bottleneck was not observed, so no specific import or defect is
claimed as its cause. No test, timeout or source bytes were changed for it; the
actual merged Ubuntu full suite remains decisive.
