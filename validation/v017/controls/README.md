# Portable MONO regressions for v0.0.17

The [reference rerun](reference/identity.json) used core `d9722ce1`. It reproduced the archived v0.0.16 functional tables, PCM hashes and paired retention traces. The [candidate](identity.json) used `36760993`. Both are Linux builds of the same native source files used by the app. These checks exercise engine frames. They do not measure phone audio, displayed strobe motion or battery life. The full-bank decay and moving-pitch experiments are separate.

[Reproduction](../../../tests/release17/controls/README.md) · [Paired scores](metrics.csv) · [Latencies](latency.csv) · [Changed rows and data hashes](pairs.csv)

## Detection and transitions

| Endpoint | v0.0.16 | v0.0.17 |
|---|---:|---:|
| [Daily acceptance checks](host/host/trials.csv) | 259/259 | 259/259 |
| Weak high attacks within those checks | 200/200 | 200/200 |
| [Treble transitions](host/host/transitions.csv) | 36/36 | 36/36 |
| [Limits, POLY isolation and guide tones](host/host/limits.csv) | 24/24 | 24/24 |
| [Live reference changes](host/live-reference.csv) | 8/8 | 8/8 |
| [Target and range contracts](bounds/contracts-v017.csv.gz) | 8,282/8,282 | 8,282/8,282 |
| [Balanced 210 ms transitions](field/balanced/v017.csv) | 604/960 | 604/960 |
| [C7–C8 transitions](field/neighbors/v017.csv) | 856/1,062 | 856/1,062 |
| [Treble descents](field/descending/v017.csv) | 108/108 | 108/108 |

All 6,439 [daily frame rows](host/host/frames.csv) matched. In the 259 thresholded cases there were 568 unvoiced and 14 wrong frames, with no counted octave substitutions. The additional 56 diagnostic cases contributed 478 unvoiced and 304 wrong frames. These totals include attacks and decays. An unvoiced frame alone does not prove a lost audible pitch.

The balanced set uses 96 recorded clips from 16 voices. Reference and offset pairs were 403 Hz with +34.25 cents and 479 Hz with −46.75 cents. Each family contributes 120 transitions across Pro Standard, Pro Strong and Basic Strong. Acquisition requires three consecutive frames within 50 cents of the measured guide and no closer to the previous tone. A sustained other pitch requires three voiced frames outside both the guide and the previous note. It can occur in a trial that later acquires. The same recordings and modes are reused across rows, so these counts should not be interpreted as population estimates.

| Family | Acquired per 120, both versions | Sustained other | Of those, octave |
|---|---:|---:|---:|
| Bowed | 56 | 24 | 1 |
| Brass | 40 | 9 | 0 |
| Free reed | 94 | 0 | 0 |
| Organ | 68 | 16 | 0 |
| Piano | 94 | 8 | 0 |
| Pitched percussion | 108 | 6 | 0 |
| Plucked | 76 | 5 | 0 |
| Woodwind | 68 | 8 | 0 |

The balanced trials kept all 204, 200 and 200 hits in profile order. Median time to the third correct frame was 166.2, 167.2 and 167.2 ms. The C7–C8 sequence at A4 of 390, 440 and 490 Hz kept 291, 283 and 282 hits. The corresponding medians stayed at 119.5, 122.7 and 122.7 ms. Upper sequences still had 40 sustained other pitches, with zero sustained octave substitutions and 24 returns to the previous note after three correct frames. All scored track strings in both transition panels matched.

## Octave, overlap and register

The [synthetic panel](field/synthetic/v017.csv) acquired all 24 independent upper attacks and showed no false octave in 72 controls in either build. The [phase panel](field/phase/v017.csv) produced a stable upper for all 159 intended upper attacks and none of 20 lower preferences. One ambiguous case was left unscored. The [matched-energy panel](field/energy/v017.csv) acquired all 36 upper attacks but still substituted the upper in 22 of 36 lower preferences.

| Bass panel | Trials | v0.0.16 hit / suspect | v0.0.17 hit / suspect |
|---|---:|---:|---:|
| [Guard counterexamples](bounds/guards-v017.csv) | 400 | 365 / 0 | 365 / 0 |
| [Synthetic partners and controls](bounds/partners-v017.csv) | 500 | 406 / 2 | 406 / 2 |
| [Recorded partners and low arrivals](bounds/recorded-v017.csv) | 252 | 176 / 9 | 176 / 9 |
| [Shifted versions of those recordings](bounds/shifted-v017.csv) | 252 | 155 / 7 | 155 / 7 |

