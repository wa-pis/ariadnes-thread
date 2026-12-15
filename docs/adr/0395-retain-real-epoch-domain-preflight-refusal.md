# 0395 — Retain the real epoch-domain preflight refusal

Date: 2026-12-16 (Europe/Samara)
Decision status: accepted failure accounting; no scientific success
Implementation / verification: failed actual entry preserved; independent saved-only review47/47 PASS
Scope / milestone: M3; first ADR0394 retained entry, no physical trajectory computed
Measured revision: `ec60517164e6dbe4a1ce5d8cdabdaf8f230ed9be`, clean dev and verified origin/dev
Related OpenSpec: [tasks](../../openspec/changes/refine-physical-trajectory/tasks.md#e29--choose-the-arrival-boundary-before-more-native-targeting), [requirements](../../openspec/changes/refine-physical-trajectory/specs/research-trajectory-experiment/spec.md)
Supersedes / Superseded by: none; records the consumed ADR0394 entry, repair design in [ADR0396](0396-keep-burn-epochs-distinct-in-the-numerical-domain.md)

## Context and constraints

[ADR0394](0394-fit-with-measured-anisotropic-secants.md) passed209 selected cases,
9722portable/42existing skips/413live/Ruff/strict and a frozen2196-file full run.
That qualifies implementation behavior, not feasibility of its numerical box
under the retained absolute epochs. The first retained entry ran at23:59 on
2026-12-15 Europe/Samara; this result record is written on the following day.
Original physical inputs, gates and the no-global-cap authority remain unchanged.

## Observed outcome and decision

Owner exited1 after5.143652916s; actual entry/native child exited2. No deadline
expired. Checkout/source/resource/preflight identities and original clocks pass
the independent47-check saved-only review. Native evaluations/arcs/objective
requests/solver calls are all zero; initializer is empty. Source ordering proves
the refusal occurred in static validation before factory, SPICE or integration.
No final orbit-result, admission or ordinary numerical audit exists.

The first durable checkpoint records `ValueError: E24 representable burn/coast
epochs`. The new box includes32/64 invalid corners: at minimum total-burn
fraction and either split extreme a burn lasts about1.164375612e-8s, while each
absolute TDB epoch has binary64 spacing1.192092896e-7s. Rounded burn start/end
epochs coincide. The native wrapper subsequently masks this with `E26 result
data profile differs`: early producer state still has the synthetic default
before it copies the retained profile. The parent records generic child failure.
Retain all three errors in their actual order, not a fictional trajectory result.

Reject an unchanged retry or bypass of the epoch guard. Accept the refusal as
correct physical-domain protection and the profile mask as a reporting defect.
Fix the numerical domain under a separately identified policy, qualify it on
the actual saved epoch scalars before another full suite, and preserve the first
failed entry permanently. The static post-refusal half-ULP proposal is exploratory
and **not adopted**; ADR0396 chooses an explicit conservative full-ULP guard.

## Consequences and revisit conditions

The real target remains at the ADR0391 genuine return; no new fit occurred and
no feasibility/accuracy/closure/safety conclusion follows. Artificial cold tests
missed a retained epoch-dependent numerical-box condition. Add cheap saved-only
retained static validation before expensive qualification; no new SPICE queries
or propagation are needed to detect this class of refusal. Model/profile precision
disagreement in ADR0393 remains unresolved. M3/task3.9 stays open.

## Evidence and verification

[Outcome and exact receipts](experiments/0395-span-preflight-refusal-outcome.json),
[closed failed-entry evidence](experiments/0395-span-preflight-refusal-evidence.zip).
Archive SHA256 `5ef3f8cc494cd9ee380fc5ce14fec458242bdf6ff974e70363aa5daedb374c85`;
735240bytes/119members. Includes exact pre-dispatch bundle,
request/source/Git snapshots, logs/checkpoint/owner, independent failure review,
post-refusal scalar forensics and six external artificial owner cases. Original
files and protected physical sources remain unchanged. Artifact CRC/inventory,
factual/source/link/diff and strict OpenSpec checks accompany publication. Runtime
tests are not repeated for this evidence/design-only stage; ADR0394's full result
remains9722portable/413live. No new scientific run.
