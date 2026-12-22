# MODEL 110 · MONO validation for v0.0.7

19 December 2026 · [Comparison browser](index.html) · [Engineering notes](../../docs/v007/RELEASE.md) · [Replay instructions](../../tests/release/README.md)

Each arrow runs from v0.0.6 to v0.0.7. All comparisons use the same source recordings, trial identities and scoring windows. The reference is the archived v0.0.6 run. The tested AppOnly ZIP has SHA-256 4bc98dc422b91610abc71ce2d66782c3c61f9f2a29da74ea3f6f97e71958465e. All 70 original app files matched its SHA-256 manifest. The new release was compiled from the companion Android sources. These measurements exercise native frames on a Linux host. Neither microphone capture nor Android display latency is included.

## Direct recordings

The input contains 3,247 distinct clips across eight practical families, 52 instrument groups and 71 instrument or articulation labels. The pre-existing screen excluded 56 review cases for the primary comparison. Both raw and screened counts are available. Multiple notes, velocities and takes come from the same sources. Some of these clips helped guide development, so this is a regression panel with no independent holdout. BiVib and the specific phone recording that prompted this work were unavailable.

A trial acquires a pitch when three consecutive frames in the first 500 ms are each within 50 cents of the labelled pitch. A wrong or octave event counts a single offending frame even when the trial later succeeds. Octave events include one or two octaves in either direction within 100 cents. A clean acquisition also has no wrong frame. Continuous tracking requires every published frame in 200–500 ms to have the correct pitch. The midpoint and onset delays are measured in elapsed audio time. Vibrato, inharmonicity and piano stretch can contribute to label errors.

| Screened, 3,191 per mode | Standard | Strong |
|---|---:|---:|
| Acquired | 2942 → 2983 | 2776 → 2889 |
| Percent acquired | 92.197 → 93.482 | 86.995 → 90.536 |
| No tracked pitch | 110 → 87 | 239 → 158 |
| Wrong pitch only | 106 → 91 | 127 → 107 |
| Any wrong frame | 523 → 467 | 441 → 399 |
| Any octave frame | 175 → 149 | 129 → 120 |
| Clean acquisition | 2540 → 2621 | 2472 → 2605 |
| Continuous at 200–500 ms | 2509 → 2632 | 2355 → 2554 |
| First correct frame p50, ms | 119.667 → 119.667 | 119.667 → 119.667 |
| First correct frame p95, ms | 262.667 → 238.833 | 286.5 → 238.833 |
| Acquired across all 3,247 | 2959 → 3001 | 2789 → 2906 |

The latency distribution includes any trial with a correct frame. The comparison below uses the intersection of acquisitions for latency changes. More recovered pitches can increase an unpaired percentile even if previously acquired notes start at the same speed.

| Paired change | Standard | Strong |
|---|---:|---:|
| Gained acquisitions | 47 | 121 |
| Lost acquisitions | 6 | 8 |
| New wrong events | 13 | 41 |
| Removed wrong events | 69 | 83 |
| New octave events | 7 | 18 |
| Removed octave events | 33 | 27 |
| Acquired in both | 2936 | 2768 |
| Median latency change, ms | 0.0 | 0.0 |
| Faster by at least 40 ms | 125 | 250 |
| Slower by at least 40 ms | 4 | 8 |

### Reading the tradeoffs

The main gain in Strong is fewer misses on short treble attacks, plucks and pitched percussion. Electric guitar rose from 87 to 108 of 112, while Standard held 112. The median first correct frame on the full panel stayed at 119.7 ms. The slower end of the distribution improved in both modes. These are onset timings and should be read separately from the same-note adjustment tests below.

Bowed strings lost four net acquisitions in Standard and two in Strong. Both modes lost one organ trial. The 14 lost mode-specific acquisitions cover 11 recordings. Search for `orch_organloud_081_loud_5ac10b` or `orch_violaenspizz_048_v2_429885` in the comparison browser. The overall octave count fell, but the combined Piano family gained one octave flag in each mode. The two quieter G♯7 layers remain unreliable in Strong. A single correct frame on pp and silence on mp do not qualify as stable detection.

## Register and instrument breakdown

| Band | N | Standard acquired | Strong acquired | Standard octave | Strong octave |
|---|---:|---:|---:|---:|---:|
| A0-B1 | 171 | 163 → 163 | 160 → 160 | 4 → 4 | 3 → 3 |
| C2-B5 | 2520 | 2345 → 2368 | 2215 → 2288 | 157 → 132 | 110 → 101 |
| C6-B6 | 334 | 315 → 317 | 296 → 308 | 11 → 10 | 13 → 13 |
| C7-C8 | 166 | 119 → 135 | 105 → 133 | 3 → 3 | 3 → 3 |

