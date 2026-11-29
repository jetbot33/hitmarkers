# Changelog

All notable changes to [Hitmarkers](https://ankiweb.net/shared/info/) will be documented here. You can click on each release number to be directed to a detailed log of all code commits for that particular release. The download links will direct you to the GitHub release page, allowing you to manually install a release if you want.

If you enjoy Hitmarkers, please consider supporting my work on Patreon:

<p align="center">
<a href="https://www.patreon.com/glutanimate" rel="nofollow" title="Support me on Patreon 😄"><img src="https://glutanimate.com/logos/patreon_button.svg"></a>
</p>

:heart: My heartfelt thanks goes out to everyone who has supported this add-on through their tips, contributions, or any other means (you know who you are!). All of this would not have been possible without you. Thank you for being awesome!

## [Unreleased]

- Added independent top-right Promoted and Prestige progression achievements with original metallic gold chevrons, sequential reveal, shine, and a Prestige hexagon burst. Detect real before/after scheduling transitions; queue consecutive achievements and preserve ordinary hitmarkers. Both are independently toggleable.

- Increased built-in Again/Hard/Good/Easy durations to 400/250/350/450 ms with quick initial impacts, longer confirmation holds and controlled fades. Easy's outer burst ends at 300 ms while its core persists. Updated the precise timer to 8 ms for approximately 120 Hz animation updates; actual display refresh is platform-dependent. Custom PNG timing and legacy static mode are preserved.

- Increased the default global size to 120%, retaining the 60:80:104 base size proportions. Existing saved size preferences remain respected.

- Added configurable colors for all four ratings, named green/blue presets, automatic or custom Easy burst color, and a global proportional size percentage for animated center hitmarkers. Defaults preserve the previous look.

- Refined Good's color to pale green (#8FE6A8); geometry and animation unchanged.

- Changed Good to emerald green (#42D66B). Enhanced Easy with a brighter initial core, longer central arms, tighter recoil and a faster, decelerating outer burst; preserved 280 ms duration and centered placement.

- Redesigned Easy as an electric-blue critical hit with lighter blue diagonal segments, a sharp inner recoil, and an outward split/fade over 280 ms. Other ratings and custom PNG animation behavior are unchanged.

- Increased animated Hard/Good/Easy sizes to 60/80/104 logical pixels and made each independently configurable. Preserved center placement, timing, colors and damage vignette.

### Unofficial fork changes (2026-11-28)

- Fixed the obsolete mandatory PNG/WAV check: built-in animations work without any media files; missing optional assets no longer interrupt reviews.

- Added an animated damage vignette and three differentiated hitmarkers, with Easy provisional.
- Added a configuration toggle to restore the static renderer.
- Preserved custom rating images and the audio toggle.

- Added a persistent sound on/off configuration, disabled by default.
- Added optional per-rating PNG images with original image fallbacks and user_files precedence.
- Documented configuration, custom images, and installation of the unofficial fork.

## [0.2.0] - 2024-01-29

### [Download](https://github.com/glutanimate/hitmarkers/releases/tag/v0.2.0)

### Added

- Added support for Anki 23.x (last tested on 23.12.1)

### Changed

- Dropped support for legacy Anki versions. The minimum supported version for this update is 2.1.64.
- Refactored add-on to make use of some new Anki add-on APIs, making it less likely to break on future Anki updates

## [0.1.2] - 2020-03-11

### [Download](https://github.com/glutanimate/hitmarkers/releases/tag/v0.1.2)

### Changed

- Normalized volume for passed and lapsed sounds

## [0.1.1] - 2020-03-09

### [Download](https://github.com/glutanimate/hitmarkers/releases/tag/v0.1.1)

### Fixed

- Fixed a playback error on Windows that would appear on Anki v2.1.20 and up (thanks to Hugo, Bruce, and Raghav on Patreon for the reports!)

## [0.1.0] - 2020-03-09

### [Download](https://github.com/glutanimate/hitmarkers/releases/tag/v0.1.0)

### Added

- Initial release of Hitmarkers

[Unreleased]: https://github.com/glutanimate/hitmarkers/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/glutanimate/hitmarkers/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/glutanimate/hitmarkers/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/glutanimate/hitmarkers/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/glutanimate/hitmarkers/compare/v0.0.0...v0.1.0

-----

The format of this file is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).