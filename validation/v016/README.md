# MODEL 110 · v0.0.15 to v0.0.16 validation

[Engineering record](../../docs/v016/RELEASE.md) · [Interactive gate review](gates/index.html) · [Reproduction](../../tests/release16/README.md) · [App hashes](app-files.sha256) · [Development kit hashes](checksums.sha256)

The main gains are earlier or additional acquisitions on quiet notes, fewer low substitutions on pickup fifths, and more timely top-octave transitions. Sustained errors in the main recording bank and aggregate response during tuning are unchanged. This report also records the new gaps and interference tradeoffs. All measurements are from portable C++ host runs. A repeated note, offset or transformed waveform is a test condition. It does not add another independent recording.

## Main recording bank

The [range report](range/README.md) gives the source inventory, all eight family totals, scores for 71 instrument and technique labels, recording exclusions and input paths. The main comparison covers 3,191 of 3,247 originals in each mode. The 56 flagged clips are retained for review. The first 500 ms are compared on the same time grid. A hit requires three consecutive pitches within 50 cents of the guide. All-blank trials are a subset of the misses. A hit can include incorrect frames. The direct driver uses a MIC profile and bypasses callback gain. Pro Strong at −66 dBFS is reported separately.

| Original recordings | Standard −66 dBFS | Strong −68 dBFS |
|---|---:|---:|
| Stable acquisition | 3,012 → 3,019 | 2,919 → 2,931 |
| Missed stable criterion | 179 → 172 | 272 → 260 |
| No readings in 500 ms | 81 → 75 | 151 → 139 |
| Clean acquisition | 2,685 → 2,693 | 2,658 → 2,667 |
| Any incorrect reading | 404 → 402 | 349 → 348 |
| Any one- or two-octave error | 144 → 142 | 115 → 114 |
| Three incorrect readings on the same target | 191 → 191 | 151 → 151 |
| Sustained octave flag | 86 → 86 | 69 → 69 |
| Incorrect frames per 67,011 | 1,839 → 1,836 | 1,454 → 1,452 |
| Blank frames per 67,011 | 18,215 → 17,954 | 20,391 → 20,130 |
| Third match earlier / later on common hits | 116 / 0 | 74 / 0 |
| Median third match, ms | 167.33 → 167.33 | 167.33 → 167.33 |
| C6–C8 stable per 500 | 456 → 456 | 447 → 447 |

No previously successful case lost a stable match in this window. No correct frame became blank or incorrect, and no blank became incorrect. Four families gained stable hits. All eight had earlier common acquisitions. The most gains came from pitched percussion. Silence and incorrect-note measures use the source labels, which can disagree with the actual sounding pitch. Results depend on the balance of instruments in this bank.

The [5,252 derived cases](range/probes-summary.csv) per setting gained 51 stable hits each, all variants of one Hang D4 recording. A [separate transformation of four recordings per label](range/transfer/summary.csv) improved from 260 to 261 of 284 and 246 to 249 of 284, with no losses. All four gains were at A4 = 390 Hz. These inputs use different recordings from the earlier transformation plan but reuse the original bank. In [Pro Strong with simulated microphone gain](range/pro-mic/summary.csv), treble and tail stability stayed at 472/500 and 118/128. Lower and middle acquisitions rose from 275 to 279 of 320.

## Review of all 34 open scoring exits

The [protocol](gates/README.md) and [decision table](gates/review.csv) refer to v0.0.15 source positions. We reproduced 16,998 reference trials before rerunning every exposed trial for each of 32 mutable checks, for 174,646 isolated bypasses. Two checks protect frequency bounds and valid targets. Both versions passed 8,282 [contract cases](bounds/README.md) with those checks active. Selected combinations and low-register challenges expose interactions. The inventory covers 43 candidate exits in one scoring file, nine of which had earlier individual probes. It does not exhaust all possible rejections in the engine.

Only line 1252 received a conditional exception among the 34. We kept the other 31 mutable checks and both contracts. Five single bypasses left the captured stream unchanged. Three more changed the stream without changing its coarse status. Their necessity remains uncertain. For instance, 1667 affected 13 status tracks when paired with 1684. Earlier work on two separate weak-start checks led to additional changes. The [engineering record](../../docs/v016/RELEASE.md) describes these and the decisions outside scoring.

## Other paired measurements