| Family | N | Standard acquired | Strong acquired | Standard octave | Strong octave |
|---|---:|---:|---:|---:|---:|
| Bowed | 494 | 470 → 466 | 458 → 456 | 54 → 49 | 30 → 31 |
| Brass | 434 | 428 → 429 | 415 → 417 | 22 → 17 | 11 → 9 |
| Free reed | 61 | 59 → 60 | 58 → 60 | 2 → 1 | 2 → 1 |
| Organ | 69 | 59 → 58 | 58 → 57 | 19 → 19 | 17 → 17 |
| Piano | 562 | 515 → 531 | 503 → 529 | 1 → 2 | 2 → 3 |
| Pitched percussion | 351 | 260 → 279 | 202 → 241 | 15 → 12 | 15 → 16 |
| Plucked | 484 | 432 → 434 | 370 → 409 | 19 → 22 | 21 → 19 |
| Woodwind | 736 | 719 → 726 | 712 → 720 | 43 → 27 | 31 → 24 |

The same clips appear once by family and once by register. [Detailed changes](native-changes.csv) preserve the counts for every label. The [catalogue](range/catalog.csv) includes source and screening flags. See the [raw trial list](range/native/trials.csv) and [all individual changes](range/changes.csv) for event-level inspection.

## G♯ focus and the lower-note handoff

| MetaPiano · four levels | Standard acquired | Strong acquired | Standard octave | Strong octave |
|---|---:|---:|---:|---:|
| G♯6 | 4 → 4 | 4 → 4 | 0 → 0 | 0 → 0 |
| G♯7 | 1 → 4 | 0 → 2 | 0 → 0 | 0 → 0 |

G♯6 and G♯7 are different octaves. A♭7 is enharmonic with G♯7. Each group contains pp, mp, mf and ff. The separate [handoff test](real/handoff.csv) mixes a real G♯5 with each new upper note. A genuine residual can keep a previous pitch alive in MONO. This is a stricter test than a fresh strike.

| Prior G♯5 · eight upper notes | Standard acquired | Strong acquired | Standard octave | Strong octave |
|---|---:|---:|---:|---:|
| None | 6 → 7 | 4 → 7 | 0 → 0 | 0 → 0 |
| Cut off | 7 → 7 | 7 → 7 | 8 → 8 | 8 → 8 |
| −24 dB residual | 7 → 7 | 7 → 7 | 8 → 8 | 8 → 8 |
| −12 dB residual | 3 → 3 | 2 → 2 | 8 → 8 | 8 → 8 |

For a −12 dB residual the old and new releases acquire only three of eight in Standard and two in Strong. An octave flag includes a carried G♯5 in the first few frames. A recent string or felt-piano note can still dominate. The handoff test has a different lead-in from the direct panel, so the fresh counts can also differ.

The [alignment run](real/alignment.csv) shifts the start of each clip by 0 to 21 ms in 3 ms steps relative to native frame boundaries. The four G♯6 and four G♯7 layers are each reused eight times per rate and mode. G♯6 remains at 32/32 in every cell. G♯7 shows much higher sensitivity to rate and onset alignment. One Standard octave case remains at 48 kHz.

| G♯7 · 32 per cell | Standard acquired | Strong acquired | Standard octave | Strong octave |
|---|---:|---:|---:|---:|
| 44100 | 21 → 32 | 7 → 32 | 0 → 0 | 1 → 0 |
| 48000 | 15 → 28 | 0 → 17 | 1 → 1 | 0 → 0 |

## Reference, detuning and interference

The 79-clip panel uses 13 reference settings from A4 = 390 to 490 Hz, and 39 offsets including zero and ±200 cents. Changing the reference transposes the audio and target together. Separate detuning tests move only the audio. Polyphase resampling also changes duration and timbre. Randomized and overlapping cases are listed separately. These are repeated probes of selected recordings. They cannot be pooled with the unshifted corpus as independent samples.

| Condition | N | Standard acquired | Strong acquired | Standard octave | Strong octave |
|---|---:|---:|---:|---:|---:|
| all | 5252 | 4346 → 4602 | 3908 → 4326 | 402 → 367 | 368 → 372 |
| detune | 3002 | 2533 → 2717 | 2236 → 2522 | 239 → 217 | 218 → 223 |
| locked | 474 | 308 → 313 | 311 → 320 | 26 → 26 | 26 → 25 |
| random | 384 | 331 → 333 | 305 → 313 | 28 → 24 | 21 → 20 |
| rate | 237 | 206 → 213 | 179 → 202 | 13 → 12 | 15 → 12 |
| reference | 1027 | 859 → 916 | 763 → 854 | 75 → 69 | 68 → 74 |
| tail | 128 | 109 → 110 | 114 → 115 | 21 → 19 | 20 → 18 |

