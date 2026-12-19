# Additional MONO checks for v0.0.9

These synthetic checks use the native C++ engine. Each version uses its own release archive. The comparison covers the categorical outputs saved by the drivers. Within-band frequency changes, strobe phase and Android display latency are outside these checks.

| Test | v0.0.8 | v0.0.9 |
| --- | ---: | ---: |
| New upper attack acquired | 32/32 | 32/32 |
| False upper hit on same-note changes | 0/96 | 0/96 |
| Short treble attack acquired | 30/36 | 30/36 |
| Click stayed silent | 36/36 | 36/36 |
| Intended root acquired under a dominant ninth partial | 0/36 | 0/36 |

## Partial growth and upper attacks

[All 128 rows](overtones009.csv) match the [v0.0.8 file](../../v008/overtones008.csv) byte for byte. The pre-change reference was established in each case. All 32 simulated upper attacks produced at least three consecutive upper hits. The 96 controls comprise 32 harmonic surges, 32 repeated strikes and 32 single-partial modulations. Each retained the lower pitch throughout the 500 ms observation window. The driver classifies the measured frequency within 50 cents of the lower pitch or its second or fourth harmonic. A modulated partial here affects a 625–1,038 Hz source at 3.3 Hz. A low string with beating and a moving tuning key needs separate fine-motion checks.

## Off-grid strikes

[Paired results](strikes.csv) give v0.0.8 in `base_track` and v0.0.9 in `candidate_track`. The new baseline reproduces every v0.0.8 track in the [previous comparison](../../v008/strikes.csv). All 108 candidate status strings equal the corresponding baseline. A plus denotes an estimate within 50 cents, an x denotes any other voiced estimate and a dash denotes no output. A click has no expected pitch.

Among 36 short strikes, 30 reached three consecutive correct estimates, five produced exactly two correct estimates, and one had no output. The two-hit cases were 2,512 and 2,903 Hz at 44.1 kHz in both modes and 3,355 Hz at 48 kHz in Strong. The silent strike was 3,121 Hz at 48 kHz in Standard. None produced an incorrect voiced frame. The 36 clicks produced no pitch. In the ninth-partial stress case, each of the 36 trials produced one or more wrong estimates and no correct estimate. Both versions produced 65 wrong frames in that group. No wrong run reached three consecutive frames. A sustained-error counter alone would therefore miss this failure.

## Top-octave knock sweep

Assertion 7 of the Gemini piano repeat suite produced identical results in the [v0.0.8 log](../../v008/host/suites/logs/test_v005_piano_repeat_and_semitone.txt) and [v0.0.9 log](../regression/host/suites/logs/test_v005_piano_repeat_and_semitone.txt). Both versions detected 96/96 Standard and 96/96 Strong cases with zero knock locks or other incorrect tracked frames. These 192 cases belong to one existing Gemini assertion and should not be added to the regression pass count.

The 48 kHz sweep combines six synthetic notes from C7 through C8 with four levels and knock frequencies of 918, 932.33, 952 and 987.77 Hz, plus a 134 Hz impact. Detection requires two tracked estimates within 48 cents. This differs from the three consecutive estimates used for off-grid strikes. Success does not establish accuracy with sustained piano resonances or a real microphone.

## Reproduction

Use the native builds and environment from the [release instructions](../../../tests/release9/README.md). The Gemini stage of that runner already includes the knock sweep. From the development kit root, use a fresh output directory.

~~~sh
mkdir -p "$OUT/supplementary"
python3 tests/trace8/overtones.py --play "$BIN/play" --out "$OUT/supplementary/overtones009.csv"
python3 tests/trace8/strikes.py "$OLD_BIN/jobs" "$BIN/jobs" "$OUT/supplementary/strikes.csv"
cmp validation/v008/overtones008.csv "$OUT/supplementary/overtones009.csv"
python3 - "$OUT/supplementary/strikes.csv" <<'PY'
import csv, sys
with open('validation/v008/strikes.csv') as f:
    old = list(csv.DictReader(f))
with open(sys.argv[1]) as f:
    new = list(csv.DictReader(f))
assert len(old) == len(new) == 108
for left, right in zip(old, new):
    assert all(left[k] == right[k] for k in ('rate', 'index', 'scene', 'mode', 'hz'))
    assert left['candidate_track'] == right['base_track'] == right['candidate_track']
PY
~~~

The native archive SHA-256 values for this run were `dd302304dc20616c23baaca094b760759f5d9786777c7689e53ec17d54115ec3` for v0.0.8 and `be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484` for v0.0.9.
