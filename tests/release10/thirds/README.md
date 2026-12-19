# MONO third-partial selection and upper-note handoff

This 144-condition deterministic development panel supplements the earlier 128 second/fourth-partial checks. Its design was informed by the 351–363 Hz region in the seventh phone recording. The sounds here are synthesized and all labels follow the generator. No phone audio is needed.

## Run

Use Python 3.11+ with NumPy and the host `play` built against each complete native source tree using `tests/real/play.cpp`. Run from the Dev kit root, with the two variables below pointing to the corresponding executables.

```sh
suite=tests/release10/thirds/thirds.py
python3 "$suite" --play "$PLAY009" --out rerun/009
python3 "$suite" --play "$PLAY010" --out rerun/010 --baseline rerun/009/trials.csv
```

Use `--jobs 1` for serial replay. For comparison with the saved baseline, use `validation/v010/thirds/009/trials.csv` as the baseline argument. PCM digests are checked in paired runs. Minor math library or generator differences may change the synthesized bytes. In that event regenerate **both** runs in the same environment and report the new identities. Never replace the saved baseline with a different build.

## Frozen matrix

Each of 289, 297, 351, 362, 379 and 388 Hz is run at 44.1 and 48 kHz in Standard and Strong. The third partial therefore spans both sides of the 880 Hz and 1,150 Hz regions. Every trial has a fresh automatic chromatic MONO engine, A4 at 440 Hz and the host MIC simulation. The initial note begins 470 ms before the event and the event is 620 ms into the file. The synthetic string has slightly stretched partials. The six scenes share the same event clock.

| Scene | Source after the event | Desired output |
|---|---|---|
| swell | The third partial grows on a sounding string | Original root |
| bend | The third partial dominates while all partials rise by 63 cents over 230 ms | Moving root |
| gap | The same pitch restarts after 185 ms with only residual noise and resonances in the gap | Original root |
| pluck | The gap case with a faster decay | Original root |
| upper | A separate high attack over a decaying lower string | New upper note |
| upper_gap | The same high attack after the gap | New upper note |

Except for the cleaner swell, the probes mix seeded noise with fixed resonances at 141.4, 274.7 and 1,632.8 Hz. The independent upper note starts at 3.018 times the original frequency and has its own phase, second and third partials. The target on an overlap is the newly attacked note. A persisting earlier pitch can be acoustically real, so a mismatch on an upper attack is a delayed or missed handoff, not necessarily a spurious frequency. These deliberately difficult probes estimate neither normal-play error rates nor sub-cent tuning accuracy. The independent upper controls do not cover every high instrument or the entire C6–C8 range.

## Interpretation

- `prior` covers 300 to 220 ms before the event. `primed` means three consecutive correct prior observations. All cases remain in the denominator regardless of prior results.
- `track` starts at the event and runs for 420 ms, or 235 ms for the fast pluck. `late` begins 140 ms after the event. All windows are half-open. Scores use the input sample counter at each published frame. An old detection still present at the event can give an immediate hit on a swell, so late measures matter.
- `L` is within 50 cents of the instantaneous root and `H` is within 50 cents of its third harmonic, or of the new upper fundamental for the upper attacks. `X` is any other voiced output. A dash is an untracked frame. Under these broad tolerances, the stretched third is near 3f. A fast bend is scored at the frame time without compensating for latency.
- `hit` and `late_hit` require three consecutive expected observations in the respective window. `first_ms` is the start of the first qualifying run, omitted on misses. The median only uses successful trials. `held_high` means a run of three H observations. It indicates a failure on same-string trials and a success on upper attacks. `held_wrong` counts a run of three identical wrong **classes**. Three X values need not share an exact frequency.
- `silent` counts completely untracked trials. Missing frames and off-target voiced frames are separate, mutually exclusive categories. The first six summary rows are totals and mode splits. The six scene rows partition those same trials.
- `changes.csv` and `paired.csv` compare the candidate with the baseline. A delta is candidate minus baseline. Inspect individual lost successes, regressions in time to the first correct run, changed handoffs, correct-to-missing and wrong-to-missing frames. A lower frequency error count obtained by suppressing sound does not establish a better detector. `changed` compares the full host stdout, including observations outside the scoring windows. Paired rows check the PCM hashes and matching window lengths and rely on unchanged host sample cadence.

## Independent challenge

Reserve `holdout.py` for the final candidate. Its four source regions, two sample rates and two suppression settings cover six new scenes each, yielding 96 trials. Neither the waveforms nor the post-event generator are shared with the first panel. Source pitch, stiffness, partial phases, articulation, envelope, level and interfering resonances vary. Modes use identical PCM, but each rate draws distinct source parameters. The same rate and pitch slot have matching pre-event sources, with the intended gap when required. The upper attacks use independently started oscillators.

- `restrike` brightens an already ringing lower string. `recover` returns after a noisy gap with a comparatively weak first partial. `thin` drops by 79 cents and rises by 32 cents with a dominant third.
- `upper_shared` gives a new source the lower string's exact stretched third frequency. Its other partials do not coincide with the old series. `upper_sparse` uses a separated fundamental plus either a very faint second partial or no other partial, over a decaying lower tone. `upper_short` is a rapidly decaying independent upper strike after a gap.
- The desired identity on the high attacks follows the generator's new strike. As in the development set, perceptual separation is not guaranteed, especially at the shared line. Both sounding sources can be present. Use the results to assess the cost of an upper handoff and report any losses.
- The same window definitions apply except that the short high attack is scored for 280 ms. The H class on an upper attack uses its generated frequency. The lower reference follows the instantaneous pitch during the reversal. All summary and pairing logic is shared with the development panel.

```sh
sealed=tests/release10/thirds/holdout.py
python3 "$sealed" --play "$PLAY009" --out rerun/holdout009
python3 "$sealed" --play "$PLAY010" --out rerun/holdout010 --baseline rerun/holdout009/trials.csv
```
