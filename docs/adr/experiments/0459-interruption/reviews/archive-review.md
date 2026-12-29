# Independent custody-script review

Scope: static review of the running `archive-run.py`; no archive/check was run
by this reviewer and no source input was changed. The archive writes only a new
external custody directory. This review does not certify its eventual result.

## What the script establishes

- `OUT.mkdir(exist_ok=False)`, `xb` archive parts, `xt` member manifest and `x`
  custody descriptor reject overwrite of those output names. No source mutation,
  removal, scientific imports or native dispatch appears in this script.
- It stores regular source-file bytes, including incomplete evidence, under
  source-relative tar member names and explicitly records empty directories.
  Symlink and other nonregular descendants cause refusal. The source root and
  output ancestors are fixed constants but are not themselves checked for links.
- Split writing enforces at most 67,108,864 bytes per part. Every closed part is
  flushed/fsynced and independently reread for size and SHA256 equality.
- Each source file is hashed during its actual tar copy, with original size and
  immediate before/after inode/device/size/time/mode checks. The independent tar
  stream readback compares every listed member's path, type, size and content
  hash in order and rejects missing or extra listed members. This establishes
  fidelity of the archived members to the bytes actually copied.

## Required final source and durability checks

1. `os.walk` has no `onerror` callback. Its default can silently skip an
   unreadable directory. Furthermore a source file can change after its immediate
   post-copy stat, and new/deleted paths can occur between directory visits.
   Therefore the script's internal manifest/readback agreement alone does not
   independently establish complete equality with the final stopped source tree.
2. After both the prefix check and archive finish, independently enumerate the
   whole stopped source with a strict traversal that raises every directory/read
   error. Reject linked root/ancestors, links, special files and unsafe relative
   paths. Compare exact regular-file and directory sets with the archived
   `members.jsonl.gz` manifest, then compare every final source file's byte size
   and SHA256. Include case 37 and every unconsumed solver attempt. This closes
   both omitted-path and changed-source gaps if it passes. Readback of selected
   files or metadata-only inventories cannot replace this check.
3. Recompute ordered joined archive SHA256 by reading every part fully, and
   compare it with `joined_archive_sha256`, as a separate receipt. Current
   `joined_archive_sha256` is calculated on the write path; per-part hashes are
   independently reread. Validate part names/order/uniqueness and the size cap.
4. The member manifest is closed but not explicitly fsynced, and output directory
   entries/ancestors are not explicitly fsynced. After successful verification,
   sync the entire new archive directory and its newly created ancestry before
   describing it as durable against abrupt restart. Do this to the archive
   outputs, without changing original run inputs. The parts' fsync alone does not
   establish directory-entry durability.
5. Make the final custody receipt refer to the actual completed independent
   source-equality and joined-hash receipts. Keep failed attempts and all existing
   outputs immutable; any additional receipt uses a new exclusive path. A failed
   archive directory is evidence, not a successful backup and not a retry target
   to overwrite.

The archive's byte-fidelity claim does not include exact original filesystem
ownership, hard-link topology, extended attributes or every metadata bit. Those
are not required to preserve the scientific raw-file byte evidence, but avoid a
broader filesystem-image claim.

## Publication limits and accounting

Keeping raw archive parts in permanent external storage and publishing the full
member manifest, custody descriptor and selected evidence in the canonical
repository is accurately described as external raw custody with published
integrity metadata. Git alone then cannot reconstruct all raw bytes; host-loss
and availability limits remain explicit. Archive all science-01 supervision,
guard, check, refusal and status files separately or retain their existing
permanent original locations with pinned publication metadata; archiving `run`
alone does not contain those sibling files.

The new observation inventory reports 37 complete rows, 109,987 attempted arcs
and 52,776 reused arc dependencies. Their sum, 162,763, counts dependency
occurrences; it must not be called newly attempted native arcs. These complete
row totals exclude additional partial evidence in case 37. Metadata inventory
validity is distinct from the still-running independent prefix replay.
