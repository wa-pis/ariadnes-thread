# E47 finite numerical discovery repair

Only `src/space_nav/research_e47/pareto.py` changed. Final module SHA-256:
`16121405c38a08252261e64b740b917ae709fb473b8fea32f505c2aa574c7d61`.
`snapshot-07/sources.json` pins the external184-source snapshot. This focused
result is not a full qualification or physical result.

The artificial continuous controller had stopped after two accepted pairs:
endpoint0 reached essentially zero position norm, but its radial norm support
was unsuitable for dual recovery. Its feasible certificate had gap0.38157.
Explicit affine constraints `-slope.x <= cap`, already implied by every variable
Lorentz constraint, expose its nonnegative-cap bound even at zero norm. They add
no restriction and change no objective or admission gate. The original replay
remains under the parent's `pareto-integration-01/artificial-controller-01`;
the distinct repaired replay closes after three artificial pairs.

A fixed tiny discovery cushion left exact primal errors on some historical full
matrices; a larger fixed cushion produced high-multiplier complementarity loss.
The method keeps the original initial ULP-bounded cushion and adjusts individual
cone cushions only after an exact failed certificate. Primal excess increases
its own discovery cushion; dual weights limit the artificial interior's share
of the unchanged gap. Every optimizer return is published before its derived
proof. Failed attempts, guards, raw calls and candidate certificates remain
nested in each stage; the top raw ledger is their ordered concatenation.
Cold replay reconstructs all operands, metadata and decisions without SciPy.

Refinement stops on a certificate pass, malformed/overflow refusal, no changed
guard, a repeated guard, or failure of strict rational numerical-merit decrease.
The merit is a discovery diagnostic only, never admission. There is no research
retry quota or acceptance relaxation. Five mathematical stages, original caps,
exact primal checks and1e-7 gap rule remain unchanged.

Final focused command passed110 tests in7.94s (raw0/exit0; outer8.11498s), including
the parent's19 conic analytic cases,20 adversarial/refusal cases and both
continuous-controller modes. Ruff passed. See `final-all-focused-01.*` and
`final-ruff-01.*` for exact commands, resources and streams.

The frozen actual scoped input passes all five stages, one discovery attempt
each. Fine gains are12635.838791131973m/.32683188785503736m/s;
coarse12635.777150392532m/.32680439254448573m/s. Exact gaps are below8.32e-11.
The separate cold check blocks NumPy, SciPy, TudatPy, SPICE and physical entries,
reports no forbidden import attempts and exactly reproduces the saved proposal.
See `final-scoped-proposal-01.json`, both `final-scoped-*-01.json` receipts and
their outer process records. No scientific claim or physical integration occurs.

All27 frozen historical E46/legacy/new calls replay identically. New selection
admits eight of nine radii:8/4/1.5/1/.5/.03125/.0009765625/.00048828125. Radius2
still refuses endpoint1 with feasible primal but gap1.542294258918126e-7>1e-7.
This is a numerical coverage limit, not physical impossibility, scope-expansion
authority or full-radius qualification. See `final-historical-01.json` and
`summary.json`. The current measured346 scope passes separately.

Rejected variants remain separate: constant1e-12 cushion in snapshot02 failed
two scalar tests; warming endpoint1 from endpoint0 in snapshot05 worsened some
historical results; shrinking the gain scale with a baseline bound in snapshot06
also worsened discovery. Neither warm start nor gain-scale change is in final
source. Snapshots01/03/04 and intermediate raw historical returns/test process
streams remain intact. An early unhashable-list implementation error was fixed;
its failed focused receipt remains. Prototype assertion-failure streams do not
serialize every transient scalar return; this evidence limitation is not
represented as a recovered or complete raw historical receipt. Final production
attempt retention is exercised directly by passing focused checks.

Independent review must recognize implied cap rows and nested numerical attempts.
Full source/native Q, complete portable/live lanes, current hosted CI and physical
results remain root's gates. Snapshot08 separately assesses root's exact
`y/norm_upper(y)` support suggestion. It leaves radius2's1.542294258918126e-7
gap unchanged and preserves the same8/9 admission set. The minute rounding
changes do not justify invalidating all final receipts; the canonical support
implementation remains unchanged. Its complete returns are
`exact-support-historical-01.json` with the distinct actual process receipt.
