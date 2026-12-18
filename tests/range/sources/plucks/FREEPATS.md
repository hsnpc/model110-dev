# FreePats recorded instruments

The 354 files with the `plk_` ID prefix come from nine [FreePats](https://github.com/freepats) banks. Each repository identifies its samples as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The links below point to the exact source revisions, with the source credits and processing notes. Counts refer to distinct source files. Repeated takes and velocity layers share instruments and keys.

| Instrument | Files | MIDI roots | Source and recording credits |
|---|---:|---:|---|
| ClassicalGuitar | 38 | 38 | [Spanish classical guitar](https://github.com/freepats/spanish-classical-guitar/tree/6f4eb1b092acc88f5448cea1a0001bd07b971af8), recorded in 2008 by Roberto. The published samples have noise filtering. |
| ElectricGuitar | 112 | 18 | [Electric Guitar FSBS clean](https://github.com/freepats/electric-guitar-FSBS-clean/tree/192cf0d9bf2c4ba6ead8e3524ba3f78818e4fe91), Fender electric guitar, bridge pickup, FreePats amplifier and effects processing. |
| ElectricBass | 25 | 13 | [Electric Bass Guitar YR](https://github.com/freepats/electric-bass-YR/tree/8dcb7ea9116f417273ef8c030d15e7b3aa654301), Yamaha RBX sampled by Andrea Biasior. The source paths identify 12 finger and 13 pick recordings. |
| Ukulele | 13 | 13 | [Ukulele](https://github.com/freepats/ukulele1/tree/86d345f6f7b79a106ace98eca0da19b087786dba), recorded by Mateusz Dąbrowski. The source bank has high-pass filtering and level matching. |
| Bagpipe | 26 | 15 | [Bagpipe in G](https://github.com/freepats/bagpipe/tree/496f2f6e82f226d650e270c0f0ad5febbebec249), recorded by Gilles Sadowski. Includes both separately recorded drones. |
| ButtonAccordion | 17 | 17 | [Button accordion HN](https://github.com/freepats/button-accordion-HN/tree/d70d16456fd99305d1c24c612b205ab38846eb0f), Hohner accordion recorded by Jeff Stauffer and processed by michael02022, with Piotr Barz. |
| Ocarina | 12 | 12 | [Ocarina](https://github.com/freepats/ocarina1/tree/241bdfde388624d9ea598ac183c3e50071c89924), recorded by Xavimart, Gonzalo and Roberto. |
| Hang | 51 | 9 | [Hang in D minor](https://github.com/freepats/hang-D-minor/tree/fdeca2ec981ab374607f250bccb1452b531ac13a), played by Mar, recorded by Gonzalo and Roberto. Unstruck surfaces resonate sympathetically. |
| WaterGlass | 60 | 20 | [Glasses of water](https://github.com/freepats/glass/tree/8b2fd2c0dfc334b6c16eaac418c8e73020be1105), recorded by Roberto in 2019, first three takes per root. |

## Reproduction

Run `python3 freepats.py recordings/plucks` from the directory containing the script. The importer requires Python 3.9+ and the standard library. It creates an original-file manifest, a local cache of commit ZIPs and a directory of unmodified FLAC files. Supply `--reference path/to/manifest.csv` to compare against the original 354-row manifest including each FLAC SHA-256. Each recorded file's permanent URL is also in the manifest. The importer reads only the full-size SFZ banks and skips sampler-only triggers such as accordion releases, muted strokes and taps.

All labels come from SFZ region or group root keys, cross-checked against sample names. The accordion uses middle C = C5 in filenames and MIDI 60 in the SFZ. Guitar selection keeps MIDI 40–83 for classical and 40–85 for electric. Only the published root files in range are selected. No MIDI note remapping, pitch correction, looping, sampler rendering or gain stages are applied by this importer. These are edited sound-bank samples. The source documentation does not establish that every file represents a separate recording session or exclude all pitch processing upstream.

Electric guitar layers are marked `soft` (41) or `regular` (71) by the presence or absence of the publisher's soft filename marker. This label is independent of playback velocity mapping. All other dynamics are marked `unknown`. Dynamics, techniques and repeated takes are not interchangeable.

The baseline sound check found five bagpipe recordings at or below −50 cents relative to the published note. Several SFZ regions request substantial tuning compensation. Those corrections are never rendered. Keep the original source labels and count review cases separately from screened results. Tone transformations of a Hang move the entire background resonance along with the struck pitch, which cannot reproduce all acoustic effects of retuning a single tone field.
