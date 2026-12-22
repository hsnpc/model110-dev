# Instrument Tuner 110 · 0.1.0

Closed test candidate · December 22, 2026 · Android versionCode 19 · com.model110.tuner

[Evidence and limits](../../validation/v0.1.0/README.md) · [Replay](../../tests/release19/README.md)

## Tuning

The automatic chromatic MONO microphone path now checks the velocity of the running filter before invoking an extra pitch correction after a turn. If one hop of motion in the opposite direction is more than 20% of the proposed step, the normal tracking path takes over for this hop. This limits premature catch-up at a brief plateau. It leaves ordinary reversals available. No new noise threshold, pitch grid, response setting or hold timer was added. The preset, manual lock and pickup paths do not use this optional step.

POLY remains selectable on the same Basic and Pro presets, with the same limitations. A harmonic can trigger another string. Confirm the intended string in MONO. The history screen and store description explain this limitation. The MONO decay and octave decisions have not changed.

## Android and assets

The provided Model110.svg supplies the regular, round and themed launcher artwork. Five raster densities separate the background and foreground, with a monochrome layer for API 33+. The names are Instrument Tuner 110 and 악기 튜너 110. The store kit is separate from this development kit and the Android project.

When overlaying onto an old checkout, remove the v0.0.18 files app/src/main/res/drawable/ic_launcher_background.xml and ic_launcher_foreground.xml in the same folder. They have been removed from the new project. Keep your signing credentials outside the source. The Android source includes the ignored local SDK setting and the /app/release/ exclusion. The brief Android README is unchanged.

The English PRIVACY.md at project root and both localized in-app policies cover on-device audio processing, data sharing, preferences, Android backups, the GitHub issues address and effective date. The address in the app is selectable plain text. No web content is loaded into the native bridge. This release adds no permissions or telemetry.

## Device checklist

Build the release bundle with the existing upload key. Check an update and a clean install, round and themed icons, microphone grant and denial, pause and resume, both localizations, privacy scrolling, pitch reference retention, MONO and POLY switching and a wired input. Review store previews against a phone. Confirm the public policy URL and issue tracker before using them in Play Console. No publication or signing was performed here.
