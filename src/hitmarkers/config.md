## Graphical settings

Open **Tools → Add-ons → Hitmarkers → Config** to use the native configuration dialog. The General, Appearance, Awards, and Medals tabs share an interactive reviewer preview. Adjustments are previewed without saving; click Save to persist them, or Cancel to discard them. Restore Defaults resets the draft only until Save is clicked. The preview uses the same animated Qt renderer, actual custom PNGs when present, and the original static artwork when animation is disabled. All previews are silent and independent of review scheduling. Achievement preview buttons are available even if the corresponding award is disabled for real reviews. Oversized animated effects are proportionally fitted to the mock reviewer, with a visible scale notice; actual review sizes are unchanged. Missing static artwork is reported in the preview. Light/dark preview mode is for auditioning effects only.

The JSON keys below remain supported for compatibility with existing settings.

**play_hitmarker_sounds**: Set to `true` to play the original Hitmarkers sounds, or `false` to mute them. Defaults to `false` to avoid interference with other answer sounds.

**animated_hitmarkers**: Set to `true` (default) for the new animated effects. Set to `false` to restore the previous static PNG renderer. Custom rating PNGs override the corresponding built-in effect in either mode.

**hard_size**, **good_size**, **easy_size**: Nominal animated hitmarker sizes in Qt logical pixels (defaults 60, 80, 104). Use whole numbers from 16 to 256. Invalid values fall back to the respective defaults. These settings also apply to custom PNGs in animated mode; the legacy static renderer stays at 64 px. Changes are read on each answer.

**size_percent**: Global scale for all three animated center hitmarkers (and animated custom PNGs). `120` = default (20% larger than base sizes), `100` = base sizes, `125` = 25% larger than base sizes, `75` = 25% smaller. Range 25–250. Scales geometry, stroke thickness, outlines and the Easy burst proportionally. The built-in Again vignette stays window-sized. The legacy static renderer remains unchanged.

**again_color**: `"crimson"` (default) or a custom hex color such as `"#EF3542"`.

**hard_color**: `"amber"` (default) or a custom hex color.

**good_color**: `"pale_green"` (#8FE6A8, default), `"emerald_green"` (#42D66B), `"white"` (#FFFFFF), or a custom hex color.

**easy_color**: `"electric_blue"` (#389BFF, default), `"deep_blue"` (#2979FF), or a custom hex color. The outer burst and initial flash adapt automatically to the core color.

**easy_outer_color**: `"auto"` (default) for a matching lighter color, or a custom hex color to override the outer burst. The initial core flash still adapts to the core color.

Use six-digit hex strings starting with #. Invalid values fall back to defaults (or automatic outer color). Named presets are case-insensitive and accept spaces or hyphens in place of underscores. Colors affect built-in effects only; custom PNG artwork is not recolored. Settings are read on each answer.

**show_promoted**: Show PROMOTED / CARD LEARNED when a new or learning card enters review, or RECOVERED / CARD RELEARNED when a relearning card returns to review. Both share the same setting, insignia and duration. Default: true.

**show_prestige**: Show PRESTIGE / CARD MASTERED when a card enters or remains in review and its interval crosses from below 21 days to at least 21 days. Default: true. This is a scheduling milestone, not a guarantee of mastery. If both milestones occur on the same answer, Prestige takes precedence when enabled. A later lapse or reset followed by another qualifying crossing can earn the milestone again. Preview-only filtered reviews are excluded. Achievements are independent of hitmarkers. When Advanced Answer Sounds graduation playback is detected, the corresponding visual starts with that sound and replaces an older award; otherwise a bounded fallback delay is used and consecutive fallback awards can queue. Up to four pending awards are retained (the oldest pending award is discarded if the queue overflows). Leaving the reviewer cancels active and queued effects. Promoted uses two forged-gold chevrons; Prestige uses three centered chevrons in a double hexagon with an assembling frame.

**show_medals**: Enable live streak medals (default: true). Hard, Good and Easy extend the streak; Again resets it. Medals appear at 2x through 10x and a higher medal replaces the previous one. Leaving the review screen resets the streak.

**medal_size_percent**: Independent scale for the complete medal and caption. Default 125 (25% larger than the original medal); valid range 50–200. The Medals tab slider automatically replays the selected medal at the requested size. Save applies the setting to real reviews; Cancel leaves the existing setting untouched. The same renderer fits oversized medals to the available window space and gives progression awards priority. A preview may be smaller than the requested size without changing the saved value.
