# COMMAND Gold — approved career progression visual

Status: owner-approved visual direction, 2026-12-15. Derived from the CP66 shape comparison; approval applies to COMMAND Gold, not the other review-bar designs.

Open `COMMAND-Gold-Approved.html` for the exact gold painter and motion, isolated in a standalone preview. `command-gold.js` is the extracted renderer with the original bounded motion and threshold sweep. It is not an Anki installation package.

Integration contract: the career system supplies confirmed normalized XP progress and real threshold events. The renderer is presentation-only. Its demo values (level 12, 420/1000 XP, +75 XP) are illustrative and MUST NOT define progression, award amounts, level thresholds, persistence or synchronization. Do not introduce an independent XP counter. Preserve honest grading and existing career mechanics. Do not use COMMAND Gold for daily review progress. No native deployment or performance qualification is implied by this visual approval.

Original CP66 painter, helpers and controller are retained verbatim, apart from isolating the style selection. The standalone host is only a preview wrapper. No other progress-bar artwork or runtime files are included.

SHA-256:
- `command-gold.js`: `7eb1f4768362c60ea666ab7b61214518cf32dfc1ae72b716564be9e1d494317f`
- `COMMAND-Gold-Approved.html`: `5e21c964946ddc7249c62e978d86b5d545078227e1acb32e59101bb79c9779e4`
