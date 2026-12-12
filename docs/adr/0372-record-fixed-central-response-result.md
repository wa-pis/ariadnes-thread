# 0372 — Record the fixed central-model response challenge

Date: 2026-12-12 (Europe/Samara)
Decision status: accepted within ADR0370
Implementation: E23.3 complete; one retained offline producer/audit pair
Verification: independent evidence PASS; primary retrospective central screen PASS
Scope / milestone: M3; no optimizer, native/SPICE query or propagation
Base revision: `514d92d134fca99717c5884b27f6b598e8431196`, clean pushed dev
Related OpenSpec: [design](../../openspec/changes/refine-physical-trajectory/design.md#e23-fixed-central-model-challenge), [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md)
Supersedes / Superseded by: none; earlier failed candidate/experiments stay failed

## Context and constraints

The user's six-hour campaign authorizes one saved-only E23.3 after qualified push.
[ADR0370](0370-validate-a-fixed-central-response-model.md) freezes the complete
nominal/full-span matrix and13 excluded responses; [ADR0371](0371-qualify-fixed-central-response-challenge.md)
qualifies its actual cold path. Fresh preflight confirms all three capsule pins,
all qualified sources, clean dev, Python3.12.14, available disk and fresh output.
No observation, target, kernel, source or scientific threshold is changed.

## Options considered

- Select columns/spans using the challenge result: rejected.
- Evaluate the fixed whole matrix and old B on every excluded response: selected
  once; no refit or native work is needed for this retrospective question.

## Observed result and decision

The single producer and conditional independent Decimal90 audit exit0. All13
excluded responses/six fitting columns verify. New optimizer/native/SPICE calls
are zero; no veto or changed source/input exists. Caller request SHA256 is
`79e0ba0225715029b991128826fa2a1b9eeeb7e75b0154d5a81b839468d84e34`.
The parent phase intervals are0.119742166s and0.114841542s; the external caller
through final receipt takes0.275067708s, below unchanged60/60/150s.

| E21.9 excluded mixed response | Old B | Fixed central matrix |
| --- | ---: | ---: |
| Relative six-component response-vector defect | 15.684625% | 0.806245% |
| Position response defect | 744.279334m | 330.173177m |
| Velocity response defect | 0.154116834m/s | 0.007211476m/s |
| Predicted weighted-cost reduction | 4251714.472373348 | 70161.727548854 |
| Actual/predicted reduction ratio | 0.05521884584 | 3.34619420306 |
| Original retrospective progress screen | false | true |

Actual reduction remains234774.766000922 against both saved baselines. Both actual
SI miss blocks improve, as already observed in ADR0360. The central model improves
response-vector prediction substantially and passes the unchanged ratio>=0.25
screen; it underpredicts the cost improvement by3.346194x. This is not99% accuracy,
a probability or target coincidence: cost reduction is a small projection of the
large residual, so a modest vector error still affects that projection strongly.

All12 half-span outcomes are retained, including negative reductions and SI-block
trade-offs. Maximum central response defect there is1.171701%, versus old B's
3.279030%. Only axis3-minus, axis4-minus and the mixed row pass the central progress
screen; old B passes the two one-axis rows. No favorable row is silently selected.
These are retrospective finite-response observations, not a derivative-error bound.

## Consequences and revisit conditions

This justifies specifying a prospective trial with the complete central model.
Before propagation, freeze the new command-generation method, exact delivered
words, physical resource identity, prediction/acceptance rules and execution caps.
Do not automatically adopt this matrix, select a more favorable span, increase
scientific tolerances or rewrite the old E21.9 rejection. A new measured response
is needed before claiming prospective usefulness.

The physical endpoint has not changed: saved mixed miss115633979.7278275m and
5013.438826043454m/s, with closure=false. M3/task3.9, physical accuracy and mission
safety remain open. The six-hour budget ends2026-12-12 18:05:31 Europe/Samara;
current-chat research may specify the next bounded step, automation stays PAUSED.

## Evidence and verification

[Closed evidence](experiments/0372-fixed-central-response-evidence.zip),
[numerical summary](experiments/0372-fixed-central-response-result.json) and
[independent saved review](experiments/0372-independent-review.json) retain the
request/preflight, exact reports/claims/logs/receipts and source/capsule hashes.
[Document verification](experiments/0372-document-verification.json) covers links,
protected historical/code/evidence identities, diff and strict OpenSpec. Existing
ADR0371 runtime qualification is reused by unchanged source identity; no runtime
tests or numerical episode were repeated for document retention.