| A4, 48 kHz · 79 clips | Standard acquired | Strong acquired |
|---|---:|---:|
| 390 | 64 → 71 | 58 → 66 |
| 440 | 67 → 72 | 59 → 65 |
| 490 | 68 → 68 | 60 → 65 |

Strong acquired 418 additional transformed trials with no lost acquisitions on this particular panel. Its octave count still rose from 368 to 372. There were 22 new and 18 cleared flags. Nineteen new flags come from transformed versions of one VSCO2 glockenspiel C6, `orch_glockenspiel_084_single_635f89`. These are repeated measurements of the same vulnerability. At −20 cents the tracker produced ten consecutive lower-octave frames. At the original level and pitch the new lower-octave error disappears when the treble changes are removed, although the earlier build also fails to acquire a stable note. Use the C6 glockenspiel shortcut to inspect the 39 offsets. Playback uses the original clip. The strips show the processed inputs.

See [transformed trial shifts](probes-changes.csv) and [within-version contrasts](range/paired.csv). The following independent controls use known harmonic frequencies, including boundary ties. Acquisition measures physical pitch. Exact target measures the entire late window on the correct target. At exact semitone ties the label can depend on rounding and hysteresis.

| 255 controls per cell | Acquired | Continuous | Exact target | Target flips | Median absolute cents |
|---|---:|---:|---:|---:|---:|
| Standard auto | 255 → 255 | 255 → 255 | 243 → 243 | 2 → 2 | 0.1109 → 0.1109 |
| Standard locked | 254 → 255 | 253 → 255 | 253 → 255 | 0 → 0 | 0.1387 → 0.1411 |
| Strong auto | 255 → 255 | 252 → 255 | 245 → 245 | 0 → 0 | 0.1112 → 0.1181 |
| Strong locked | 254 → 255 | 254 → 255 | 254 → 255 | 0 → 0 | 0.1364 → 0.1337 |

## Earlier microphone simulation

The 657 original recordings are also in the expanded panel. This run includes both rates and the original fixed attenuation and pre-gain simulation. Its own 19-case screen leaves 638 recordings per cell. The simulation does not model the physical transfer function, AGC or room acoustics of any particular phone.

| Setting | Acquired | No output | Any wrong | Any octave |
|---|---:|---:|---:|---:|
| direct 44100 standard | 600 → 609 | 26 → 16 | 25 → 25 | 9 → 11 |
| direct 44100 strong | 591 → 609 | 40 → 18 | 22 → 24 | 5 → 7 |
| direct 48000 standard | 591 → 607 | 34 → 19 | 21 → 21 | 3 → 4 |
| direct 48000 strong | 578 → 604 | 54 → 24 | 18 → 19 | 3 → 5 |
| mic 44100 standard | 567 → 568 | 60 → 58 | 24 → 23 | 6 → 8 |
| mic 44100 strong | 542 → 562 | 92 → 64 | 21 → 20 | 4 → 5 |
| mic 48000 standard | 558 → 568 | 72 → 62 | 20 → 22 | 3 → 5 |
| mic 48000 strong | 532 → 560 | 102 → 72 | 18 → 19 | 3 → 3 |

This smaller panel shows more octave events in seven of eight cells despite better acquisition. Do not generalize the larger panel’s octave improvement to all instruments or both sample rates.

### Decay after the initial strike

Only clips with one second of recorded material after onset enter this additional window at 500–1,000 ms. All paired frame times matched. A short sound may already have ended, so a missing frame alone is inconclusive. The [late-frame counts](real/decay.csv) also include fully correct windows and octave frame counts.

| Setting | N | All correct | Any wrong | Any octave |
|---|---:|---:|---:|---:|
| direct 44100 standard | 627 | 559 → 563 | 7 → 8 | 1 → 2 |
| direct 44100 strong | 627 | 555 → 561 | 6 → 7 | 1 → 2 |
| direct 48000 standard | 627 | 556 → 563 | 5 → 5 | 0 → 0 |
| direct 48000 strong | 627 | 556 → 563 | 3 → 3 | 0 → 0 |
| mic 44100 standard | 627 | 492 → 495 | 7 → 8 | 1 → 2 |
| mic 44100 strong | 627 | 493 → 494 | 7 → 7 | 1 → 2 |
| mic 48000 standard | 627 | 491 → 499 | 4 → 4 | 0 → 0 |
| mic 48000 strong | 627 | 493 → 500 | 3 → 3 | 0 → 0 |

