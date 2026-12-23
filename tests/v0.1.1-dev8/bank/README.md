# Full instrument comparison with dev7

## Requirements and commands

Use the RealAudio bank with catalog.csv, sources.csv and the clips directory. The runner prepares legacy range metadata inside scratch as needed. The Linux playback harness needs the same compiler and numeric libraries as the [earlier bank reproduction](../../v0.1.1-dev7/bank/README.md). FFmpeg with Rubber Band prepares the acoustic inputs. Keep Python assertions enabled. Commands run from the root of the unpacked developer kit.

~~~bash
export APP7=/absolute/dev7/InstrumentTuner110_Android
export APP8=/absolute/dev8/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev8/bank/run.sh
~~~

For staged execution with the same environment, run the following commands in a new scratch directory.

~~~bash
t=tests/v0.1.1-dev8/bank/run.sh
bash "$t" prepare build restore mutes7
bash "$t" main controls range tails score levels
bash "$t" mutes8 assess
~~~

Results land in `$SCRATCH/next/compact`. Keep the dev7 inputs and candidate scratch paths separate. Each build needs its own clean output directory. The optional `spot` stage checks only the 20 changed streams found in dev7. It does not determine the subset of inputs in the full run.

## What runs

1. The preparation step verifies 12,988 raw PCM buffers against 3,247 hash-checked source excerpts. The range and acoustic panels use their original transformation plans and verify input digests. In an incremental run the verified rendered input buffers can be reused. Only baseline results may be reused.
2. The dev7 reconstruction uses the original tables and sequentially applies the archived changes through dev7. Four late upper-harmonic traces are regenerated from the original dev7 core. The reference pass checks the core and 25 decoded table digests against the previous release.
3. The candidate passes all 69,390 bank starts through the native driver. The control jobs add 24,693 trials. Scoring may follow playback as completed batches are published. Wait for the tail drivers and ordinary starts to finish before running levels. The default serial order avoids coordination between workers.
4. The assessment verifies each candidate stream hash against captured bytes. All changed streams are replayed with both binaries and four harmonic channels. Labels and lock timing are compared per start. The guide measurements use the same source ticks on both sides. The separate 46 return positions reuse the same sample numbers as the prior panel.
5. The new muted trumpet study replays all 16 straight-muted trumpet excerpts on the direct route at 44.1 and 48 kHz with nine offsets and three profiles. One hop is 1,050 or 1,144 samples respectively. Offset j is round(j × hop / 9) for j from zero through eight. The pilot panel was selected because the previous study found isolated corrections. Some starts overlap with the main bank.

The muted trumpet diagnostic uses triples of tracked readings with the same target. The center must be at least 80 ms and less than 1,100 ms from onset. Its excursion is the cent distance beyond the range of its two neighbors, or zero when inside. This metric measures one-reading instability and does not determine physical pitch. Check both the original five flagged readings and all triples involving a changed reading. Each row of muted-changes.csv can include a different neighbor while the center stays fixed.

For each revised center, muted-partials.csv contrasts the local output with an offline estimate from upper orders two through five. The existing short-window estimator finds a peak for each order and checks its agreement between 36 and 60 ms frames. Divide each by its order. Require at least three estimates within three cents of their median and use the median of that cluster. Calculations refer to the original 48 kHz source at the callback time and again 1.5 hops earlier. These estimates may disagree with the weak root. They help identify a cost in pitch following even when one-reading stability improves. No future sample enters the live app.

All host measurements precede UI timing. The profile named strong in the bank harness is Basic. The prostrong profile is Pro Strong. The direct route bypasses simulated microphone pre-gain.

## Adjacent changes on all instruments

The bank assessment checks the surrounding steps on every stream with a changed output digest. Each step involving at least one edited sample is counted once. Each triple containing an edit is counted once, including a center that did not itself change. Missing readings and target switches interrupt the comparison. A step is the absolute cent change between neighbors. The excursion uses the definition above. These measurements cover the complete output streams, including late tails outside ordinary reference ticks. Added and avoided crossings of one, three and five cents are reported separately. A large adjacent step can be a real acoustic change. These metrics complement the guide measurements.

The companion stability.csv includes every supported adjacent step and triple across the bank. A tracked target must stay unchanged. This table starts from the fresh dev8 output and reverses the frequency edits from the dev8 and dev7 comparisons. Each reversal has to recover the exact stream digest of both builds. The dev6 values provide a third reference for changes inherited from dev7. Net differences between dev8 and dev7 have to agree with the threshold crossings in neighbor-summary.csv for every affected group.

stability-deltas.csv resolves all threshold changes by native callback. Steps end at the given sample and excursions center on it. A single crossing can appear at several thresholds. The dev7_change and dev8_change fields are relative to the immediately preceding build. A value of +1 means the threshold was newly exceeded and −1 means it was crossed in the other direction. The net field compares dev8 directly with dev6.