All four result files match the previous release byte for byte. These panels overlap and should not be added. A hit requires three matching outputs within 500 ms. Suspect denotes three consecutive outputs at the hypothetical false low root when the fixture identifies one. Other misses may reflect the prior audible note. The 8,282 resolver cases above include 4,040 accepted candidates, 1,616 range rejections and 2,626 target rejections. They test the code path for a supplied candidate, independently of signal acquisition.

The [recorded octave pairs](field/pairs/v017.csv) retained 25 hits in 40 cases per suppression setting. The missed arrivals and matched-energy errors are still open problems.

## Fourth-partial handoffs

Each trial first establishes 4f, then tests a continuation, attack, mute or downward switch. Both versions established 4f before each of the 256 changes. The [paired counts](fourth/results.csv) require three consecutive matches between 300 and 700 ms after the change. Wrong runs require three voiced readings away from the intended pitch, so a trial may show both a match and a wrong run. Mute expects an unvoiced output.

A [development build](fourth-pilot.csv) kept more upper reattacks, but also produced five additional late 4f substitutions in trials with an ambiguous lower target. The release candidate requires evidence of declining power and additional upper harmonics before allowing this exception. The panel informed development, so it is a regression check on known cases.

| Scene, 32 trials each | v0.0.16 late matches | v0.0.17 late matches | v0.0.16 wrong runs | v0.0.17 wrong runs |
|---|---:|---:|---:|---:|
| Upper decay | 32 | 32 | 0 | 0 |
| Upper plus detuned neighbors | 32 | 32 | 0 | 0 |
| Upper struck again with detuned neighbors | 27 | 28 | 0 | 0 |
| Semitone ascent | 29 | 29 | 3 | 3 |
| Full lower spectrum | 32 | 32 | 0 | 0 |
| Lower with attenuated fundamental and 2f | 30 | 30 | 4 | 4 |
| Ambiguous 3f, 4f and 7f only | 3 | 3 | 23 | 23 |
| Mute | 32 | 32 | 0 | 0 |

The sole changed outcome was a rearticulated 158.8 Hz carrier, Standard at 44.1 kHz and A4 of 490 Hz. The new build recovered 17 previously unvoiced late frames. The five extra octave substitutions seen in the earlier pilot disappeared. The ambiguous scene has amplitudes 0.084, 1 and 0.071 at 3f, 4f and 7f. It still exposes a weakness when the label is mathematical f and 4f carries most of the power. This is a deliberately constructed signal. Its label need not match what every listener hears.

A [separate follow-up](fourth/rich/results.csv) changes frequencies, reference, phase, decay and spectral shape. It supplies a declining carrier with four higher harmonics. The 144 scored rows matched exactly. Both builds retained 4f in all 72 intended upper cases. Both also retained 4f in all 48 cases labeled f using exact weak or medium 3f and 7f lines. Even with additional low harmonics, the quieter handoff to f produced no stable f in 24 trials, with 407 of 408 late frames unvoiced. This is an unresolved weakness when a lower series emerges below a declining incumbent and shares several of its strongest harmonics. The original 32 full-spectrum attacks have a stronger onset and fewer shared harmonics. These two panels vary several parameters together, so neither establishes a unique cause.

## Note changes and retention

Among 1,028 paired trials, the [main panel](retention/tables/main_pairs.csv) changed four of 30,538 raw frames. All four were previously unvoiced and moved near the expected line. A felt upright gained one frame before the second note and a xylophone gained one after the 500 ms scoring window. Within that window, Strong gained one late correct frame each on pizzicato violin and bowed viola. Its 183 late blank frames during changes fell to 181. The additional 56 trials and 332 bass trials were unchanged. No acquisition or third-hit time changed.

| Panel | Standard hits in both builds | Strong hits in both builds |
|---|---:|---:|
| Main change | 184/232 | 181/232 |
| Main retain | 85/88 | 85/88 |
| [Supplemental change](retention/tables/extra_pairs.csv) | 22/28 | 22/28 |
| [Bass, mic](retention/tables/v017-bass.csv) | 59/122 | 55/122 |
| Bass, pickup | 32/44 | 32/44 |

## Extreme bass and boundary audio

The [acoustic replay](acoustic/v017.csv) reproduced each output stream hash in 2,280 trials. Ten recorded sources were transposed into C0 through G♯0. Treatments include missing partials and strong low-frequency attenuation. Synthetic C0 and C8 probes add deliberately out-of-range tones and different target routes. The 510 unique waveforms form 570 waveform and route combinations under four profiles. Some intentionally silent decisions are expected. These counts describe a stress panel and should not be quoted as ordinary detection rates.

