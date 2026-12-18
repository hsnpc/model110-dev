# MODEL 110 · MONO plan for v0.0.8

Archived pre-development snapshot. The paths in the scripts now support this location inside the Dev kit. The actual implementation and release results appear in the [v0.0.8 report](../../validation/v008/README.md).

19 December 2026 · Development supplement to v0.0.7

Keep MONO as the release focus. Start by correcting persistent wrong pitches while preserving the fast first response of v0.0.7. Then revisit weak treble attacks and note changes over a ringing string. Leave POLY, the UI and broad noise tuning for a later pass. This archive contains a plan, host diagnostics and reproducible results. It does not change the Android project or its version.

## Why the order changed

In Strong, the default suppression setting for Basic, recordings with any wrong frame dropped from 441 to 399. Yet 199 recordings repeatedly emitted the same wrong target, up from 191. Of those 199, **117 also acquired the right note** at some point. An acquisition score alone can reward a brief success followed by a wrong reading. The test below measures persistence and loss together.

| Event per 3,191 screened recordings at 48 kHz | Standard v0.0.6 → v0.0.7 | Strong v0.0.6 → v0.0.7 |
|---|---:|---:|
| Acquired | 2,942 → 2,983 | 2,776 → 2,889 |
| Acquired with no wrong output | 2,540 → 2,621 | 2,472 → 2,605 |
| No output in the first 500 ms | 110 → 87 | 239 → 158 |
| Any octave error | 175 → 149 | 129 → 120 |
| At least three consecutive wrong frames | 266 → 249 | 194 → 202 |
| Same wrong target for at least three frames | 259 → 245 | 191 → 199 |
| Same wrong target for three frames within 200–500 ms | 171 → 154 | 116 → 120 |
| Every frame correct from 200 to 500 ms | 2,509 → 2,632 | 2,355 → 2,554 |

See the [paired audit](regressions/README.md), [same-target counts](lab/locks.csv) and [replay instructions](lab/README.md). A run of three native frames does not establish how long an Android user sees that note.

## Implementation order

1. **Identify where the correct pitch disappears.** Run the 251 quick comparisons. Start with the 14 lost acquisitions across modes and the 40 newly repeated wrong Strong targets. Add optional host-only event tracing at candidate generation, scoring, octave choice, tracker selection and publication. Record sample index, raw and cleaned partial levels, competing root, reason for removal, chosen pitch and prior hold. First verify a trace-enabled self-comparison. Keep the production audio callback free of file I/O. Distinguish a missing candidate from a suppressed winner or a retained old output.
2. **Resolve competing roots before adding gates.** Focus first on pitched percussion in Strong and bowed strings in Standard, then check organ and plucks. Inspect candidates.cpp, scoring.cpp and octave_decision.cpp. If a stable lower line survives while the selected resonance fades, let it compete again. For a weak root, look for several independently supported harmonics consistent with a single spacing. Do not require a loud first partial or accept a missing root from one strong upper peak. Compare against the [glass, bar, harp and violin spectra](partials/README.md). Guard the extreme bass and check both directions of octave errors. Use these cases to test evidence rules without hard-coding instruments or notes.
3. **Recover short C6–C8 strikes.** Preserve the normal analysis rate and early Strong wake. First vary window duration and start alignment separately on the same input. Inspect treble.cpp, treble_guard.cpp and treble_sidecar.cpp. Test an additional short, phase-consistent measurement when upper energy is clear and the principal path has no stable answer or disagrees by an octave. Reuse buffered samples. Measure how often the extra work runs. Avoid requiring a second attack or delaying every first response.
4. **Separate a real new attack from old harmonics.** In legato.cpp, overlap.cpp and persistence.cpp, compare growth of the high line to the preceding low note's partial envelope. Measure time to first and third correct outputs, time on the old note, later returns, and false upward switches with the new note omitted. The [paired piano exercise](handoff/README.md) found that cutting G♯5 left an early low output in 32/32 mixes and none after 200 ms. With a −12 dB residual, G♯6 acquisition fell from 16/16 to 1/16 and G♯7 from 14/16 to 10/16. The old note is physically present in the residual tests. Only count a return as a likely defect after checking how long the new note remains audible.
5. **Protect tuning and range at every step.** Compare real peg turns and beat troughs separately. Preserve slow changes with sparse partials and monitor strobe phase around minima. Verify C0–C8 at A4 = 390–490 Hz with detuned inputs, MIC and pickup, both analysis rates and live reference changes. Retain the 13.5–4,900 Hz physical bounds and ±56-cent publication margins. Recheck the existing synthetic suite, real recording panel, octave controls, transitions, dynamics and POLY compatibility before release. Remove redundant work after measuring accuracy. Profile callback deadlines and phone thermals separately from host throughput.