A single Iowa bowed violin, `iowa_violin_arco_ff_sulg_ab3`, accounts for the additional late octave events at 44.1 kHz in all four mode and level combinations. In the 48 kHz direct panel there were no late octave events in either release.

## C0 and C8 guards

The original [edge signal generator](../../tests/edges/edge.cpp) supplies 1,432 deterministic cases per release across 44.1 and 48 kHz. Where valid, acquisition requires three consecutive correct frames. For noise, out-of-range and paired tones the table reports events that should be absent. Categories overlap.

| Within 500 ms unless stated | N | v0.0.6 | v0.0.7 |
|---|---:|---:|---:|
| Below 16 Hz with harmonics | 104 | 12 | 104 |
| Below 16 Hz with sine only | 52 | 0 | 0 |
| C8 above 4,800 Hz within margin | 16 | 0 | 16 |
| Explicitly locked cases | 136 | 88 | 136 |
| D0 through B7 | 376 | 371 | 371 |
| C0 −52 or −55 cents | 48 | 20 | 46 |
| Same C0 within 1.2 s | 48 | 20 | 48 |
| Same C0 assigned a wrong target | 48 | 14 | 0 |
| Any pitch below C0 margin | 48 | 16 | 0 |
| Any pitch above C8 margin | 40 | 0 | 0 |
| Ambient pitch | 64 | 0 | 0 |
| False common divisor | 80 | 0 | 0 |

The test below 16 Hz includes spectra with the first two partials removed. Old estimates just inside the old range could meet the 50-cent tolerance. A very low sine with no upper partials is still a limitation of the MIC path. The [live A4 test](live-reference.csv) keeps an endpoint tone sounding, moves A4 between the two extremes, then restores it. All eight cases reacquired the original note with no output during the out-of-range interval. These are software inputs and cannot establish the acoustic low-frequency limit of a handset.

## Tuning response, dropouts and beat minima

The main 48 kHz, 440 Hz panel has 120 trials per mode and 13,800 scored frames per mode after 600 ms. The extra 48 rate and reference trials are separate. A fine turn travels from −2 to +2 cents in 1.2 seconds. Delay is the signed time from the known midpoint to the first correct frame across it. Each fine scene has five keys. A settled trial reaches the target within half a cent for three frames. Timing includes analysis and filtering, with no allowance for Android buffering or rendering.

| Motion panel | Standard | Strong |
|---|---:|---:|
| Continuous trials | 110 → 116 | 112 → 119 |
| Missing frames | 196 → 53 | 174 → 12 |
| Wrong frames | 1 → 0 | 0 → 0 |
| Settled, 100 moving trials | 95 → 95 | 95 → 95 |
| Median settling, ms | 107.1667 → 88.5 | 112.3333 → 88.5 |
| Clear fine turn, ms | 238 → 118.8333 | 238 → 118.8333 |
| Fading fine turn, ms | 238 → 95 | 238 → 95 |
| Amplitude trough turn, ms | 333.3333 → 261.8333 | 357.1667 → 285.6667 |
| Beating strings turn, ms | 285.6667 → 214.1667 | 285.6667 → 214.1667 |
| Stationary modulated peak, cents | 1.022 → 1.022 | 1.3869 → 1.3869 |
| Stationary string pair peak, cents | 2.8553 → 2.8553 | 2.8552 → 2.8552 |
| Median first-ring p95, rad | 0.0884 → 0.0884 | 0.0889 → 0.0877 |

In the separate 22 clean A4 turns, changing the reference, rate and onset timing produced 528 → 0 missing and 0 → 0 wrong frames after the turn. The 95% modulation and the ±0.47 Hz string pair are different physical tests. The string-pair midpoint is a diagnostic reference, and an individual string can be a plausible pitch. A phase residual requires a valid consecutive first-ring pair. It does not test visual animation or guarantee a valid pair at every frequency.

Fourteen recordings were time-warped in both directions in matched pairs at their original rates. Only common complete pairs enter the shift-error medians. This measures relative pitch motion and does not assume concert pitch in the unshifted file.

| 28 pairs per mode | Complete pairs | Shared | Median relative error, cents |
|---|---:|---:|---:|
| Standard | 24 → 26 | 24 | 0.218 → 0.218 |
| Strong | 23 → 24 | 23 | 0.227 → 0.227 |

