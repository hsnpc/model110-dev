# C♯3 FeltUpright late drop

For MetaPiano `meta_049_3`, the new `periodicRoot` exception in `mono/scoring.cpp` changed the attack decision. The native driver fed 48 kHz PCM directly to the MIC profile, bypassing callback gain. Only the zero-padding case changed in either mode across [nine start positions](../../range/real/decay-offsets.csv).

| Build at zero padding | First correct | Standard correct at 500–1,000 ms | Strong correct at 500–1,000 ms |
| --- | ---: | ---: | ---: |
| v0.0.15 | 167.33 ms | 21/21 | 21/21 |
| v0.0.16 | 143.50 ms | 3/21 | 4/21 |
| v0.0.16 with periodicRoot disabled | 167.33 ms | 21/21 | 21/21 |

Standard stopped publishing at 572.50 ms and Strong at 596.33 ms. The lost frames were blank. The rule admits an earlier initial observation, which changes the subsequent tracking trajectory. Disabling it alone restored all 18 complete v0.0.15 frame streams exactly. This isolates the trigger on this clip. It does not identify which later tracking decision ends the note. Other start offsets already show intermittent gaps in both builds.

The [data](ablation.csv) include SHA-256 of each full frame block without the terminating newline. The [probe](../../../../tests/release16/host/late.py) changes a temporary copy of one translation unit, linking it before the release archive. No production files change. After the [host build](../../../../tests/release16/host/README.md), run from the Dev root with the external recording bank.

~~~bash
export APP AUDIO PYTHONPATH
export OLD_BIN="$LAB/v015" BIN="$LAB/v016" LATE_OUT="$LAB/late"
python3 tests/release16/host/late.py
~~~

## Effect on other changes

An additional [single-rule comparison](root-effect.csv) tested both settings on the 170 original and 249 transformed inputs whose first 500 ms changed between the two releases. With the rule active, the 169 screened originals acquired G♯3 on felt upright in both settings, replacing a brief lower octave and blanks. Third matches came earlier on 43 common Standard and 29 common Strong hits. None came later. The 249 transformations had 12 and 3 earlier third matches respectively, with no stable count changes. The remaining original is a short clip retained only for review. This subset is selected by the two release outputs. It cannot reveal contributions cancelled by other changes on unchanged clips.

A separate [extended decay comparison](extended-decay.csv) follows these 169 screened original notes at 48 kHz from 500 ms to one second or the end of available audio. It verifies the same first-half-second status strings. The largest loss was C♯3. A spiccato violin A4 ended one hop earlier in Standard. Felt upright G♯3, pizzicato double bass D2 and bowed double bass B3 each gained 21 frames per setting. Trumpet D♯4 gained two in Strong. Across this selected panel, correct frames increased by 44 in Standard and 48 in Strong with zero new wrong readings. The comparison uses a nominal pitch band even late in the decay, when audibility can be uncertain.

The [rule probe](../../../../tests/release16/host/root_effect.py) and [tail probe](../../../../tests/release16/host/extended_decay.py) use the folders from the [main replay](../../../../tests/release16/README.md). Run these after setup and build with the complete release validation package present.

~~~bash
export OLD_BIN="$LAB/batch" BIN="$LAB/final" REGRESSION_BASE="$LAB/reference"
export LATE_OUT="$LAB/late"
python3 tests/release16/host/root_effect.py
python3 tests/release16/host/extended_decay.py
~~~
