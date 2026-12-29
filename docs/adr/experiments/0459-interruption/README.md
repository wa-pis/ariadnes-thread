# Verified interrupted E46 recovery evidence

`result.json` is a new diagnosis/partial-evidence record, not a replacement for
the absent original process result. `prefix-summary.json` is a reduced view
of the maintained nonclaiming checker; `check-output.json` authenticates the
complete compressed stdout, including the zero-scientific-import marker.
Concatenate its ordered parts and decompress to recover exact stdout bytes.

`selected-metadata.json` authenticates the ordered metadata archive parts;
`selected-metadata-members.json` lists its140 members. They preserve all six
events,37 complete observation summaries, case identities and solver outputs.
These selected bytes do not substitute for native raw evidence.

`members.jsonl.gz` lists every file/directory of the complete stopped run.
`custody.json` pins the local full archive's46 ordered parts. The original
tree and full raw archive remain at the permanent absolute paths in those
records. Full raw archive parts are outside Git. There is no independent-host
backup implied by this publication.

`custody-verification.json` verifies final source equality and the joined
archive; `host-forensics/` contains selected OS/launch evidence and unknowns.
`execution/` preserves earlier sibling logs/status snapshots with their own
timestamps; only the new result/check describe the final verified prefix.
`artifact-index.json` pins retained publication files, excluding itself and
later publication checks. No originals, claims or scientific inputs changed.
