# G♯5 to upper-note handoff

**v0.0.7 baseline for v0.0.8** · Native MONO direct input, A4 = 440 Hz, MIC profile, Standard response. The original 64 handoff trials matched the archived results. The comparison covered 1,920 frame times in the interval from −200 to +500 ms, including published pitch and label category. See [run metadata](results/run.json).

## What the previous tone changes

Each row combines four MetaPiano FeltUpright levels (pp, mp, mf, ff), two target notes, two sample rates and two suppression modes. Each of these 160 mixtures has a separate control that omits the upper recording. The 320 replays use 12 source clips, with repeated controls. These are paired diagnostics and do not enlarge the independent recording corpus.

| G♯5 at the new onset | G♯6 acquired /16 | G♯7 acquired /16 | Acquired before 200 ms /32 | Always correct 200–500 ms /32 | Back to G♯5 after acquisition /32 |
|---|---:|---:|---:|---:|---:|
| Absent | 16 | 14 | 30 | 22 | 0 |
| Cut | 16 | 14 | 30 | 27 | 0 |
| −24 dB | 16 | 14 | 26 | 16 | 11 |
| −18 dB | 8 | 14 | 16 | 9 | 9 |
| −12 dB | 1 | 10 | 5 | 4 | 6 |

The new note starts at 1,100 ms in each input. Acquisition requires three consecutive frames within 50 cents of the upper label in its first 500 ms. A return requires at least one later frame within 50 cents of G♯5. A return can follow natural decay of the treble note. Review the audio and remaining upper energy before treating one as a defect.

- **Cut.** All 32 mixtures emitted G♯5 during the first 120 ms. The matched controls also emitted it on 24 of the 96 early low frames. The last low frame in any cut mixture arrived at 187 ms. None of the 32 emitted the old pitch at 200–500 ms. A flag triggered on any one octave-related frame would obscure this distinction.
- **Ongoing residual.** The previous-note controls still tracked G♯5 throughout the late window at each residual level. Every late G♯5 frame in these mixtures coincided with G♯5 in its control. The lower signal is present, and the experiment cannot prove which note the player wanted or identify an internal cause from output alone.
- **Risk of a false upward switch.** No control emitted its omitted upper note (0/160). A candidate should preserve this result. Prioritize the G♯6 failures at −12 and −18 dB and track returns at −24 dB. Check sensitivity to rate and mode separately. A sensible intervention would require evidence of a new attack beyond the preceding note's own upper partials.

## Replay

Use the extracted v0.0.7 Dev and expanded audio directories alongside this kit. Supply the native `play` executable from the version under test, built with the Dev kit's `tests/range/native.py`. Run from the current handoff directory with NumPy, SciPy and SoundFile as recorded in run.json. Set V007_PLAY and CANDIDATE_PLAY to the two executables. Use a separate output directory. The verification switch expects the original v0.0.7 build. Omit it for candidate builds.

~~~bash
python3 replay.py --play "$V007_PLAY" --out replay-v007 --verify-v007
python3 replay.py --play "$CANDIDATE_PLAY" --out replay-candidate
~~~

Use `--dev` or `--audio` to override the sibling paths. Compare [pairs.csv](results/pairs.csv) by id, stage, rate and mode. The upper ID determines the matched lower dynamic. The [summary](results/summary.csv) has separate rows by stage, stage and rate and mode, then all three plus note. Empty grouping fields denote pooled values. Medians include only acquired trials. The [frame file](results/frames.csv.gz) retains the upper mix and matched control on the same sample clock.

The lower recording starts sounding 600 ms before the new attack. Its gain ramps over the preceding 100 ms to zero for cut, or to match the specified RMS ratio against the upper note over its first 200 ms. Fresh omits the prior entirely. Controls use the identical lower gain trajectory and scaling with the entire upper clip removed, including its pre-onset background. Fresh controls therefore contain silence. The 44.1 kHz inputs are resampled from 48 kHz with a 147/160 polyphase filter and Kaiser beta 8.6. They are not independent piano takes. Native output time uses samples consumed since estimated onset. No display delay or phone capture is modeled.

Track codes are H for the upper label, L for G♯5, X for another tracked pitch and a dash for no output. The original octave flag uses its historical 100-cent tolerance. The three post-onset windows cover [0,120), [120,200) and [200,500) ms. A shared low frame means the control and mix both produced L at the same timestamp. A mix-only low frame is a discrepancy with its control and by itself cannot establish a phantom note.
