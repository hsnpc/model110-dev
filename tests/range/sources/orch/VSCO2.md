# VSCO 2 Community Edition

Sam Gossner and Simon Dalzell recorded the [Versilian Studios Chamber Orchestra 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) library. Elan Hickler (Soundemote) edited the samples. The publisher provides these recordings under [CC0 1.0](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/LICENSE).

This subset uses 1,183 distinct recorded WAVs from the [audio revision](https://github.com/sgossner/VSCO-2-CE/tree/440300901dfe9275fd84e0b7763af1f8443ae62e) and 56 SFZ instrument maps from the [SFZ revision](https://github.com/sgossner/VSCO-2-CE/tree/6dd651d55dde97fd4028699be9d4481f26917891). The first round robin was selected where applicable. Identical waveform files with repeated SFZ mappings appear once. Only recorded roots are used. No sampler playback, virtual velocity interpolation, SFZ pitch adjustment or SFZ volume correction is applied.

## Rebuild

Run the following from the directory containing the VSCO2 source manifest, region table and fetcher. Adjust the file locations if kept in different directories.

~~~sh
python3 fetch_orch.py manifest.csv recordings/vsco2 --regions regions.csv
python3 fetch_orch.py manifest.csv recordings/vsco2 --regions regions.csv --offline
~~~

The fetcher verifies the Git object digests for the SFZ and WAV files, the SFZ region and velocity metadata, and the SHA-256 of every WAV. Feed the new recordings/vsco2/manifest.csv into the common excerpt preparation script. Keep the files and sfzs subdirectories alongside the rebuilt manifest. The diagnostic checks on the original download verified all 56 mapping files and 1,183 WAVs.

## Reading the labels

- The 20 instruments are bassoon, clarinet, flute, oboe, piccolo, horn, trombone, trumpet, tuba, cello, double bass, viola, violin, harp, pipe organ, glockenspiel, marimba, xylophone, timpani and tubular bells. The manifest separates bowed and plucked string playing, giving 24 labels. The instrument count merges these pairs.
- IDs include the original SFZ file stem, sounding MIDI note, dynamic token and a short hash. The region table links each ID to its original map, recording filename and MIDI velocity zone. Ens indicates a unison section, SViolin a solo violin, Stac staccato, Spic spiccato, Pizz pizzicato, Trem tremolo, Vib or VB vibrato, NV non-vibrato and Sus sustain. A MONO unison section contains multiple musicians on the same nominal pitch.
- v1 through v4 are source layer tags. They have no calibrated mapping to acoustic level. Some sources instead use p, mp, mf, f or ff. Quiet and loud describe source registrations or strikes. Single marks a recording without such a tag.
- Source key names use mixed octave numbering conventions. The original SFZ pitch_keycenter and WAV path were cross-checked against the source tree. Separate short-window recordings were inspected spectrally without using the tuner. Piccolo, glockenspiel, xylophone and tubular bells consistently have an acoustic line at twice the assigned keyboard frequency, with little energy at the assigned frequency. These rows use the measured series one octave above the keyboard index. The original key remains in regions.csv. This changes the label only. Other instrument groups retain the SFZ root.
- Tubular bells can have a perceived strike pitch below their measured resonant modes. The four tubular bell labels represent an acoustic mode for exploratory tests. They are not definitive perceptual ground truth. Timpani and organ registrations can have strong partials far from a model of a harmonic string. Evaluate those instruments and section recordings separately when interpreting apparent octave errors.

## Optional spectrum audit

The supplementary vsco_audit.csv uses channel zero and the SFZ keyboard root. Its onset locator matches the shared excerpt preparation routine with the original keyboard frequency as a guide. The audit uses a Hann window over the first 450 ms after onset, or the available shorter interval, with a 65,536-point real FFT. It omits bins below 32 when finding the largest peak. The three dB columns compare the largest spectral magnitude from 95.5% to 105% of each test frequency with that global peak. The test frequencies are one octave below the keyboard index, the keyboard index and one octave above. For each, the harmonic comb sums the square roots of normalized amplitudes divided by harmonic order inside the root, through order twelve. It searches ±100 cents at 2-cent spacing. This is a check on sample mapping. Its estimates have no influence on the tuner's input or decisions.
