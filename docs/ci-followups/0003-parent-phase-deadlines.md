# 0003: E23/E24 parent and phase deadlines — review only

This is the historical preparation record. For this branch's applied runtime
change and new qualification, see [adoption](adoption.md).

The patch is a separate production follow-up. It is **not applied to `src`**, is
independent of 0001/0002, and grants no scientific execution or qualification
authority. Its source inputs match protected revision `684f8f5` and measured CI
revision `65e2aa3d3ab38130bf724fe92693b9878e815a6c`.

The 88b2 diagnostic reported a successful E23 producer followed by the strict
`E23 successful producer evidence required` refusal. That log did not preserve
the producer's clock words, so attributing that particular event to rounding
remains an inference. The standalone proof separately reproduces the defect
with the real unmodified producer and auditor on closed artificial archives:

- producer start `500.000000014`;
- emitted deadline `560.0000000140001`;
- binary64 duration `60.00000000000006`, also strictly greater than 60 as an exact
  rational;
- producer succeeds; the unchanged auditor refuses its receipt.

`0003-e23-e24-parent-phase-deadlines.patch` adds one local constructor to
`research_central_response_cli.py`; the already dependent E24 CLI imports that
constructor through its existing response module. Six construction sites use
it: each CLI's subordinate phase, outer parent and parent-supervised phase.
`math.nextafter` moves the deadline inward until both ordinary subtraction and
exact `Fraction` subtraction obey the original limit. The earlier caller
remains the minimum. The 60/150-second E23 and 60/180/420-second E24 ceilings,
receipt schemas, admission predicates, source/claim/hash joins and real alarm
handling remain unchanged. No epsilon or extended cap is introduced.

## Reproduce the bounded proof

Run from this checkout with an isolated Python that imports this checkout. No
package installation or complete/native suite is performed:

```sh
OUT="$(mktemp -d "${TMPDIR:-/tmp}/ariadna-parent-phase-proof.XXXXXXXX")"
python -IB docs/ci-followups/prove-parent-phase-deadlines.py --output "$OUT"
git apply --check --unidiff-zero docs/ci-followups/0003-e23-e24-parent-phase-deadlines.patch
```

The zero-context patch requires `--unidiff-zero`. The script derives its checkout
from its own location, rejects output inside the checkout (including symlink
aliases), verifies recorded original/candidate hashes, reconstructs the candidate
only in an external temporary directory and loads it with `importlib` under the
correct `space_nav` package. It blocks scientific imports and bytecode writes and
checks unchanged checkout status/index and all 156 protected source files.

The proof covers actual E23 prediction plus unchanged independent auditing,
the original overflowing refusal, a candidate positive, and continued refusal
of an outward-tampered receipt. E24's actual previous-receipt guard runs around
an explicit artificial phase-data boundary. Both actual parents run their
source checks, durable parent writes, request/claim/stdout/hash joins and real
timer installation/restoration with explicitly manufactured worker receipts.
Those E24/parent units do **not** execute or qualify native dynamics, complete
bundle admission, cold child creation or physical evaluator behavior. There are
28 exact constructor cases and six invalid-input controls. The recorded result
is `parent-phase-deadline-proof.json`; fresh results are written outside the
checkout and are never overwritten.

## Protected-source impact and required new qualification

| Protected source | Original SHA-256 | Candidate SHA-256 |
| --- | --- | --- |
| `src/space_nav/research_central_response_cli.py` | `54ea0035e89db478278df5213caef32916cf0026328497548209871efcb57c5b` | `1ae06c72da727f86dc24ec68aea653901e350b24211751dd9a23d5df7d1d7e53` |
| `src/space_nav/research_central_trial_cli.py` | `8ad4dc99bb1bdd2caccc9421fe45add6cdf4d6c9b1a94dbdfd0d03460f12ca5e` | `105697d8aeba9ba969c8b97219101ef9b7379f67f0b58cfa553b2fe5f31fce3d` |

Adoption requires a separate reviewed source revision and fresh source-bound
qualification. Add candidate regressions exercising every constructor at full
original caller budgets, across the 512 boundary, adjacent representable starts
and large monotonic values. Keep exact outward-cap, expiry, future/nonfinite
clock, corrupted receipt, source/hash mismatch and short real-alarm negatives.
Run genuine complete E23 cold producer/auditor and E24 proposal/audits/artificial
factory families, including all original row/arc and no-scientific-import
assertions. Check earlier caller deadlines, actual SIGALRM interruption and
handler/timer restoration. Then run full portable/live lanes, requested developer
acceptance, Ruff, strict OpenSpec and independent review with immutable checkout
snapshots under the active contract. Repeat native qualification on a genuinely
compatible backend when required; these pure units cannot establish it.

Every source inventory containing either changed CLI becomes a different
qualification operand. Preserve historical source maps and their exact current
incompatibility refusals. Do not broaden `ALLOWED`, rewrite or re-hash historical
evidence, insert this patch into the researcher's frozen E44.2 revision, reuse
old qualification authority or infer E44.3 authorization from this proof. If
admission semantics need to change later, obtain the separately reviewed ADR
required by the scientific contract before that work.
