# Production follow-ups: preparation and adoption

This branch adopts the three prepared patches in a separate runtime revision.
See [adoption and fresh qualification](adoption.md) for current status. The
sections below retain the original review-only preparation record; their old
proofs and green CI results do not qualify the changed sources. Reproduce the
stored proof scripts from a clean `a9745ac` checkout.

## Historical preparation record

These three distinct patches are stored for review and **not applied to runtime
sources**. The first two were originally prepared against CI branch HEAD
`6667e46d3bc63084f3b2b2f6a9e6347c6ba8f2d5` plus its in-progress test-only fixes.
The fourth synthetic selector in 0001 and the separate 0003 follow-up were
prepared and checked against `65e2aa3d3ab38130bf724fe92693b9878e815a6c`.
No researcher checkout, environment, process, scientific evidence or protected
runtime source was changed. The original 0001/0002 proof is retained unchanged
in `production-followup-proof.json`; the current reproduction is recorded
separately in `production-followup-current-proof.json`.

## 0001 — portable shared campaign lock directory

`0001-portable-shared-campaign-lock.patch` changes only the production directory
literal from `/private/tmp` to `/tmp`. It preserves the key, SHA-256 filename,
`O_NOFOLLOW`, file permissions, real nonblocking `flock`, lifetime and unlocking.
The location does not depend on `TMPDIR`; processes sharing a key still conflict.

The patch also updates all four synthetic filesystem selectors: the campaign
and continuous cold launchers in `tests/portable_artificial_inputs.py`, and both
selectors in `tests/test_research_orbit_campaign.py`.
Their isolated directories remain under pytest temporary paths. Production lock
logic is exercised; no fabricated lock context replaces `flock`.

Before adoption, run the focused campaign lock suite on Linux and macOS: same
key/different `TMPDIR`, independent keys, release/reacquisition, symlink rejection
with `ELOOP`, and unchanged symlink target. Then run the full actual cold artificial
continuation and padded campaigns on an independent runner. The review-only proof
checks conflict, independent key, release and symlink behavior in one process;
it does not claim a new cross-process/platform qualification.

## 0002 — representable E24 native deadlines

`0002-e24-inward-native-deadlines.patch` adds a local inward-rounded deadline
constructor and uses it for the existing total/preparation/collection ceilings
of 180/60/120 seconds. It rounds toward minus infinity with `math.nextafter`
until both binary64 subtraction and exact `Fraction` subtraction obey the
original cap. It never adds an epsilon, extends a cap, changes record schema or
relaxes the independent auditor. An earlier caller deadline remains the minimum.
No physical state, TDB epoch, native Time, integration profile or tolerance changes.

The included test change converts the explicit collector/auditor mismatch
regression into a positive actual-collector/original-auditor regression at four
controlled starts, including `500.000000014`. It checks all three exact ceilings.
The existing corruption, expiry and increased-cap negatives remain required.

The committed `prove-production-followups.py` reconstructs candidate files from the
committed zero-context patches in a temporary external directory, verifies both
recorded original and candidate source hashes, and first reproduces the unmodified collector's exact refusal
`E24 audit: native60/120/180 caps`. It then loads the candidate source from this
temporary directory using `importlib.util.spec_from_file_location` under package
`space_nav`, swaps only the artificial `_result` helper's `collect` and `native`
references, and calls the real collector with the existing artificial factory and
unchanged independent auditor. It does not install a candidate package.

Verified in the isolated CI Conda environment:

- 25 constructor cases across limits 60/120/150/180/420, exact equality and adjacent
  float directions;
- four actual collector plus original auditor positives (three rows/nine arcs
  each, all artificial);
- 15 negative controls: increased exact caps, expiry, conflicting lock, symlink;
- no NumPy, SciPy, TudatPy or SpiceyPy imports;
- original proof elapsed **0.223881791 s**; no complete suite or native qualification claim.

The current 0001/0002 reproduction also records the updated candidate test-file
hashes. The two protected source candidates and their recorded hashes are
unchanged by the fourth-selector maintenance.

Commands (from the CI checkout; logs remain outside it):

```sh
ENV_CI=space-nav-ci-your-name  # complete isolated pinned environment installed for this checkout
OUT="$(mktemp -d "${TMPDIR:-/tmp}/ariadna-ci-followup.XXXXXXXX")"
conda run --no-capture-output -n "$ENV_CI" python -IB docs/ci-followups/prove-production-followups.py --output "$OUT"
git apply --check --unidiff-zero docs/ci-followups/0001-portable-shared-campaign-lock.patch
git apply --check --unidiff-zero docs/ci-followups/0002-e24-inward-native-deadlines.patch
git apply --check --unidiff-zero docs/ci-followups/0003-e23-e24-parent-phase-deadlines.patch
```

The stored patches use zero-context unified format to avoid whitespace-only context lines in documentation. Application and validation require `--unidiff-zero`.

All three patches pass `git apply --check --unidiff-zero`; candidate source/test files pass Ruff.
The original recorded proof output is in `production-followup-proof.json`.
Fresh proof output is written exclusively to the requested external directory;
existing proof files are never overwritten. The script rejects output directories
inside the checkout, including symlink aliases, prevents scientific imports and
bytecode writes, and verifies unchanged checkout status/index and protected source
hashes. It neither installs a package nor applies a patch to the checkout.
`production-followup-source-hashes.json` records old and candidate SHA-256 values.

## 0003 — representable E23/E24 parent and phase deadlines

See [the separate review and qualification plan](0003-parent-phase-deadlines.md)
for the six parent/phase construction sites, the controlled original refusal,
and the distinction between actual E23 prediction/auditing and artificial
E24/parent protocol boundaries. Its source hashes, standalone bounded proof
and recorded result are separate from the original 0001/0002 proof. The patch
remains unapplied and grants no native or scientific qualification authority.

## Protected-source impact and qualification before adoption

| Protected source | Current SHA-256 | Candidate SHA-256 |
| --- | --- | --- |
| `src/space_nav/research_orbit_campaign.py` | `6b2c4a7a4269d686704dfc75cd3706353125ba9267706e7c686cd1ef2fd85078` | `ef00be0ffff2d290d9eba9eb490cca5009d67e62f964d4b9ba6e2696b02b9dc4` |
| `src/space_nav/research_central_trial_native.py` | `f5ab39fcef8ea612cb30191309469089a603c133b70cebb22ce40ccd2dc93cb5` | `17040c4f31a168c8187ed3232d396c9b35cc7ce2866c46a423f682165c7d7b43` |

These files and the two CLI files listed in the 0003 review belong to protected
source inventories. Adoption requires a separate
reviewed runtime patch and a fresh source-bound qualification: focused actual
entry/error/clock/locking coverage, immutable checkout snapshots, complete
portable/live lanes, Ruff, strict OpenSpec and independent review as required by
the active scientific contract. Reassess every affected inventory and preserve
precise historical incompatibility refusals. Do not broaden `ALLOWED`, rewrite
historical source maps, reuse an old qualification authority or insert these
changes into the researcher's frozen E44.2 revision. Do not authorize E44.3 from
these synthetic checks. This candidate keeps admission predicates unchanged;
any later admission-semantic change needs its own reviewed ADR before work.
