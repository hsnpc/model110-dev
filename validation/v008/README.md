# MODEL 110 MONO · v0.0.8 validation

19 December 2026 · [Engineering record](../../docs/v008/RELEASE.md) · [Interactive comparison](index.html) · [Recording breakdown](range/README.md)

The arrows compare v0.0.7 with v0.0.8. All results below are Linux native replays. The main improvement is fewer sustained errors on pitched percussion, followed by gains on bowed and plucked strings. The results also show faster acquisition of short treble notes under some attack alignments. Ambiguous overlapping pitches and weak fundamentals remain open issues. No reference panel in this kit is an independent field estimate.

## Direct recordings

Each mode has 3,247 trials at 48 kHz and A4 = 440 Hz. The pre-existing 56 review exclusions leave 3,191 per mode across eight practical instrument families. [All paired counts](native-changes.csv) include both screens. [Individual outcomes](range/native/paired-runs.csv) retain every status string. The original screen and all 136,274 native frame times were preserved.

A trial acquires with three consecutive estimates within 50 cents of the label in the first 500 ms. A clean acquisition allows early missing frames and requires no wrong frame. A held error requires at least three adjacent wrong frames with the same positive native target. The late window spans 200–500 ms. Octave flags cover ±1 and ±2 octaves within 100 cents. No output means the engine never published a pitch in the whole window. The metrics can overlap. Stretch, tuning offsets and uncertain labels complicate single-frame interpretation.

| Screened metric | Standard | Strong |
|---|---:|---:|
| Acquired | 2,983 → 3,010 | 2,889 → 2,917 |
| Clean acquisitions | 2,621 → 2,685 | 2,605 → 2,658 |
| Completely untracked | 87 → 81 | 158 → 151 |
| Tracked but wrong only | 91 → 69 | 107 → 83 |
| Any wrong frame | 467 → 404 | 399 → 349 |
| Any octave error | 149 → 144 | 120 → 115 |
| Three consecutive errors | 249 → 199 | 202 → 157 |
| Held error | 245 → 194 | 199 → 154 |
| Late held error | 154 → 120 | 120 → 91 |
| Every late frame correct | 2,632 → 2,660 | 2,554 → 2,585 |
| Wrong frames of 67,011 | 2,400 → 1,852 | 1,946 → 1,463 |
| First correct p50, ms | 119.667 → 119.667 | 119.667 → 119.667 |
| First correct p95, ms | 238.833 → 215.000 | 238.833 → 238.833 |

- The new build acquired 27 extra Standard and 28 extra Strong inputs, with zero earlier acquisitions lost and no new silent cases. This count spans the two modes and can include the same recording twice. The raw panel also had zero lost acquisitions. Raw counts rose from 3,001 to 3,029 and 2,906 to 2,935.
- Of the previous held errors, 53 and 46 no longer met that condition. Of those, 27 and 25 became clean. None became completely untracked. Two Standard and one Strong trial newly crossed the held threshold. An existing upward error on C♯6 electric guitar lasted longer in both modes. A Standard bass recorder B3 error lasted four frames before recovery. A few balafon and đàn tranh cases gained short errors. Two Standard wind clips lost a late frame. No new direct octave event was introduced on the screened panel.
- The median paired first-hit change was zero in both modes. Of the common acquisitions, 171 Standard and 66 Strong trials gained at least 40 ms. None slowed by that much. The percentiles above use trials with any correct estimate.
- The [251-case short run](quick/summary.csv) protected all 168 prior gains and recovered eight of the 14 v0.0.6 acquisitions lost in v0.0.7. A loud A5 organ, a C3 viola pluck and some bowed ensemble samples still fail. The quick and diagnostic panels overlap the full set. Their results should never be added to the full-set totals.
- [Trace controls](../../tests/trace8/README.md) matched driver stdout byte for byte for all 22 inputs per release. Check [v0.0.7](trace7/checks.json) and [v0.0.8](trace8/checks.json). These files capture candidate selection and do not measure strobe display duration.

## Rates, pitch changes and context

