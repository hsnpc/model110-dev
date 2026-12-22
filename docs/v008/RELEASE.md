# MODEL 110 · v0.0.8 engineering record

19 December 2026 · Android version code 8

[Results and limitations](../../validation/v008/README.md) · [Interactive comparison](../../validation/v008/index.html) · [Reproduction](../../README.md)

The goal is accurate MONO tracking through attacks, decay and real changes of pitch. Basic still uses Strong by default. Pro retains both suppression settings. The new evidence paths focus on automatic chromatic microphone input. Fixed targets, pickup, the publication margins, the A4 reference range and POLY retain their existing design. The public app README and the compact history layout are unchanged. The new history entry is localized in English and Korean.

## 1. Identify the decision that failed

A published pitch alone cannot show whether the engine lost the correct candidate or simply ranked another one higher. The [temporary host tracer](../../tests/trace8/README.md) logs the scorer's exit sites, the candidates left after each stage, the HMM decision and the published result. The archive contains no runtime logging in the app. The first 500 ms of direct audio are scored against the same screened labels as v0.0.7. A success can include a long run on a second, wrong note. Held errors therefore have their own counter. The measurement also checks for errors converted into silence.

A C6 glockenspiel exposed the distinction. Around 72 ms v0.0.7 could see the 1,054 Hz peak in the short bank. The observation disappeared after treble verification. A higher bar mode then competed with a 527 Hz subharmonic and the tracker spent several frames near the latter. On a G5 harp, a roughly 782 Hz line was highly coherent in the short bank but could fall below the main bank's local prominence requirement. On a G3 violin the 195 Hz root survived scoring while a cleaner third harmonic won. The first two problems need evidence from the short bank. The third needs a comparison between existing candidates.

## 2. Re-evaluate an early upper resonance

In mono_engine.cpp, reconcileResonance examines an existing short spectrum after treble verification. It requires a coherent, prominent and concentrated line with an independently supported pitch. A second window or a compatible autocorrelation period can supply support. It checks lower-band energy, intermediate partials and credible lower candidates before introducing a missing observation. A rival high mode which is weaker in the short window can lose score. A nearly isolated periodic attack has a narrower admission path. The ordinary selector, Viterbi tracker and loop still make the final decision.

A first prototype accepted a brief low keybed impulse and then the slower action knock on soft high piano strikes. The revised rule checks the short-to-main amplitude drop and limits the distance to a rival for low pitches. With the revised build, all 192 cases of the existing top-octave knock sweep passed. That sweep and the separate diagnostic with a physical 830 Hz component cover different conditions.

## 3. Keep weak fundamentals in contention

In octave_decision.cpp, the scorer compares a strong shared line with a previously scored lower pitch. It looks for independent coherent harmonics of the lower pitch and measures the power of competing upper harmonics. Low spacings can use low orders as evidence. At higher roots, the independent evidence must extend above the shared peak. A verified earlier mistake can request an ordinary downward handoff during the first 12 voiced hops.

Testing ratios up to order five created a false 44 Hz alternative on two upright A3 samples. Limiting this comparison to orders two through four restored all four affected mode and recording combinations while keeping the independent string and bass gains. Other paths for very low fundamentals are preserved.

## 4. Resolve short high strikes

The front-end rates and frequency limits are unchanged. The short treble bank may seed a second measurement while the attack is broadband. During the wider early wake the upper part of the band must dominate. Conditional demodulation uses two non-overlapping 256-sample blocks from the existing buffer. Second differences reduce low impacts. The line must explain over 14% of the differentiated power in each block and the two phasors must agree within about 50 degrees. A fresh nomination requires compatible spectra and no strong main candidate. An early decaying track can receive support below the entry threshold when the measured line is still present.

The first draft admitted a Strong E6 flute too early, followed by a pitch drift, and triggered late on a D3 mbira. Requiring upper-band dominance and limiting the broader wake to the first six live signal hops restored both original outcomes. The mbira still does not acquire in Strong. The short-window path avoids a global rate increase, a new FFT bank and extra input buffering.

## 5. Follow a new upper note over residual sound

In treble.cpp a sustained upper-mid pitch can nominate a new attack near twice or four times its frequency. The comparison checks how rapidly each line grows relative to the old fundamental, recent frames and the longer spectrum. Evidence includes a separate growing harmonic or a measurable offset from the old harmonic grid. In persistence.cpp, a ringing low note can remain in the longer bank after the transfer. Its score is reconsidered while the upper line is supported. Coherent 1f and 3f alongside a strong aligned 2f or 4f preserve the original candidate during an isolated change in brightness. A real lower note can still resume after the upper attack fades.

The rule uses current input and past frames only. It has no instrument selection or knowledge of recording labels. The residual tests intentionally mix two audible pitches in MONO. They test response to a new attack. They cannot establish the player's intent indefinitely far into the decay.

## 6. Packaging

The source ZIP retains the owner's supplied SDK settings in the Git-ignored project root and the Gradle wrapper JAR. Keep the private ZIP off the public repository. Tests, audio replay code, diagnostics and benchmark records remain outside Android assets. The Dev kit contains no private settings or recordings. The Gradle project still uses the existing C++ translation units. No .ipp inclusion chain or new runtime dependencies were added.
