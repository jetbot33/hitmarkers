# Precision — approved rule revision and integration contract

Status: design fixed; runtime integration pending. The approved visual is preserved in approved-medals-and-victory.html. The user explicitly approves counting accepted and uncertain typos. Do not alter typed-answer feedback for this medal.

## Qualification
- Up to 3 expected comma-separated meaning units: all required.
- 4+ expected units: ceiling(0.75 × expected count), integer equivalent (3*n+3)//4.
- Count distinct expected meanings covered by a correct match, accepted synonym, accepted typo, or uncertain **spelling** typo. One submitted unit may not satisfy two expected meanings; two submissions mapping to the same meaning count once. A genuine semantic error never counts.
- Incorrect additional submitted meanings disqualify. Omitted expected units are allowed only up to the missing-unit allowance. No reward on blank, disabled, stale, duplicate or unavailable result.
- Final committed rating must be Good or Easy; genuine ordinary scheduled review on a later day, not a preview, same-day repeat, learning/relearning step or manual/filtered review.
- Provisional rarity gate for 1–2-unit cards (assistant recommendation, not separately approved): pre-answer interval >=21 days and native pre-answer FSRS difficulty >=8 on its 1–10 scale. Cards with 3+ expected units meet the complexity gate without this requirement. No FSRS data means no 1–2-unit medal.
- One reward per committed review; undo cancels/removes it. Do not modify scheduler.

## Why the current protocol is insufficient
Installed typed_review.py uses token-bound v1 counts of unique submitted units: ok, typo, uncertain, bad. Total submitted units != expected units. It also does not report distinct expected-unit coverage or distinguish ambiguous spelling from semantic ambiguity. Do not infer a denominator or coverage from v1; no Precision reward on v1 alone.

## Proposed additive v2 protocol (coordinate with Smart Answering Engine chat)
Retain v1 behavior and its subtle audio/visual feedback; extend the sender with token-bound expected_units and distinct matched expected-unit counts by mutually exclusive category (ok, typo, uncertain_typo), plus incorrect_extra_units. Sender must deduplicate and assign matches one-to-one; prefer exact/synonym > accepted typo > uncertain spelling typo. Do not transmit raw answers or card content. A malformed or stale result fails closed. Receiver checks integer ranges, total matched <= expected, nonzero expected, same card/token/answer render and one committed review identity. Snapshot result in will-answer hook before receiver invalidates it; dispatch after committed answer only. Never make a second collection operation.

Example: 4 expected, 2 correct + 1 uncertain typo, 0 incorrect extras = eligible coverage; 4 expected, 2 correct + 1 uncertain typo + 1 genuinely wrong extra = ineligible. 3 expected, 2 correct + 1 accepted typo = eligible coverage. These examples assume the scheduled-review and rating gates pass.

Production rollout: confirm the current sender contract and installed changes with the parallel Smart Answering Engine conversation before modifying shared receiver/reviewer code. The installed receiver still explicitly limits token injection to the test note type. Do not bypass its rollout boundary.

## General typed-answer correctness — user clarification, 2026-12-05
The user explicitly wants typos (including uncertain spelling typos) and partially correct answers counted as correct in general within Hitmarkers when interpreting typed-answer outcomes. Distinguish any accepted meaning coverage from full correctness and preserve the detailed partial/typo classifications for the Smart Answering Engine's existing educational feedback. A fully incorrect or blank submission remains incorrect. Precision still uses its separate stricter distinct-meaning coverage rule above.
Recommended boundary, pending explicit confirmation if disputed: this positive typed-result classification must not override the actual Anki rating. Hard/Good/Easy are successful native review ratings; Again remains a native failure for streaks, card ranks, and retention/session statistics, regardless of typed result. This preserves the previously approved separation between type grading and Anki review hitmarkers; no automatic rating or FSRS changes.
