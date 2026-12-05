# Resilience — victory-screen-only achievement

Status: user-approved revised philosophy and removal of the shield brace; numerical thresholds below are proposed for review and not yet calibrated against collection data. Supersedes the poor-start/strong-finish rules.

## Definition
Complete a substantial, genuinely challenging scheduled review workload with adequate recall. Reward perseverance through difficult material, regardless of whether performance was consistent, improving, or excellent. Never require an initial failure or a minimum number of Again/Hard ratings.

## Proposed qualification (all required)
- One ordinary completed review mission in the selected deck (or selected parent and its descendants). Do not combine unrelated deck hierarchies or abandoned missions to manufacture eligibility.
- At least 50 distinct cards genuinely due for normal review, counted once at their first committed attempt within the mission. Include young and mature review cards; exclude new cards, learning/relearning attempts, preview, early/filtered reviews, and duplicate attempts from qualification statistics.
- At least 40% of all eligible cards must have a native pre-answer FSRS difficulty of 7.0 or higher on the 1–10 scale. This measures the scheduler's estimate of how difficult material is to learn/maintain, not the current probability of recall. Unknown difficulty does not count as difficult; if a meaningful difficulty estimate cannot be established, fail closed. Use native state, not current button choices. For 50 cards, at least 20 difficult cards are required; for 100 cards, at least 40. The proportion is computed over all eligible cards, not merely those with known state.
- At least 70% first-attempt recall across all eligible distinct review cards. Hard/Good/Easy count as successful; Again does not. No upper bound. No bonus for getting an answer wrong. Typed-answer feedback does not override the native rating.
- Complete the actual due review workload for the selected deck/parent scope. Snapshot initial eligible due IDs and verify they were answered, rather than hidden through suspension, burial, rescheduling or moving cards. Respect normal scheduling limits and don't force future learning steps. If legitimate completion cannot be verified, fail closed.
- Reconcile undo using committed revlog identities; remove or recalculate the award if qualifying reviews are undone.
- One award per top-level deck hierarchy per Anki study day; no retroactive medals, no mid-review notification or progress meter, no changes to grading/scheduling.

## Examples
- 60 distinct due reviews, 30 difficult, 48 correct, mission completed: qualifies (50% difficult, 80% recall).
- 60 distinct due reviews, 30 difficult, 60 correct, mission completed: qualifies (100% recall is welcome).
- 60 distinct due reviews, 30 difficult, 40 correct: does not qualify (66.7% recall).
- 60 distinct due reviews, 10 difficult, 48 correct: does not qualify (16.7% difficult).
- 12 very difficult cards, all correct: does not qualify (insufficient workload).
- 60 qualifying cards but unfinished mission: does not qualify.

## Calibration and limitations
FSRS difficulty is a model estimate, not proof of subjective struggle. Thresholds (50, 40%, 7.0, 70%) are initial design choices; examine actual distributions and award frequency before treating them as final. The new rule avoids directly rewarding failures or an arbitrary ordering of answers. It may not cover decks without FSRS data; do not invent a difficulty estimate. Any alternate non-FSRS path needs a deliberate design decision. Precision, Comeback, and Perfect Run remain separate achievements; Resilience can coexist with Perfect Run.

## Art direction
Preserve the steel shield geometry, metallic gradient and fractured center of the prior design; remove the entire bronze reinforcement, its shadow, seam highlight and rivets. No checkmarks, no brace, no phoenix. Victory-screen tile only. Suggested subtitle: MISSION ENDURED. See new-medal-candidates.html for exact revised vector.