| Panel | Trials | Hit by 500 ms | Hit by 1 s | Sustained off-guide | Of those, octave | Entirely blank |
|---|---:|---:|---:|---:|---:|---:|
| Playback rate changed | 1,560 | 737 | 991 | 378 | 71 | 301 |
| Duration preserved | 120 | 46 | 65 | 37 | 3 | 29 |
| Boundary tones | 600 | 500 | 503 | 2 | 1 | 95 |

The table applies to both builds. A hit requires three consecutive estimates within 50 cents of the rendered reference. A sustained off-guide result needs three voiced frames outside the reference band. Different runs in one trial can satisfy both conditions.

## Legacy motion and beat valleys

The [288 synthetic trials](host/dynamics/trials.csv) all acquired in both versions. From 600 ms onward both builds had 65 unvoiced and zero wrong frames out of 33,120 at a 50-cent threshold. For stationary pitches all 576 beat-valley frames stayed voiced, with four over one cent in each build. All 224 moving trials crossed the midpoint and 214 settled under the legacy rule. Median midpoint delay was 79.8 ms, unchanged. The [56 comparisons on recorded material](host/dynamics/recorded.csv) kept 51 midpoint crossings, with the same 91.7 ms median.

Eight of 40,608 [raw synthetic frames](host/dynamics/frames.csv.gz) changed. All eight came from the slow G♯7 string ramp at 48 kHz, A4 of 440 Hz, in both suppression modes between 1,740 and 1,812 ms. None was in a labeled beat valley. For each mode two estimates moved closer to the guide and two moved farther away. At 1,740 ms the absolute error fell from 4.41 to 1.38 cents. At 1,788 ms it rose from 1.32 to 2.75 cents. The peak over the scored trial fell from 4.41 to 4.33 cents. The [phase](host/dynamics/phase.csv), [gap](host/dynamics/gaps.csv) and grouped motion tables did not change.

## Ambient sound and low sample rates

The [synthetic background replay](ambient/summary.csv) showed zero voiced frames over 2,324 background-only hops per version. In both versions the four profiles acquired 76 of 84 tones in mixed backgrounds. The separate descending transition still worked on pickup alone. The [96 low-rate sweeps](host/low-rates.csv) reproduced every stream hash. The existing high-frequency ceiling issue remains, with 76 estimates over 41% of the sample rate on 13 sweeps at 8 to 11.025 kHz.

## Historical suites and host timing

On the [first run](host/host/suites/results.json), 249 functional checks passed. Nineteen optional field-fixture checks were skipped. The [48 kHz budget](host/host/suites/logs/test_v005_treble_sidecar_48k.txt) failed on elapsed time while other tests were running. This left 19 of 20 suites passing. Idle, bass and midrange, mixed, and continuous treble took 2.19%, 21.56%, 22.80% and 26.06% of audio time. The limits were 2.50%, 12.50%, 13.50% and 15.50%. The original result remains in the archive. The [standalone repeat](host/repeat/README.md) after the audio jobs finished passed all five active checks. The same release archive and unmodified test measured 0.68%, 9.11%, 8.59% and 10.56% respectively. All non-timing verdicts matched the first execution.

An independent [paired probe](timing/median.csv) timed both thread execution and elapsed duration on the same synthesized workloads. The table gives median thread time as a percentage of audio duration. Forward ran v0.0.16 first and reverse ran v0.0.17 first. Each entry takes the median of three [measured runs](timing/raw.csv).

| Workload | v0.0.16 forward / reverse | v0.0.17 forward / reverse |
|---|---:|---:|
| Idle | 0.77 / 1.02 | 0.93 / 0.98 |
| Bass and midrange | 10.62 / 11.62 | 9.49 / 11.01 |
| Mixed | 12.05 / 11.16 | 11.46 / 11.86 |
| Continuous treble | 11.93 / 12.47 | 11.97 / 13.67 |

The thread medians stayed below the numerical limits in both orders. Elapsed time includes scheduling delays and exceeded the limits in both versions under load. This comparison does not settle Android callback timing or performance on a physical phone.

## Reading the archived data

The [row-by-row differences](changes.csv) include the four changed retention frames, the few altered motion estimates and the changed fourth-partial outcome. In [metrics.csv](metrics.csv), additions and removals are counted separately. An addition to an error metric is a regression. In [latency.csv](latency.csv), medians use only trials that reached the same endpoint in both builds. Gained and lost endpoints are listed separately. No shared endpoint moved in this set of controls.
