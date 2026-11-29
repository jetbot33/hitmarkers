# Hitmarkers — unofficial customized fork

This is an unofficial modification of [Glutanimate's original Hitmarkers](https://github.com/glutanimate/hitmarkers), based on v0.2.0. The original project and its license remain credited below. The modifications are not endorsed by the original author.

## What's new in this fork

### Animated feedback prototype (2026-11-28)

| Rating | Effect | Duration | Base nominal size (before global scaling) |
| --- | --- | --- | --- |
| Again | Single crimson damage vignette around the Anki window | 400 ms | Window perimeter |
| Hard | Small muted amber hitmarker | 250 ms | 60 px |
| Good | Pale-green hitmarker, instant impact pulse | 350 ms | 80 px |
| Easy | Electric-blue critical hit with luminous flash, heavier core and icy-blue burst | 450 ms | 104 px |

Effects use a transparent, mouse-pass-through Qt child widget and a short-lived 8 ms precise timer targeting approximately 120 Hz (actual repaint cadence depends on the platform and display). Built-in animations retain a fast initial impact with longer confirmation holds and fades; custom PNG animations retain their previous timings. They do not intentionally delay card advancement. Easy uses a brief luminous blue impact, heavier central arms, sharp inner recoil and a decelerating outward burst with a two-tone blue palette. The new renderer is enabled by default; set `animated_hitmarkers` to `false` in Config to revert to the original static PNG behavior. Custom PNGs take precedence. Runtime testing on macOS and other desktop platforms is still required.


- Optional hitmarker audio, **off by default**, to avoid interrupting other answer sounds and card audio.
- Separate optional transparent PNG images for Again, Hard, Good, and Easy.
- Automatic fallback to built-in animated effects (or original images when animation is disabled) if custom files are absent.

### Progression achievements

- **PROMOTED / CARD LEARNED**: New or learning card enters review (not relearning). Three metallic gold chevrons, sequential reveal and shine, 1,200 ms.
- **PRESTIGE / CARD MASTERED**: Interval crosses from below 21 days to at least 21 days while entering or in review. Centered chevrons inside a metallic hexagon, assembly, golden burst and shine, 1,600 ms.

Both appear in a separate mouse-transparent top-right HUD with an 8 ms animation timer, independently of center hitmarkers. Consecutive achievements queue. If both trigger on the same answer, enabled Prestige takes precedence. Mastery is a scheduling milestone, not a guarantee of recall. Both notifications can be disabled independently in Config. No new audio or external artwork is required.

### Configuration

In Anki, go to **Tools → Add-ons → Hitmarkers → Config**:

```json
{
    "play_hitmarker_sounds": false,
    "animated_hitmarkers": true,
    "hard_size": 60,
    "good_size": 80,
    "easy_size": 104,
    "size_percent": 120,
    "again_color": "crimson",
    "hard_color": "amber",
    "good_color": "pale_green",
    "easy_color": "electric_blue",
    "easy_outer_color": "auto",
    "show_promoted": true,
    "show_prestige": true
}
```

Set `play_hitmarker_sounds` to `true` to restore the original hitmarker audio. Adjust the three size settings (whole numbers from 16 to 256 logical pixels) to tune animated hitmarkers independently. Use `size_percent` (25–250, default 120) to scale all animated center hitmarkers proportionally, including their stroke widths and burst. Again’s built-in peripheral vignette is unchanged in size. Choose named color presets or custom #RRGGBB hex strings for each rating: Good supports `pale_green`, `emerald_green` and `white`; Easy supports `electric_blue` and `deep_blue`. Easy’s outer segments automatically coordinate with its core unless `easy_outer_color` is set to a custom hex color. See the in-app Config help for details. The original static renderer retains its 64 px size and custom PNG colors are unchanged. With audio enabled, the original shared Anki audio queue behavior is unchanged and may interrupt other sounds.

### Custom rating images

Open the add-on's folder via **Tools → Add-ons → Hitmarkers → View Files**. Create the folder `user_files/images/hitmarkers/` if needed, and place any of the following PNG files there. This is preferred over modifying the bundled image folder because Anki preserves `user_files` during add-on updates.

| Answer | Custom image | Original fallback |
| --- | --- | --- |
| Again | `again.png` | `lapsed.png` |
| Hard | `hard.png` | `passed.png` |
| Good | `good.png` | `passed.png` |
| Easy | `easy.png` | `passed.png` |

The existing `images/hitmarkers/` folder also accepts these custom filenames. No custom graphics are bundled in this fork yet. Transparent PNGs with square dimensions (e.g. 256 × 256) work well.

### Installing the fork

Build from this repository using the instructions below. Alternatively, for an existing v0.2.0 installation, back up the add-on folder and replace its `feedback.py` and `reviewer.py` with the corresponding files from `src/hitmarkers/`, and add the new `effects.py` and `achievements.py` alongside them. Copy `config.json` and `config.md` into the installed add-on's root folder and restart Anki. The upstream AnkiWeb listing and original releases below do **not** contain these fork modifications. No fork-specific release has been published yet.

The animated prototype has not been tested end-to-end in a running Anki GUI. Disable animation in Config if it does not work as intended.

---

## Original project documentation

<p align="center"><img src="screenshots/screencast.gif"></p>

<h2 align="center">Hitmarkers for Anki</h2>

<p align="center">
<a title="Latest (pre-)release" href="https://github.com/glutanimate/hitmarkers/releases"><img src ="https://img.shields.io/github/release-pre/glutanimate/hitmarkers.svg?colorB=brightgreen"></a>
<a title="License: GNU AGPLv3" href="https://github.com/glutanimate/hitmarkers/blob/master/LICENSE"><img  src="https://img.shields.io/badge/license-GNU AGPLv3-green.svg"></a>
<a title="Rate on AnkiWeb" href="https://ankiweb.net/shared/info/1776869150"><img src="https://glutanimate.com/logos/ankiweb-rate.svg"></a>
<br>
<a title="Support me on Patreon :D" href="https://www.patreon.com/bePatron?u=7522179"><img src="https://img.shields.io/badge/patreon-support-%23f96854.svg"></a>
<a title="Follow me on Twitter" href="https://twitter.com/intent/user?screen_name=glutanimate"><img src="https://img.shields.io/twitter/follow/glutanimate.svg"></a>
</p>

> Bringing the satisfaction of FPS games to Anki!

This is an add-on for the spaced-repetition flashcard app [Anki](https://apps.ankiweb.net/) that rewards succesful reviews with a satisfying hit marker effect.

For more FPS gamification goodness, make sure to also check out @jac241's [Anki Killstreaks](https://github.com/jac241/anki_killstreaks).

### Table of Contents <!-- omit in toc -->

<!-- MarkdownTOC levels="1,2,3" -->

- [Installation](#installation)
- [Documentation](#documentation)
- [Building](#building)
- [Contributing](#contributing)
- [License and Credits](#license-and-credits)

<!-- /MarkdownTOC -->

<!-- ### Screenshots

![](screenshots/screenshot.png) -->

### Installation

#### AnkiWeb <!-- omit in toc -->

The easiest way to install Hitmarkers is through [AnkiWeb](https://ankiweb.net/shared/info/1776869150).

#### Manual installation <!-- omit in toc -->

<details>

<summary><i>Instructions</i></summary>

1. Download the latest `.ankiaddon` package from the [releases tab](https://github.com/glutanimate/hitmarkers/releases) (you might need to click on *Assets* below the description to reveal the download links)
2. From Anki's main window, head to *Tools* → *Add-ons*
3. Drag-and-drop the `.ankiaddon` package onto the add-ons list
4. Restart Anki

Video summary:

<img src="https://raw.githubusercontent.com/glutanimate/docs/master/anki/add-ons/media/ankiaddon-installation.gif" width=640>

</details>

### Documentation

For further information on the use of this add-on please check out [the description text](docs/description.md) for AnkiWeb.

### Building

With [Anki add-on builder](https://github.com/glutanimate/anki-addon-builder/) installed:

    git clone https://github.com/glutanimate/hitmarkers.git
    cd hitmarkers
    aab build

For more information on the build process please refer to [`aab`'s documentation](https://github.com/glutanimate/anki-addon-builder/#usage).

### Contributing

Contributions are welcome! Please review the [contribution guidelines](./CONTRIBUTING.md) on how to:

- Report issues
- File pull requests
- Support the project as a non-developer

### License and Credits

*Hitmarkers* is *Copyright © 2020-2024 [Aristotelis P.](https://glutanimate.com/) (Glutanimate)*

This add-on is based on [Visual Feedback for Reviews](https://ankiweb.net/shared/info/1749604199) which is Copyright © 2017 Ja-Dark and Copyright © 2017-2020 Aristotelis P. (Glutanimate).

Hitmarkers is free and open-source software. The add-on code that runs within Anki is released under the GNU AGPLv3 license, extended by a number of additional terms. For more information please see the [LICENSE](https://github.com/glutanimate/hitmarkers/blob/master/LICENSE) file that accompanied this program.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY.


----

<b>
<div align="center">The continued development of this add-on is made possible <br>thanks to my <a href="https://www.patreon.com/glutanimate">Patreon</a> supporters.
<br>You guys rock ❤️ !</div>
</b>
