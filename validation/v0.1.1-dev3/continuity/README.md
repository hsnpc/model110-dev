# Native continuity and display integration

[Stream hashes](streams.csv) · [Dev2 to dev3 changes](changed.csv) · [Current vs earlier reference](modulation.csv) · [Original interruption set](../../v0.1.1-dev2/continuity/interrupt.csv)

The 612 tests compare 46,512 native callbacks including timestamps, selection, target, matched string, clarity and the seven captured fields on each of four harmonic tracks. Of the 39 captured fields only MONO pitch and its cent equivalent changed. All 667 modified observations come from 24 slow-modulation trials. Fast vibrato, new notes, note repetitions, silence, phase discontinuities, steady tones, beating, locked and preset targets, pickup input and split input were identical.

The 144 active correction interruption trials have identical frame digests and reacquisition results. Three earlier absent octave-up arrivals and 41 later missing or wrong readings remain in both builds. The reset difference mask is unchanged. The older engine already has one onset discrepancy between resetting and recreating a tuner. The [supplementary interruptions](../curves/README.md) begin during the newly detected cycle.

## What the strobe can show

We repeated the app's strobe integration separately on 24 affected oscillator trials and 18 affected recorded holdout trials. See [inputs](affected.csv) and [display speeds](affected-rings.csv). Native phase, partial frequency, confidence, amplitude and status were identical over all 2,850 captured callbacks, including 759 with different MONO frequency. Native phase independence does not imply the fallback display is identical.

Of 31,986 simulated band updates over both refresh rates, 130 untracked and 116 tracked updates changed speed beyond 0.000001 bars/s. The first ring and the displayed Basic bands had zero changed speeds. Higher Pro bands can use the main display estimate when a partial is absent, then blend back on reacquisition. The peak absolute speed difference was 12.63 bars/s on oscillators and 1.19 on recorded excerpts. The result describes changes in commanded velocity. It cannot determine perceived flicker. All [stationary and moving beat tests](../beats/README.md) were identical, including fallback speeds.

These executions use the extracted block of the unchanged app.js. They model idealized callback delivery, 60/120 Hz cadence and the default 0.1-cent Pro readout. They exclude the Android audio path, full display state transitions, and device rendering.