Keep one behavioral change per comparison. If the first two steps expose a regression in treble or handoff, isolate it before combining changes. Preserve the existing C++ translation units. Add a separately compiled module only for a distinct responsibility. Keep release notes and version changes for the actual app build.

## Approaches ruled out by the preparation runs

Changing the whole 48 kHz path from 12 to 16 kHz internal analysis improved the Strong C7–C8 result from 133 to 142 of 166. Across the full screened set the same change moved Strong acquisition from 2,889 to 2,891, with 80 gains and 78 losses. Three-frame errors grew from 202 to 229. Standard fell from 2,983 to 2,976 acquisitions and its three-frame errors grew from 249 to 296. Filter, frequency resolution and timing changed together. No single mechanism is established.

Disabling the upper-only short probe lost 71 of the selected Strong acquisitions while recovering two. Removing the resonant-line exception also lost more acquisitions than it gained in both modes. See the [seven controlled changes](lab/README.md) and [full rate trial](lab/rate48/summary.csv). The proposed next step is selective extra evidence on conflicting candidates. Its benefit still needs to be measured.

## Proposed release checks

These are engineering targets for the next comparison. The numbers above describe the existing release.

- Match or improve each mode's v0.0.7 acquisition, clean acquisition, late coverage, silence and octave counts. Aim to bring repeated wrong targets in Strong to 191 or fewer and late repeated targets to 116 or fewer. Improve Standard from 245 and 154. Review each new failure, including isolated wrong frames and any longer existing run. Report new and resolved cases separately.
- Protect the 168 gains, inspect the 14 losses, and distinguish clean recovery from muting. Use the 250-case union plus the added Strong viola D3 check on each edit. Run all 3,247 clips for a release decision, retaining the fixed 56 exclusions and reporting raw results alongside. Check each family and register individually.
- Improve the 48 kHz G♯7 alignment result while protecting 44.1 kHz and the detuned glockenspiel. Preserve zero false upper switches on the 160 omitted-note controls. Keep the held lower note, the release cut and real overlapping recordings separate.
- Compare paired response times against the v0.0.7 direct panel, whose first-correct median was 119.7 ms and p95 was 238.8 ms in both modes. Keep zero post-turn gaps and errors in the 22 clean A4 tests. Compare the separate 118.8 ms median clear fine-turn delay, stationary peak errors, phase residuals and decay gaps. Reject an apparent stability improvement caused by freezing the estimate.
- Reserve new device recordings for an independent check. Include soft and loud upright semitone neighbors around MIDI 92 and 104, pedal up and down, single attacks and G♯5 tails. Include quiet bowed and plucked bass, winds and bars. Compare physical MIC and pickup paths. Record source rate and A4. Keep test recordings private.

## Scope and packaging

The measurements use the archived corpus and a Linux native driver with a microphone profile. The corpus includes reused recordings, transformed inputs and source labels with possible pitch uncertainty. It lacks the reported phone recording of the upright and BiVib. The experiments do not measure an Android microphone, visual strobe or live callback. They establish regression risks and hypotheses, with no v0.0.8 performance claim.

The [private packaging helper](packaging/README.md) requires an owner's local.properties for the next AppOnly ZIP, retains the Gradle wrapper and checks Git ignore behavior. Its four tests use a fictitious Windows D-drive SDK path. This supplement excludes local settings, app sources, host executables and audio. Keep test data and development notes separate from the private AppOnly package. Use checksums.sha256 to verify the extracted files.
