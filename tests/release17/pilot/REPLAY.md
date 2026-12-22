# Reproducing the planning study

This archive contains scripts, measured results and a design proposal. It contains no mobile build, signing data, private captures, instrument waveforms or compiled binaries. Scripts expect the existing Android v0.0.15 and v0.0.16 project trees, Dev v0.0.16 with validation archives, and the expanded v0.0.6 listening set. Extract each into its own folder. Leave the old validation paths intact.

The host uses Python 3.12, NumPy, SciPy, libsndfile, GNU ar and g++ 14.2 on Linux. The Dev tree includes a compatible FLAC reader. Keep Python assertions enabled. The release digest checks in scan.py require matching toolchains. A mismatch should be investigated before comparing frame outputs. Use a fresh scratch folder with several GB free. Use absolute paths in these exports.

~~~bash
export A=/data/Android16
export B=/data/Android15
export R=/data/InstrumentTuner110_RealAudio
export D=/data/InstrumentTuner110_Dev
export W="$(mktemp -d)"
export JOBS=8
bash replay.sh
~~~

The runner writes into W. Its results folder corresponds to the archived results directory. Run the steps separately with the same environment for closer inspection. Job caching is for a single immutable configuration. Do not reuse W for another corpus or another build. The pilot used overlapping execution of independent steps, with the same packet and case boundaries. To inspect the archived tables without running the engine, open the CSV files directly.

## File guide

| Files | Contents |
|---|---|
| scan.py, score.py, results/44*.csv, results/48*.csv | Aligned frame status strings on both versions, 0–500 ms, 500–1,000 ms and the remaining recorded samples. Relative sample position is first_sample plus index times step_samples. |
| report.py, results/summary.csv, results/events.csv | Matched frame totals and per-run evidence. The ten configurations and eight family rows cover the screened one-second group. The short and review rows retain other clips. |
| subsets.py, results/families.csv, results/queue.csv | Candidate review queue. A common trial reached three matching frames by 500 ms in both versions. Each queue row is an event. Individual clips can have multiple events or profiles. The column names ending in 15 or 16 distinguish builds. |
| results/changed.csv, results/losses.csv | Every changed status stream after 500 ms and the intervals where old on-guide readings were lost. Lost runs can start before 500 ms. Signal checks in losses.csv use only their portion after 500 ms. |
| motion.py, results/open*.csv | New endpoint scores recomputed from the archived v0.0.16 duet frames. The per-trial end_mae_c column reports median absolute error in cents on voiced frames. |
| trace.py, mechanism.py, reject.py | Trace the C♯3 slot, spectral onset signals, candidate vetoes and final tracker observation. Each instrumented build checks its published output against the corresponding unmodified driver. |
| results/meta_049_3*.csv, results/15-*.csv, results/16-*.csv, results/reject-*.csv | Scratch traces. A single decision can involve several hypotheses and spectra. State rows retain the final call after any preview. The attack bin column describes the primary spectrum. Slot 42 maps to MIDI 49. |
| probes.py, narrow.py, results/probes.csv, results/narrow.csv | Reproduce one isolated change at a time on 3 clips, 9 alignments and 2 profiles. All PCM hashes match the archived offset file. |
| guardrails.py, results/*-controls.csv, results/*-changes.csv | The v016 daily score and balanced rapid transitions, repeated on diagnostic builds. A change file is created only for observed differences. Daily change strings show status, correct, missing, wrong, first correct time and longest correct run. |
| followup.py, results/transfer*.csv | Exploratory replays on 48 kHz direct trials selected from the v016 review queue. This is a targeted set selected by outcome. |
| stage.py, results/stages.csv, results/stage-summary.csv | First blank by processing stage for all 300 screened v016 events, checked against unmodified output. gap_blocked counts a matching candidate with an active tail flag and a −1.60 observation. Additional vetoes may contribute. |
| results/edges.csv, results/paired-changes.csv | Source support at both edges of the interrupted span, and the paired membership changes with late strings. |
| results/robustness.csv, audit.py | Sensitivity to source-evidence cutoffs, with one vote per clip. Integrity checks for the main tables. |

## Definitions and limits

- A plus marks a measured frequency within 50 cents of the nominal label. A dash is unvoiced. Lowercase d and u mark octave deviations within 100 cents of a single octave. Uppercase D and U apply the same tolerance to two octaves. Other off-guide readings are x. This is a coarse note score, unsuitable for scoring a fine turn. Separate evaluation on measured acoustic lines is specified in the plan.
- Late intervals use the half-open window [500, 1000) ms relative to catalog onset. Each full trial contributes 21 hops. Longer residual audio is retained separately. An event is a maximal run of at least three blanks or at least three off-guide readings following an earlier three-frame lock. Mixed off-guide pitches do not establish a sustained false target. Events labelled return have three correct frames immediately after the gap. End means no further analysis hop in the file. Mixed covers the other outcomes.
- For the strict blank queue require an early lock, three immediately preceding correct hops, at least three blank hops in the late window, and an independently screened source interval. Blanks can begin before 500 ms. Counts of clips in event categories can overlap. The comparison on common trials avoids credit or penalty from changes in initial acquisition. Never score missing samples after the clip ends.
- The signal test uses unattenuated source audio resampled to 48 kHz. Analyze at most 160 ms at the center of the interrupted output run, limited to the run and available data. Subtract the mean, estimate normalized correlation around a one-period lag within ±100 cents with a parabolic peak fit, then require a peak within 50 cents at correlation ≥0.80. The center must have at least nine periods for spectral corroboration, RMS ≥−60 dBFS and a drop of at least 6 dB from 100–350 ms, shortened before the event if needed. For exceptionally early events use the preceding post-onset segment. Only a center test is made. It cannot prove uninterrupted sound over the entire gap or separate every competing voice.
- The independent spectral test uses a Hann window with at least 8× zero padding. Search the first eight multiples for peaks within ±50 cents, at least −24 dB relative to the strongest spectral component and 12 dB above median sidebands 0.27–0.48 fundamental spacings away. Require the fundamental or two coprime orders. The summary column prefix confirmed marks this additional acoustic screen only. It never certifies a user-perceived detector error. A strict 6 dB difference selects falling levels and can include tremolo. Excluded low-SNR tails still matter.
- Direct uses original levels with the MIC analysis profile. Simulated mic applies −42 dB and the host 256-sample gain model. Strong means the Basic threshold of −68 dBFS. Pro Strong and Standard use −66 dBFS. These simulations cannot measure device hardware, actual UI latency or live strobe motion. No reviewed recording enters the primary score.

The three-window screen applies the same periodicity, level and spectral checks at both edges and the center. Only the center must show the 6 dB decline. Each check spans at most 160 ms. When the interval is shorter than 160 ms the three checks coincide. The disjoint subset requires a span of at least 480 ms. The robustness table varies one criterion at a time from the central queue. The new queue may lose membership when extra early correct readings split a gap without changing a single late output. Read paired-changes.csv before interpreting a lower count as an improvement.
