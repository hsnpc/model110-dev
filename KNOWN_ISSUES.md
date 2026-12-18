# Known issues and follow-up experiments · v0.0.6

The 56 cases marked `OBS` in [trials.csv](validation/trials.csv) expose unresolved behavior. They do not contribute to the pass count. The accompanying [frames.csv](validation/frames.csv) records individual outputs. Filter both by group, case, input profile and sample rate. The examples below use synthetic signals. Actual recordings of the reported upright piano were unavailable.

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
