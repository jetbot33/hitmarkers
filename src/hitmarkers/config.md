**play_hitmarker_sounds**: Set to `true` to play the original Hitmarkers sounds, or `false` to mute them. Defaults to `false` to avoid interference with other answer sounds.

**animated_hitmarkers**: Set to `true` (default) for the new animated effects. Set to `false` to restore the previous static PNG renderer. Custom rating PNGs override the corresponding built-in effect in either mode.

**hard_size**, **good_size**, **easy_size**: Nominal animated hitmarker sizes in Qt logical pixels (defaults 60, 80, 104). Use whole numbers from 16 to 256. Invalid values fall back to the respective defaults. These settings also apply to custom PNGs in animated mode; the legacy static renderer stays at 64 px. Changes are read on each answer.