The [probe panel](probes-changes.csv) contains 5,252 conditions per mode from a smaller set of recordings. This includes A4 variations, detuning, gain, time offsets and overlaps. A reference transposition changes the audio and grid together. An offset changes the audio relative to the grid. Resampling can change duration and tone color.

| Probe metric | Standard | Strong |
|---|---:|---:|
| Acquired | 4,602 → 4,687 | 4,326 → 4,421 |
| Acquisitions added / lost | 96 / 11 | 115 / 20 |
| Clean acquisitions | 3,988 → 4,149 | 3,762 → 3,920 |
| Completely untracked | 302 → 248 | 616 → 568 |
| Held errors | 678 → 559 | 570 → 452 |
| Any octave error | 367 → 320 | 372 → 313 |

Of 31 lost acquisitions, 30 came from transformations of a single C5 xylophone and one from D3 horn at −5 cents. All had wrong frames in v0.0.7 and all still produced pitch in v0.0.8. The C5 cases now fail to recover late. Five and six new octave events in the two modes deserve review despite the net reduction. One previously clean Strong case gained an error. E1 double bass can still rise to an octave briefly before finding the correct note. All 1,020 controlled harmonic trials acquired cleanly with continuous late tracking. See the [per-condition results](range/probes/paired-runs.csv) and [integrity report](range/integrity.json).

## Treble and residual piano notes

The [alignment comparison](diagnostics/summary.csv) varies four dynamics and eight onset offsets for each rate and mode. At 48 kHz G♯7 acquisitions rose from 28/32 and 17/32 to 32/32 in both. All 32 in each mode were clean. At 44.1 kHz all remained clean. At 48 kHz only 8 and 7 had every frame correct at 200–500 ms. The attacks decay quickly. The four recordings and repeated offsets cannot establish sustained phone performance. Across 39 transformations of the glockenspiel C6, Standard acquisition rose 21→38 and Strong 26→37. Initial errors still affected 17 and 7 respectively.

These [matched attacks](handoff/pairs.csv) use a lower G♯5 and a new G♯6 or G♯7. The 16 trials per target include four dynamic layers, two rates and two modes. The residual setting is the old-to-new RMS ratio over the first 200 ms. The controls remove the new recording entirely.

| Lower tone at onset | G♯6 acquired /16 | G♯7 acquired /16 | Correct throughout 200–500 ms /32 | Returned to G♯5 after acquiring /32 |
|---|---:|---:|---:|---:|
| Absent | 16 → 16 | 14 → 16 | 22 → 23 | 0 → 0 |
| Cut at onset | 16 → 16 | 14 → 16 | 27 → 29 | 0 → 0 |
| −24 dB | 16 → 16 | 14 → 16 | 16 → 20 | 11 → 9 |
| −18 dB | 8 → 15 | 14 → 16 | 9 → 18 | 9 → 11 |
| −12 dB | 1 → 16 | 10 → 14 | 4 → 10 | 6 → 18 |

No omitted upper note was reported in 160 controls in either version. At −12 dB, 25 of 32 mixtures acquired before 200 ms, up from five. A return requires a prior acquisition, and the old tone remains physically present. At this level 14 of 16 G♯6 cases subsequently returned to G♯5. The loud G♯7 sample can also briefly produce an intermediate octave. The main gain is identifying the new attack. The data cannot establish which tone should remain selected throughout the decay.

## Motion and regression checks