See [motion changes](dynamic-changes.csv), [gap changes](gaps-changes.csv), [phase data](dynamics/phase.csv) and [recorded pairs](recorded-changes.csv).

## What contributed to gains and losses

The [removal experiment](attribution.csv) replays only screened inputs on which stable acquisition, a wrong event or an octave event changed. It retains the new range and reverts one group at a time. The table counts how often removing that group **reverses** the acquisition change. A reversed loss becomes a success. A reversed gain becomes a failure. The groups can interact and the columns need not sum to the total.

| Mode and acquisition change | Total | Long bank | Resonance and attack | Peak merge | Treble | Fine phase |
|---|---:|---:|---:|---:|---:|---:|
| Standard removed | 6 | 0 | 5 | 2 | 0 | 0 |
| Standard added | 47 | 0 | 16 | 8 | 20 | 0 |
| Strong removed | 8 | 0 | 3 | 2 | 4 | 0 |
| Strong added | 121 | 2 | 17 | 9 | 89 | 0 |

Removing the resonance and attack path recovered five of six Standard losses. Removing the treble changes lost 89 of 121 Strong gains while restoring four of eight Strong losses. The [event breakdown](attribution-summary.csv) covers wrong and octave events too. These are intentionally selected counterexamples. The full panel above is the basis for the release comparison.

## Host checks and the changed boundary requirement

All prior daily thresholds were retained. The 56 additional diagnostic cases are observations and never count toward passes. The original Gemini waveforms and thresholds remain available via the legacy option. Test 3 in the octave suite has two versions because the old one requires silence at A4 = 490 Hz, C8 +55 cents. This release specifically enables that input. The original test emitted 29 frames in v0.0.7, so it failed its old expectation. The updated test requires correct C8 targeting, at least 12 frames at +55 cents and zero tracked frames at +57 cents at both references. Measured offsets were +55.01 and +55.02 cents. All 19 optional field checks remain unscored because their private recordings were absent.

| Check | v0.0.6 | v0.0.7 |
|---|---:|---:|
| Daily MONO assertions | 259/259 | 259/259 |
| Treble transitions | 36/36 | 36/36 |
| New range, guide and POLY checks | 16/24 | 24/24 |
| Original Gemini functional checks | 249/249 | 248/249 |
| New boundary counterpart | outside old range | pass |
| Adapted Gemini functional checks | — | 249/249 |
| Private field checks skipped | 19 | 19 |

The 250th Gemini check times a synthetic workload using elapsed wall time. The [full parallel run](host/suites/results.json) passed 249/250 checks under the new specification. During concurrent audio replay, the bass and midrange workload used 12.80% of real time against a 12.50% cutoff. The [original frequency cutoff rerun](legacy-cutoff/results.json) is separate. The functional results above exclude this timing check. See [source hashes](app-files.sha256) and [the host archive digest](build.json).

## Serial timing comparison

The [original workload](timing/times.csv) was run in isolation on one Linux CPU. Run order was v0.0.6, v0.0.7, v0.0.7, v0.0.6. Each cell reports the mean of the two printed medians of three 10-second audio blocks. Lower values represent less time processing a block. Short-term CPU frequency changes and host contention affect the numbers.

| Time as percent of audio length | v0.0.6 | v0.0.7 | Cutoff |
|---|---:|---:|---:|
| Idle | 0.86% | 0.84% | < 2.5% |
| Bass and midrange | 10.97% | 10.72% | < 12.5% |
| Mixed | 11.24% | 11.13% | < 13.5% |
| Continuous treble | 14.22% | 12.30% | < 15.5% |

Individual sidecar suite passes including wall time were v0.0.6 2/2, v0.0.7 2/2. The raw logs retain all measurements, including failures. This benchmark cannot predict handset thermals, battery drain or real-time safety.

## Android verification

Both the regular and offline Gradle debug builds succeeded. The signed debug APK passed signature, ZIP alignment, resource and version checks. All three packaged ABIs exported the expected eight JNI symbols. A second NDK toolchain also compiled the native code. [Android results](android-build.json) include the tool versions and outstanding deprecation notices. The [history checks](history-checks.log) and [four Qt layouts](history-layout.json) cover the English and Korean About view and scrolling.

The deliverable contains Android source and a separate development kit. No release signing, minification, app installation, physical microphone, live Oboe path, Android WebView or display timing was tested. Recheck soft upright G♯7 notes, high strikes over G♯5 decay, very low partials, and the lost string and organ cases before treating the host gains as a device result.

