# 0318 — Qualify the approved numerical-profile comparison

Date: 2026-12-05 (Europe/Samara)
Decision status: accepted; user approved the ADR0317 diagnostic bundle
Implementation: E14 archived producer, standalone engine seam and separate auditor complete
Verification: 37 manufactured methods pass; real E15 unexecuted
Scope / milestone: M3 diagnostic preparation; no runtime adoption or F18 closure
Base revision: `7f083ace11512a9a3b1158ef510110b3c4013089`, initially clean dev
Related OpenSpec: [requirement](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md#requirement-separate-angular-response-and-numerical-profile-sensitivity), [design](../../openspec/changes/refine-physical-trajectory/design.md#angular-numerical-profile-proposal-2026-12-05), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier evidence remains immutable

## Context and constraints

The user's reply “давай” on 2026-12-05 approves the concrete question in
[ADR0317](0317-separate-response-and-numerical-profile.md): use the existing tighter
numerical bundle diagnostically on the same six frozen commands. It does not
replace the nominal setting or change physics,13kernels, spacecraft, initial/
target states and epochs, solver settings or1000m/0.01m/s mission closure.
The archive retains the scoped approval. E14 qualifies the adapter and arithmetic
before the one proposed physical comparison; it does not calculate real responses.

## Options considered

- Build another integrator, optimizer or process framework: reject; existing
  engines and qualified child guards already provide the required operations.
- Call the paired-profile wrapper with fabricated preceding nominal counters,
  or repeat the nominal episode: reject; this would violate its contract.
- Minimally adapt the archived worksheet, call the existing shared standalone
  engine normally, and independently audit saved arithmetic: selected.

## Decision and rationale

The minimal native seam calls `_compose_research_run(..., tighter=True,
register_control=True)` with a fresh environment and per-row budget. Manufactured
native modules prove0control/0attempted/0completed before entry and exactly
1control/3attempted/3completed after each complete row. The paired wrapper is
forbidden in the fake. Each returned `profile` and the complete three parsed
`integrator_settings_json` entries must match the existing tighter bundle.
A source-pinned AST-only test executes just the pure settings declaration to
check parity without importing the scientific module. Nominal0316 is authenticated
through its retained source/call identity; its rows did not retain actual settings
JSON and we do not invent that missing historical metadata.

Each profile's first baseline anchors its own signed forward/backward/centered
secants and affine-zero remainders at actual binary64 u,v,q. The producer retains
all six state/mass differences, tighter-minus-nominal centered responses and both
profiles' H/quarter-H contrasts plus their difference, scaled and in SI.
The independently written stdlib Decimal60 auditor reconstructs these quantities,
raw context/words, mass/rocket/residual/time ledgers and actual settings without
importing producer arithmetic. Its report supplies separate position/velocity SI
norms, with per-rad units for secants and m/m/s for interpolation remainders.
Readback remains1e-7+1e-12*abs(expected) in scaled components before SI.

Only tighter last-versus-first replay is gated at the unchanged inclusive
10m/0.0001m/s/1e-6kg binary64 threshold operands. A constant cross-profile offset
beyond the nominal replay thresholds succeeds; it changes endpoints, not the
within-profile response. Parameter-dependent profile offsets change responses.
No cross-profile replay gate, averaged baseline, mixed-profile hybrid, new scale,
Richardson estimate, cost comparison, solver selection or optimizer is introduced.

The6objectives/18arcs/shared120s/external180s/audit60s limits are unchanged.
The qualified180s watch and60s saved-audit guard are retained byte-for-byte;
new tests check their identity and the exact native argv rather than rerunning
successful earlier guard qualification. Partial counts, wrong/missing profile or
arc settings, dirty budgets, dry mass, drift, shared deadlines and first-error
persistence are refused. First failure stops without retry. Parent OS cleanup/
wait/flush/fsync/receipt cannot be preempted; an observer must not kill the cleanup
owner, and a late return must still be rejected after return.

## Consequences and revisit conditions

This qualifies a bounded research adapter and manufactured arithmetic only.
The actual tighter-minus-nominal effects are still unknown. A future comparison
changes a whole numerical bundle, including coefficients and step controls;
it cannot identify tolerance alone, the accurate profile, convergence, true
physical error or a unique cause. The prior baseline115634569.64m/5013.442148m/s
still misses mission closure. No admissible command pair,99% or safety is claimed.

After this stage's commit/push, E15 requires fresh exact archive/source/context/
Conda/kernel/resource/profile admission. Then only one tighter six-row episode
and one independent saved audit may run, retaining nominal0316 without repeating
it. Keep the same caps and first-failure stop. Changes beyond the scoped profile
exception require their own scientific justification and applicable user decision.
Automation may resume after the verified commit/push and pauses for a real
user decision/action or when the agreed command-pair goal is achieved.

## Evidence and verification

[Qualification result](experiments/0318-profile-qualification-result.json) and
[retained sources, input words, full logs and review](experiments/0318-profile-qualification-evidence.zip)
contain13Python source pins and the exact six-row plan/control/hex identity from
ADR0316. Final qualification-01 passes10+8+9+10=37 unittest methods under pinned
Conda Python3.12.14 with `-I -B`; each group returns below60s with unchanged source
hashes, full stdout/stderr and actual argv. Independent Fraction polynomial
oracles cover affine/quadratic/cubic responses, constant versus parameter-dependent
profile changes, rounded asymmetric offsets and signed zero. The separate Decimal60
auditor is tested on manufactured model/offset combinations and tampered words,
settings, ledgers and units. Independent exact-source/qualification review passes.

No real native entry, scientific import, SPICE query, physical-resource read,
propagation, physical objective, real profile diagnostic or optimizer ran.
Plan-only preparation reads authenticated saved archives. Applicable fullsrc/tests
and archived-script Ruff and strict OpenSpec pass. Runtime/tests/CI/dependencies
are unchanged; portable/live pytest and successful earlier E11/E12 work were not
repeated. [Documentation verification](experiments/0318-doc-verification.json)
checks links/anchors, archive CRC/manifest/pins, protected history, legacy file,
diff and strict validation. Old ADR/evidence and moon_to_mars.py remain intact;
F18, strict M3 and independent physical qualification remain open.
