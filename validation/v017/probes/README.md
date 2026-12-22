# Prior pitch transformations · v0.0.17

[Paired results](paired.csv) · [All 100 changed rows](changes.csv) · [Build and plan identity](run.json) · [Baseline](../../v016/range/range/probes/trials.csv)

Both versions replayed the same 5,252 physical transformations on Standard and Basic Strong. These cover 6,004 fine offsets, 2,054 reference changes, 948 locked cases, 768 randomized tunings, 474 rate changes and 256 overlapping tails. The archived renderer uses A4, sample rate and the physical shift independently. The comparison uses the inherited interval from onset through 500 ms. It has no data about longer tails.

Across 10,504 paired trials, the versions agree on every initial hit (9,360), three consecutive hits (9,210), clean detection (8,173), no output (714), exclusively wrong pitch (430), any wrong pitch (1,473) and octave occurrence (633). The time of the third hit is unchanged on every jointly successful trial. In 100 inputs, 291 unvoiced samples became on-guide readings. The remaining status marks match. No newly voiced sample crossed the 50-cent error threshold against the physical guide.

The inherited late columns here cover **200 to 500 ms**. Of 126,674 such frames, tracked readings rose from 110,906 to 111,197. The number associated with the nearest nominal target rose by 254. It is possible to measure a pitch correctly and display a different target when a physical shift puts the signal near a boundary. Use the physical status for the pitch comparison. The `late_original` column simply tests whether the original unshifted target stayed selected.
