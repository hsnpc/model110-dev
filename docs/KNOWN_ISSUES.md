# Known issues and follow-up experiments · v0.0.6

The 56 cases marked `OBS` in [trials.csv](../validation/trials.csv) expose unresolved behavior. They do not contribute to the pass count. The accompanying [frames.csv](../validation/frames.csv) records individual outputs. Filter both by group, case, input profile and sample rate. The examples below use synthetic signals. Actual recordings of the reported upright piano were unavailable.

## 1. G♯6 and G♯7 can fall to G♯5

At A4 = 440 Hz, G♯5 is 830.61 Hz, G♯6 is 1,661.22 Hz and G♯7 is 3,322.44 Hz. A♭6 and G♯6 refer to the same key. Record the MIDI value (80, 92 or 104) when labeling clips to distinguish a one-octave error from a two-octave error.

- `parallel/m92_pre500` and `parallel/m104_pre500` mix in a weaker G♯5. At 44.1 kHz, both microphone profiles can settle on the lower tone. Compare with the matched 48 kHz trials.
- `mixed/Gs6_delayed` adds low components after the high onset. A correct initial reading can still switch downward. Check the full sustain.
- `knock/Gs6_134_830_loud` combines a strong impact with energy near G♯5. The Standard trial has 25 frames one octave low, nine untracked frames and no correct frame. A separate 134 Hz impact alone is a useful control.

**Rejected experiment.** During the v0.0.5 investigation, discounting shared peaks alone reduced downward errors from 1,147 to 686 frames in a separate 3,072-frame mixed G♯6 sweep. It increased upward errors from 17 to 31 in a 1,344-frame G♯5 control dominated by its second partial. The change was left out. These exploratory counts are separate from the release suite.

**Next experiment.** Log candidate survival before and after octave suppression, HMM selection and the published hold. Compare the shared spectral line with evidence specific to each possible fundamental. Keep the real lower-root controls and measure wrong octaves in both directions, silence, first correct pitch and time spent on a stale note.

## 2. Beating can resemble a tuning adjustment

`sparse_hold/A2_h1-2` keeps the pitch fixed while modulating the amplitude of only the first two partials. Peak absolute errors reach 4.845 cents in Standard and 11.032 cents in Strong. The corresponding seven-partial control stays below 0.007 cents. Use `two_strings` as a second control with a physical phase reversal.

**Rejected experiment.** In an earlier prototype, accepting agreement from just two partials reduced the sparse A2 peak error to about 0.016 cents. The Standard A3 upward turn then showed 1.567 cents of median error, up from 0.448 cents. This prototype was excluded from v0.0.6.

**Next experiment.** Track the reliability of each partial around amplitude minima. Test recovery from a beat minimum alongside actual turns of ±1, ±3 and ±10 cents. Measure false motion, false settling, peak error and reacquisition time. A frozen estimate can appear accurate on a stationary tone while hiding a real turn.

## 3. Sparse bass and missing fundamentals

- With microphone settings, a lone E1 fundamental can be missed. E1 with its second partial can disappear in Standard or rise to E2 in Strong.
- C2 with its first two partials is missed in both microphone profiles. C2 with only the fundamental or only partials two and three passes. Compare the pickup profile before changing pitch selection.
- When only C0 partials five through ten remain, the pickup trial produces 14 wrong frames during acquisition. The guarded 600–1,400 ms plateau passes. Track the onset separately.

**Next experiment.** Compare in-band partial support, register-specific rejection and attack duration on the same input for microphone and pickup. Preserve weak-fundamental recovery while measuring upper-harmonic locks and new silent intervals.

## 4. Device and POLY coverage

The recorded-audio checks were skipped. Capture the affected piano keys and adjacent semitones at multiple attack strengths, with pedal up and down, after silence and over ringing tails. Keep the original sample rate and gain. Label the key, approximate onset, device, input route, reference pitch and suppression setting. Keep recordings outside the public app repository.

The POLY algorithm was moved without intentional changes. The 232 matching POLY observations check compatibility. A future accuracy test should start with one sounding string and measure the number and duration of spurious neighboring string indications before testing chords.

## v0.0.9 follow-up

See [the v0.0.9 engineering record](v009/RELEASE.md) and [validation](../validation/v009/README.md). The independently corroborated sustained-note correction addresses several real field stalls. It is intentionally narrow; it does not solve the existing sparse-beat errors or demonstrate broad improvement for sub-cent peg turns. The 638 controlled motion/beat/overlap frame traces and the earlier dynamic and phase panels retain the same output at recorded precision. On stationary unequal-source tests, existing mixed-frequency ambiguity and excursions remain. The newer field replays also retain the Strong chromaharp octave error, guitar common-divisor error during overlapping notes, and intermittent high-piano detection failures.

For the next independent engine change, prioritize:
- Distinguish physically stationary beating from very small actual pitch movement when only one or two independent partials survive.
- Test sustained measured pitch reversals and quicker recovery from a verified correction as acoustic evidence becomes weak.
- Revisit candidate selection for the overlap/common-divisor failures with separate two-note truth, and the remaining high attack/octave errors; preserve the present release's full replay identity where applicable.
- Obtain calibrated raw PCM from physical instrument tuning sessions alongside app output and timestamps. Add bowed/held and reed/wind real pitch change recordings, carefully labeled acoustic reference and capture route, and tests on an Android MEMS device and pickup/line input.

## v0.0.10 follow-up

The [current evidence](../validation/v010/README.md) supersedes earlier performance claims for this build. Earlier sections remain as historical reproductions.

- Reproduce the 80.30–81.68 s competition between a rising low ladder and a strong 1.63 kHz line without assuming the upper component is noise. The 43.80–47.10 s Standard bass turn also remains difficult.
- Check which sparse tails near 153 s support a new estimate. Preserve the independent high attack tests and late beat controls before lowering any threshold.
- Test the exact 3× handoff and weak bass arrivals with a direct reference and a room recording from the same instrument. Current evidence does not justify broadly preferring the previous note.
- Capture synchronized native input, phase, publication and screen hold data when available. At 182 s the previous display was near 193.5 Hz while both native replays followed a series near 201 Hz. Different capture and display histories make the cause uncertain.
- The earlier A2 to D3 overlap control still shows false common-divisor readings.

## v0.0.11 follow-up

Read the [comparison](../validation/v011/README.md) with the individual passages. The preselected field windows represent a small fraction of each recording.

- In Strong the fourth partial around 948 Hz can still win over the 236 Hz string. Keep true upper attacks over sustained strings in any experiment designed to recover the lower line.
- In the generated collision tests the independent upper pluck is still missed in 31 of 36 trials. The sine control is especially ambiguous. The opposite problem occurs in the 43 Hz interval with real low-frequency energy.
- For the highest Standard attacks, retest a strong half-frequency component across A4 settings. With two actual tones, the transposed octave mixture adds two stable upper readings with no loss in lower-root hit count.
- Keep continuous replays alongside isolated trials. Earlier attack decisions can affect later tracking. Review the Standard micro-adjustments, especially the real beat-like interval on clip 88, before making any broad changes to the response.
- Use the debug capture to compare publication, JNI polls, accepted frames and displayed values during the same turn. Prior phone plateaus near 260.24 and 258.53 Hz and the weak C8 screen gap cannot be attributed to a particular layer from the soundtrack.
