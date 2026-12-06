# Resilience — approved victory-screen achievement

Status: user approved 2026-12-05. Qualification and fractured steel shield locked for implementation. Supersedes all previous proposed rules, including FSRS difficulty and poor-start/strong-finish criteria. Runtime integration and verification pending.

## Meaning
Reward determination: the learner experienced repeated genuine setbacks but persevered and completed the mission. Never call this a consolation prize in the UI. Display RESILIENCE — AGAINST ADVERSITY. Optional descriptive copy: Defeat was never an option.

## Approved qualification (all required)
- At least 10 distinct eligible cards studied in one completed ordinary review mission. New and existing cards are eligible, including difficult new material and returning learners. No FSRS requirement.
- Count only the first committed eligible attempt of each distinct card in the mission. Again is failure; Hard/Good/Easy are successful native ratings. Subsequent learning/relearning repetitions cannot inflate either numerator or denominator. If an already-learning or relearning card is genuinely scheduled and its first attempt in this mission is eligible, count once. Exclude preview, early/unscheduled filtered reviews, manual reschedules and duplicate attempts.
- First-attempt success rate at least 50% and strictly below 70%, evaluated without rounding. Use integer comparisons: 2*successes >= total and 10*successes < 7*total. Display rounding must not change eligibility. No separate minimum Again requirement (already implied).
- Complete the selected deck's legitimate scheduled workload (selected parent includes descendants). Respect normal scheduling limits, do not require future learning steps before they become due, and do not let suspending, burying, rescheduling or moving cards falsely certify completion. Capture eligible workload and reconcile genuine committed reviews; fail closed if completion cannot be established.
- One award per top-level deck hierarchy per Anki study day. Award at mission completion only; no visible mid-review progress or announcement of qualifying failure rate. Do not combine unrelated missions to manufacture eligibility. Do not modify Anki ratings or scheduling.
- Undo reconciles the distinct-card ledger and award, including persistent day/deck deduplication. No retroactive awards. Typed-answer partial/typo feedback does not override native review rating.

## Examples
- 5/10 or 6/10 successful and mission completed: qualifies.
- 7/10 or 4/10: does not qualify.
- 13/20, 67/100, or 9/13 (69.23%) successful and mission completed: qualifies.
- 8/15 and mission abandoned: does not qualify.
- 6/9 successful: insufficient distinct cards.
- A previously failed card subsequently answered successfully contributes only the first failed attempt to this metric.

## Art direction
Approved fractured steel shield with metallic gradient, fractured center, no bronze brace, no checkmark. The exact vector is in new-medal-candidates.html. Victory-screen tile only. Subtitle AGAINST ADVERSITY. No additional artwork changes.

## Implementation note
Use the future victory-screen/session ledger for reliable mission completion and persistent once-per-day deduplication. Add pure qualification tests for the boundaries, first-attempt handling, undo, and incomplete missions. Deliberately inaccurate ratings can theoretically game any bounded performance award; the reward is deliberately limited to mission completion, and there is no in-review progress indicator encouraging failure. Do not market this as a measure of mastery.