| Panel | Result and interpretation |
|---|---|
| [Reference and arbitrary pitch](grid/README.md) | With gain simulation, recorded acquisitions remained 395/456 Standard and 393/456 in each Strong profile. All modes rose from 167 to 172/172 on analytic controls. Precision on common late estimates was stable or slightly better. Changing only A4 from 390 through 490 can still affect reported frequency, especially on ambiguous organ sounds. |
| [Extreme bass and boundaries](bounds/README.md) | All 2,280 streams were identical. C0 through G♯0 use transposed recordings and synthetic stimuli. No natural sub-A0 recording was available. Standard MIC retained 51/90 early hits on the unfiltered transpositions. |
| [Overlapping bass on pickup](bounds/README.md) | On 70 recorded fifths, hits went from 40 to 43 and 41 to 44. Sustained spurious low roots fell from 9 to 5 and 7 to 4. Blank frames rose by six and four. On 108 synthetic fifths per setting the same error fell from 14 to one. A transposed bassoon case in Strong was 23.81 ms slower. |
| [Top octave and field recordings](field/README.md) | Digital piano C7–C8 timely hits per 234 rose from 103 to 112 in Pro Standard and from 131 to 138 in both Strong profiles. There were no lost hits. The 234 conditions use 26 strikes and nine starts. C6–B6 and separate C8 repeats stayed level. The other 54 complete kalimba and chromaharp streams matched. |
| [Fast sequences across timbres](field/README.md) | All 960 short detuned transitions across the eight families held their scores and timings. Independent C7–C8 transitions gained two per profile out of 354. Short brass and bowed phrases still have low absolute acquisition rates. |
| [Motion and beats](motion/README.md) | Of 738 recorded movements, 499 reached the midpoint and 384 settled in both builds. The median crossing time remained 162.62 ms. Each mode had zero blanks and zero errors over five cents in 1,474 fixed-pitch minima. The added 1,548 conditions retained aggregate motion and beat scores. |
| [Dominant overtones](resonance/README.md) | All 912 streams matched. A deliberately dominant upper partial still produced 568 sustained upper runs over the two modes and rates. |
| [Portable checks](host/README.md) | Daily guards passed 259/259. Gemini passed 249 functional checks, with 19 optional old recording checks disabled. A timing check failed under concurrent load and [passed in isolation](host/repeat/README.md). The [POLY comparison](range/poly/summary.json) found no differences in 232 rows. |

## Remaining risks

1. **Decay.** The [direct 48 kHz C♯3 investigation](host/late/README.md) links earlier recognition of one felt upright strike to a later half-second gap at one of nine starts. Reverting the new periodic-root exception alone restored the baseline streams. Other alignments already showed intermittent gaps. The extended check on 169 changed screened originals also lost one late violin frame. The exception helped acquire G♯3 and sped up other attacks. We kept it and recorded the exact losses.
2. **Motion.** On a quiet bass clarinet F4 in Standard the −1-cent settlement sped up by one hop. The +20-cent settlement slowed by one hop and peak late error rose from 0.987 to 5.025 cents. Only 17/108 diverging two-string trials followed the moving string late in both releases. The new modulated-recording tests show 248 blanks at 1,224 fixed minima and 85 deviations over five cents at 902 comparable minima in both builds.
3. **Treble and strobe.** Some newly acquired digital piano notes briefly returned to the prior pitch for one or two frames. Longer returns did not increase. Each profile added a net five first-partial discrepancies above ten cents in 38,720 frames. No new opposite-direction flags appeared. Four of the 26 top-octave strikes still miss all nine starts in Standard.
4. **Noise.** In the mains challenge, 44 harmonic tones rose from 14 to 44 Standard acquisitions and from 19 to 44 in both Strong profiles. Pure sines rose from 26 to 40 of 44. Rich rectified interference at 100 or 120 Hz raised three-frame false triggers from 4 to 7 of 24 per profile. We accepted this limited tradeoff in favor of recognizing played tones. Resampled recordings in the same test held at 27/32.
5. **Device behavior.** All 28 portable units linked with strict warnings. Sanitizer, Java syntax, JNI signatures, version metadata and bilingual history checks passed. Android SDK and NDK packaging, signed artifacts, microphone hardware, timing on a phone and the visible strobe remain unverified. Host elapsed time includes scheduling delays.

For an integrity check, run sha256sum -c validation/v016/checksums.sha256 from the extracted development kit. The companion app list uses paths relative to the Android project. Historical manifests refer to their own releases.
