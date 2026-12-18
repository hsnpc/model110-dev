# MODEL 110 · real recording sources

The benchmark uses 657 isolated excerpts of existing recordings. It never synthesizes missing keys or plays notes through a sampler. The material is intended for reproducible evaluation. The app package is separate and contains no recordings.

| Provider | Included recordings | Origin and reuse |
|---|---|---|
| University of Iowa Musical Instrument Samples | 239 stereo AIFF originals, 156 Steinway & Sons Model B piano files and 83 samples from eight other instruments | Lawrence Fritts, University of Iowa Electronic Music Studios. [MIS home and reuse statement](https://theremin.music.uiowa.edu/mis.html), [piano page](https://theremin.music.uiowa.edu/MISpiano.html). The provider permits use in any project without restrictions. |
| Meta Open Sound, Meta Piano v1.0.0 | 352 stereo WAV files from a felt-damped upright, A0–C8 at pp, mp, mf and ff | [Meta release](https://github.com/facebookincubator/Meta-open-sound/releases/tag/meta-piano-v1.0.0) and [sample map](https://github.com/facebookincubator/Meta-open-sound/blob/meta-piano-v1.0.0/systems/instruments/meta-piano/README.md). [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). |
| FreePats Upright Piano KW, 2022-02-21 | 66 recorded FLAC samples across 38 distinct root keys, A0–C8, H and L layers where available | [FreePats source at pinned revision](https://github.com/freepats/upright-piano-KW/tree/570f6c60ed2eff67accad3b85d5b452e57a3ad28). Kawai upright recorded in a living room by Gonzalo and Roberto, edited by Roberto. [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). |
| BiVib | 0 | [Zenodo record 2573232](https://doi.org/10.5281/zenodo.2573232). The source returned HTTP 403 for this network. No BiVib audio, substitutions labeled as BiVib or BiVib scores are included. The two upright banks above are separate controls. |

The Iowa subset includes flute, oboe, bassoon, horn, tuba, violin, cello and double bass. Some instrument names include a bowing technique or vibrato setting. The piano subset includes 74 C6–C8 recordings across three dynamic markings. The published mf G♭7 download link was unavailable. The other instruments have much sparser coverage and are mostly loud notes.

## Files and preparation

- `sources.csv` associates each source ID with the publisher's file or archive URL, original filename, nominal MIDI key, dynamic, selected channel and original SHA-256. Original paths are relative to the provider-specific download folder. The Meta digest in each row is for the individual WAV in the source ZIP.
- `clips.csv` lists the corresponding mono excerpts, checksums, estimated onset positions in original samples and independent spectral diagnostics. `review.csv` lists 19 recordings omitted from the screened summary. No original key label was rewritten.
- `clips/` in the audio package contains channel zero at the source sample rate, with up to 500 ms before the estimated onset and up to 1.2 seconds afterward. Short pre-rolls are left-padded with digital zero. The files use 24-bit FLAC at their original level. No loudness normalization, transposition, pitch correction or room simulation was applied.
- Extract the audio ZIP and open `index.html` locally. The player loads excerpts from `clips/`. Use a low starting volume because recorded levels vary. All charts and filters run offline. The player always plays the stored source excerpt. The −42 dB selection changes the results shown in the table only.

The original stereo libraries and long decays are not redistributed in full. Downloaders and integrity checks are in the development kit under `tests/real/`. Meta and FreePats are edited sample libraries. An isolated sampled note cannot reproduce every aspect of live phone capture.