- [Host and motion counts](guard-summary.json) show 259/259 daily assertions, 36/36 transitions, 24/24 configuration checks and eight live reference changes passing. All 20 Gemini suites passed 250/250 executed checks under the guarded v0.0.7 C8 specification. One is a wall-clock check. The 19 missing private fixtures are skipped. The 56 daily diagnostic cases still have 304 wrong and 588 missing frames across the group. These observations have no pass threshold.
- The [1,432 paired boundary trials](edges/summary.csv) kept the preceding outcomes. The harmonic-supported panel below 16 Hz acquired 104/104. Pure sines in that same extreme register remained undetected in 52/52. All 16 in-range C8 cases above 4,800 Hz acquired. No shifted live reference produced an out-of-grid publication.
- All 288 motion trials, 108 phase summaries, 22 A4 alignment results and 56 recorded pitch changes retained their earlier measured metrics. The A4 post-turn gap checks had zero missing and wrong frames. Clear fine-turn median delay stayed at 118.8 ms in both modes. Delay during deep modulation was 261.8 and 285.7 ms. The two-string case remained at 214.2 ms. Stationary modulated-tone peak deviations remained 1.02 and 1.39 cents. The two-string midpoint peak stayed near 2.86 cents. These are audio-time observations. Strobe phase tests measure the native phase stream.
- In a separate 44.1 kHz Standard A4 sine check the first correct estimate moved from 104.8 to 81.0 ms, but the 600–1,400 ms peak error rose from 0.013 to 0.287 cents. Around 1,151 Hz, one attack check rose from roughly 0.10 to 1.14 cents while acquiring earlier. Both met their criteria. See [daily field changes](guard-changes.csv).
- In 128 additional [partial-growth tests](overtones008.csv) the 32 simulated independent attacks acquired. No false upper target occurred in the 96 same-note cases. Compare [the prior build](overtones007.csv). In [108 strike controls](strikes.csv), all 36 clicks stayed silent and 30 of 36 short strikes acquired, up from 29. All 36 synthetic dominant-ninth cases still missed the intended root and had some wrong output in both builds. No wrong run reached three frames in that group.

## Android and reproducibility

The [source and history checks](metadata/README.md) verified the 0.0.8 Gradle version, version badge, both localized entries, the seven older entries, scrolling, wrapper digest, JavaScript syntax and the portable C++17 shared-library link. The source ZIP holds 71 public files and the original private SDK settings. Its extracted public files passed the [manifest](app-files.sha256). An independent clean build of those extracted sources reproduced the core archive and both replay executables byte for byte. The [build record](build.json) compares source hashes with v0.0.6 for historical reasons. Its false source-match flag is expected.

The real corpus is the same expanded set used by the preceding release. No user phone recording of the affected upright or BiVib collection was available here. The old 657-recording panel and the altered pitch trials reuse some source audio. No bootstrap or confidence interval can turn those repetitions into independent instruments. The microphone profile and the attenuated-input simulations do not model a particular MEMS microphone. Device CPU use, heat, audio buffering, Oboe, Android WebView and end-to-end strobe latency remain unmeasured. This environment lacked the Android SDK and NDK for a Gradle APK build.

Use the [host replay and audit instructions](../../tests/release8/GUARDS.md), [recording replay](../../tests/range8/README.md) and [supplementary comparisons](../../tests/trace8/README.md). Private recordings and the private SDK configuration are excluded from this kit.

## Earlier recordings and follow-up

The [legacy comparisons](real/changes.csv) use 638 screened recordings from the 657-source set under two sample rates, two modes and direct or attenuated input. Across those eight conditions there were ten gains and zero lost acquisitions. Over the [500–1,000 ms window](real/decay.csv), 627 recordings had sufficient original duration. Wrong output fell by 21 frames in each 44.1 kHz condition and was unchanged in the four 48 kHz conditions. A note can end naturally during this window.

A useful next check would pair the C5 xylophone pitch shifts and D3 horn with previously unseen attacks from those instrument families. Also inspect the C♯6 guitar near the last 120 ms, the synthetic ninth-partial stress case, isolated extreme-low sines and a real upright over G♯5 decay. A late silent frame is worth listening to before treating it as a defect.

## Serial host throughput

The [paired timing runs](timing/times.csv) replay the same 48 kHz synthetic workload on one CPU in the order v0.0.7, v0.0.8, v0.0.8, v0.0.7. Each number below is the mean of two run medians, expressed as elapsed processing time divided by input duration. A lower number means less processing time. Host clock speed and scheduler variation limit the precision of this short comparison.

| Workload | v0.0.7 | v0.0.8 |
|---|---:|---:|
| Idle | 0.66% | 0.70% |
| Bass and midrange | 7.86% | 9.04% |
| Mixed | 8.40% | 8.87% |
| Continuous treble | 9.44% | 8.98% |

These ratios do not predict device battery use or heat.
