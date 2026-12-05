# Resilience — victory-screen-only achievement

Status: approved concept; refined rules below are the assistant's design recommendation, not yet runtime-validated or separately confirmed. No live change.

## Definition
Finish a genuine scheduled review session strongly after a clearly difficult start. This celebrates persistence, NOT a proven change in memory ability. Do not describe a few later correct answers as recovery of the earlier failed memories.

## Qualification
- Same ordinary review session and top-level deck hierarchy. No joining unrelated decks or previously abandoned sessions to construct an eligible result.
- Count the first committed attempt on each distinct card that was due for a normal review, with pre-answer scheduled interval >=21 days. Exclude new, learning/relearning steps, preview, early/filtered reviews, and duplicate attempts.
- Fixed initial block of exactly 20 eligible distinct cards: at most 14 successful (Hard/Good/Easy), i.e. <=70%.
- At least 30 eligible distinct cards after the initial block. At least 90% successful across the ENTIRE remaining eligible session, not a cherry-picked best window.
- Complete the selected deck's actual due review workload; snapshot initial due review IDs and verify each was genuinely answered, not hidden via suspension, burial, rescheduling, or deck movement. If completion cannot be established, fail closed. Future learning steps not due now need not be artificially accelerated.
- Reconcile undo by committed revlog identities before awarding; if an undone answer would alter the initial block, recalculate. No preview or manual scheduling action can qualify.
- One award per top-level deck per Anki study day. Award at legitimate mission completion only; no visible progress meter or announcement that a poor start qualifies. Never alter scheduling, due dates or grading.
- Do not award retroactively or grant additional medals for repeated bad starts. Track separately from individual Comeback medals.

Example: 14/20 correct at the beginning, then 36/40 correct for the rest, with all scheduled due reviews genuinely completed => eligible. 14/20 then 27/30 followed by 7/10 => ineligible (34/40 = 85%). 15/20 followed by perfect recall => not Resilience; may be other achievements. Relearning the same card several times cannot inflate either block.

## Rationale and residual limitation
Mature first attempts reduce distortion from new-card learning and repeated relearning. A fixed opening block and all remaining eligible reviews prevent cherry-picking. A minimum of 50 mature cards, mission completion, and daily limit keep it rare. No rule can reliably distinguish intentional false ratings or unusually difficult opening cards from natural struggle. Treat as optional experimental achievement; evaluate actual frequency after instrumentation and remove if it rewards failure or confuses the user. No progress feedback encouraging bad performance.

## Art direction
A reinforced shield that has absorbed an impact and remains intact: fractured dark steel with a forged metallic reinforcement spanning the split. No checkmarks, green success badge, or generic phoenix identical to Comeback. Victory-screen tile, no mid-review HUD.
