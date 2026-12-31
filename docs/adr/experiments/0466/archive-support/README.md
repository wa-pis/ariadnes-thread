Only the immutable completed pareto-01/run tree was archived. Original run, owner/supervisor, parent check, canonical tree and claims were not changed.

`archive-01/custody.json` records complete source/process-seal coverage, all original file pins and archive-part order. `members.jsonl.gz` records52807 files and16 directories, including process.json pinned separately from its52806-entry digest map. Concatenating the seven listed parts in manifest order reconstructs the gzip/tar stream. Members have safe relative paths. Each part is at most64MiB.

The producer decoded every member into `extracted-verification-01`, checked decompressed member/header hashes, rehashed every extracted file and original source file, and checked source path/identity stability again. Extraction remains external as verification evidence; it is not intended for duplicate canonical retention. Tar retains uid/gid/mode/nanosecond mtime; extraction checks bytes/modes/mtime. Other metadata limits are explicit in custody.json.

Actual recorder raw0/exit0, empty stderr,35.95826750001288s wall/35.520076 CPU,348979200B peak RSS. No runtime tests, project/native imports, propagation, network, claims or canonical retention. The parent original-context cold check remains a separate scientific verification.
