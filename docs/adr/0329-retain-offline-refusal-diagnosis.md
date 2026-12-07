# 0329 — Retain one complete offline refusal diagnosis

Date: 2026-12-07 (Europe/Samara)
Decision status: accepted as diagnostic evidence only; no numerical repair adopted
Implementation: E17.8 one approved offline episode complete; qualified sources unchanged
Verification: independent diagnostics-only audit and saved-evidence review PASS; no admissible proposal
Scope / milestone: M3 diagnostic research; no physical trajectory or public API change
Base revision: `7ee454a70142df098f20ec86e1179f71389d576b`, clean pushed dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-observe-one-versioned-offline-diagnostic-episode), [contract](../../openspec/changes/refine-physical-trajectory/design.md#one-offline-diagnostic-episode-after-e175-2026-12-06), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence and consumed E17.3 remain immutable

## Context and constraints

After [ADR0328](0328-qualify-offline-diagnostic-caller.md)'s committed/pushed
qualification, the user replied “делай” to the concrete reserved E17.8 question:
one new fixed-input v2 offline producer and one independent diagnostic-mode audit,
60 s each, with no SPICE, physical resources, integration or native continuation.
Preparation was interrupted before any scientific dispatch; the later “зависли?”
steered continuation of that same permission, not a second attempt. No solver,
model, box, policy, gate, source or dependency was changed.

The immutable ADR0328 archive supplies all27 Python sources and two metadata
files. The same three raw inputs are extracted from the authenticated ADR0324
archive and checked against the qualified hashes. Clean dev/origin/remote,
pinned Python3.12.14/NumPy1.26.4/SciPy1.17.1, fresh destination, explicit grant,
source/input pins and independent prelaunch review pass. No physical-resource
preflight is performed because this episode has no physical execution path.

## Observations

| Stage | Guard wall time | Parent completed observation | Outcome |
| --- | ---: | ---: | --- |
| One producer | 0.541955708 s | 0.578888792 s | exit1; observed refusal |
| One independent diagnostics audit | 0.076585500 s | 0.112511500 s | exit0; verified-diagnostics-only |

The exact producer first error is `ValueError: solver output outside declared box`.
Unlike the unsaved historical return in [ADR0324](0324-retain-bounded-proposal-refusal.md),
this new episode retains the complete frozen model, actual solve arguments and
typed optimizer return: one dispatch and one return, no secondary capture errors.
The diagnostics audit independently verifies those operands and raw/source pins.
Its exact binary64-to-rational inclusive comparisons classify zero-based axis3,
`z[3]`, below the lower bound: saved value `-1.0000000000000002`, bits
`bff0000000000001`, with saved lower bound `-1.0`. The other five coordinates
are inside. This is a directly retained fact of the new return, not recovery of
the old return, a historical-cause proof, or a new candidate calculation.

The recorded SciPy success/status/iteration fields remain returned metadata;
diagnostic integrity does not certify solver optimality, convergence, usefulness
of the physical response model or command admissibility. The exact strict bound
check correctly refuses this stored vector under the unchanged policy.

## Options considered, decision and rationale

Keep the observed refusal and complete independent diagnostic readback. Do not
clip the coordinate, widen the box, add a numerical margin, alter the solver,
retry or dispatch a physical trial. Those would change the approved scientific
contract or create another attempt. The caller has no such continuation path.
All diagnostic admission/physical/safety flags remain false even though its
diagnostic audit passes.

An initial external administrative hash observer used repository cwd for a
WORK-relative review key and raised FileNotFoundError before the launcher,
episode root, grant claim or child existed. That error is retained. Only the
observer's path resolution was corrected; all reviewed sources/inputs/authority
remained byte-identical. The single actual producer/auditor pair was then run.
This is not a hidden solve retry or an all-green initial preparation claim.

## Evidence and verification

[Result summary](experiments/0329-offline-diagnostic-result.json) and
[immutable sources, inputs, admission, full logs/receipts and independent reviews](experiments/0329-offline-diagnostic-evidence.zip)
retain the actual user decision, source/runtime/context/argv identities,
exclusive grant claim, raw proposal and diagnostics, first errors and postcheck.
Returned and stored results agree; source/input hashes are unchanged; child
groups are observed absent. Producer exit1/CalledProcessError remains a process
failure, while the independent diagnostics child exits0. No timeout or operational
error is observed. The original guard preserves only its first OS error; this
does not establish absence of every later OS error or interruption durability.

Independent saved-only review does not rerun solver/auditor arithmetic. The
administrative launcher/preparer pass Ruff. [Documentation verification](experiments/0329-doc-verification.json)
covers archive CRC/manifest/pins, links/anchors, prior protected history, legacy,
diff and strict OpenSpec. Existing85+25 manufactured checks are reused by unchanged
source identity, not repeated. Public runtime/tests/CI/dependencies are unchanged;
full portable/live pytest is not rerun for this evidence-only stage.

## Consequences and revisit conditions

E17.8 is consumed once and its diagnostics question is answered. It yields no
admissible command pair, new physical state, miss-distance measurement, physical
accuracy, mission closure, strict M3 or safety qualification. SPICE queries,
physical-resource reads, native dispatches and propagations are all zero.
The existing1000 m/.01 m/s closure and all physical gates stay unchanged.
Automation remains PAUSED: choosing a bounded-return/solver policy or another
scientific episode needs a separately reviewed scope and user decision. The next
useful question is how to obtain an exactly admissible bounded result while
preserving the acceptance criteria; no repair, retry or new experiment is adopted here.
