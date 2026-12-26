# ADR0457 qualification retention — prepared, unexecuted

Helper: `/private/tmp/e46-balanced-retain-qualification-01.py`
SHA256: `7dc1de644f058189f86cb99b1a8eaccc61bcaafbd6d38b345fd9b315945debbd`
Only its Python AST was parsed. It was not imported or executed; no test, native collection, receipt replay, audit, claim or repository write was performed.

Use the unchanged observer `/private/tmp/ariadna-e46-full-20261226-source-refusal/observer.py` (SHA256 `5a1bbb68dcccbc4297259d35b900c4a1d0ccdbbccf7a56ee18cd0dc66b5585d8`) for the new full run at `/private/tmp/ariadna-e46-balanced-full-20261226`. Supply the actual expected remote SHA to the observer; keep all checkout bytes, status, raw/semantic index and HEAD frozen during Make. Dirty implementation source is allowed and recorded. Do not mutate the checkout between full completion and retention's final snapshot check.

After the observer has positively written `complete.json`, raw Make exit0 and both ordered successful pytest summaries, root can review and run the helper with the pinned Python and `-IB`. Defaults already name:

- Source review: `/private/tmp/e46-balanced-source-api-review-01.json`.
- Static inventory: `/private/tmp/e46-balanced-static-inventory-01.json`.
- Output Q: `docs/adr/experiments/0457-qualification.json`.
- Output evidence: `docs/adr/experiments/0457-qualification/`.

Retain raw focused/check files using repeated arguments of the form `--focused-artifact GROUP LABEL ABSOLUTE_FILE`. Required groups are `core01`, `ruff-cache-warning`, and `focused02`; supply every available stdout, stderr and result record for each, using distinct labels such as `stdout`, `stderr`, `result.json`. Additional groups can retain final integrated-focused, Ruff/strict, static-saved and static-inventory logs. Exact paths are intentionally supplied by root, not guessed. The helper records descriptors without inventing their counts or exit status; the cache warning is explicitly not labeled a full-suite failure. No separate failed-full record is fabricated. A genuine failed full observer can be included with `--failed-full DIR`.

Before its first checkout write, the helper requires exact positive completion, the same frozen snapshot still present, the unchanged observer hash, exact static/current inventory equality, matching reviewed source compatibility/HEAD, all source pins in the frozen file map, and both native packages from the SAME fresh full live pytest generation. Symlink aliases are excluded. It retains existing archives in 64 MiB parts; it neither recollects nor replays controls. Fixed-plan numeric counts remain the unchanged maintained native contract, with actual audit/process records copied; pytest counts are parsed exclusively from the new raw summaries. The old hardcoded live count532 is removed.

Authority distinctions are explicit. Immutable E45 baseline/native authority remains `0455-recovery-qualification.json` (entry pin `fe1374...`). The immediately previous E46 repair Q remains `0456-recovery-qualification.json` (SHA `4b22f2858f25d5efdcd1bf4c4f630eef1b17df38b0f969721bac8c32c533a43d`). Static byte comparison currently verifies exactly three changed production sources against that E46 Q—`numerics.py`, `continuation.py`, `continuation_entry.py`—and167 unchanged out of170. The helper rechecks this from the final inventory. It separately retains the actual E45-relative compatibility, which has seven changed old sources and six added continuation modules. These are different comparisons, not a claim that only three files differ from E45 or that the old JSON-only repair remains the current method change.

The current source review matches the static inventory; review SHA `3b1f5003c024388698b954699c26a136d258ba0c421f379ddfd1a47fea577c52`, static inventory SHA `ed38fa82beec07946966ce4e1d4b59645633c764c40a712dd0d6a56d6267ca6a`, reviewed HEAD `3f4918b93fd12b6a4c7dcf0f8e61d70ff0ff098e`. Future drift refuses before mutation. These are static observations, not completed qualification claims.

The helper preserves raw Make resources/snapshots, source review, static inventory, its own bytes, all supplied focused artifacts, exact package manifests/processes/audits, source/collector pins and counts, and old authority links. It assembles the existing Q schema/flags only from the completed full records. Root then handles receipt replay, final document/check updates, publication and clean-source authorization. No automatic claims or mission dispatch are part of retention.
