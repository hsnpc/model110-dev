# Regression checks

## Beats and strobe

The 2,640 native beat replays include 792 fixed controls. The full 207,120 callback digests, harmonic outputs and score tables matched dev3. Across the 99,900 scored positions both versions have 20 missing observations, 12,419 more than five cents outside the reference range and 2,637 over 50 cents outside. Unchanged results do not mean that all mixtures track accurately.

The existing app.js logic produced identical motion on 2,285,580 band updates in the beat panel at 60 and 120 Hz. A second player repeated 24 modified oscillator and 18 selected recording streams from the preceding experiment. Of 2,850 native observations on these 42 streams, 111 changed published frequency. All the non-pitch fields matched. In the second player, 35 tracked and 34 fallback speeds changed in 31,986 band updates. All such changes occurred on upper Pro rings, with a peak absolute speed difference of 0.997 bars per second. No first-ring or Basic speed changed. An unchanged phase bank still allows a speed difference because the display uses the reported note frequency in its fallback or blending calculations. The tests simulate callback delivery and rendering cadence. They cannot establish perceived stability on an Android screen.

[Beat scores](beats/summary.csv) · [Stream digests](beats/streams.csv) · [Beat display replay](rings.csv) · [Selected signals](affected.csv) · [Affected display replay](affected-rings.csv)

## Continuity

The 612 trials cover 46,512 frames. Only the published MONO frequency and its corresponding cents changed. The 94 changed readings came from 21 slow-modulation streams. Fast vibrato, re-plucks, sustained notes, silence, movement after a beat, note changes, pickup, fixed targets and presets retained their outputs. All 144 interruptions of the earlier turn follower and all 36 reset checks were unchanged.

On slow modulation, the average absolute error at the callback fell from 10.903 to 10.582 cents. Individual readings over five cents rose from 1,414 to 1,417. At the comparison time 36 ms earlier, the count fell from 1,354 to 1,320. The [motion report](../curves/README.md) includes the complete sweep, fixed handoff positions, additional interruptions and late holds.

[Continuity streams](continuity/streams.csv) · [Changes](continuity/changed.csv) · [Original interruptions and resets](continuity/controls.csv) · [Timing comparisons](continuity/modulation.csv)

## Recorded changes of direction

The 6,354 streams include 4,956 movements plus controls. All paired scores on the original movement rules agreed for each trial, including 1,947 strict arrivals, 151 later departures, 438 strict holds, 654 one-cent holds and 1,706 five-cent holds. Median arrival time remained 232.896 ms among shared successes. Three individual frequency estimates changed. Two came from an unturned piano notch and one from a rising E1 harp movement in Basic. At that point the new harp estimate was about 0.37 cent farther from the independent spectral estimate. No other recorded reversal or control changed its output digest.

[Reversal groups](reversals/summary.csv) · [Every pair](reversals/paired.csv) · [Streams](reversals/streams.csv) · [All changed callbacks](reversals/changed.csv)

## Short recorded adjustments

The legacy comparison stopped on its changed-control assertion after completing all 738 movements from 82 recordings. Twenty interpolated dry-control positions differed on the same bassoon recording. The fixed comparison checked the original clocks, support and identities, then rescored every candidate pitch against the archived dev3 dry column. The companion comparison using dev4's own dry control changed only the maximum error of two reverse trials from 1.170 to 1.114 cents. The historical Strong profile uses the Basic gate.

Fifteen moving readings changed across two bassoon recordings and one piano recording. On the original fixed guide, both builds retained 400 arrivals, 91 strict holds, 110 one-cent holds, 220 five-cent holds, 42 post-arrival departures and a 218.1 ms median settlement time. Every paired score in the summary matched. The earlier 270 off-grid adjustments and 117 dry controls also retained all archived digests.

[Short scores](short/summary.csv) · [Per-trial scores](short/paired.csv) · [Moving changes](short/changed.csv) · [Dry changes](short/dry-changes.csv) · [Effect of scoring with the new control](short/own-deltas.csv) · [Earlier adjustments](earlier.csv)
