# Stationary beats and tuning under interference

[Summary](summary.csv) · [Per-trial results](trials.csv) · [Native stream hashes](streams.csv) · [Display replay](rings.csv) · [Original design](../../v0.1.1-dev1/beats/README.md)

Every one of the 2,640 streams and all 207,120 observations matched the reconstructed dev2 output exactly. The 792 fixed streams include 132 single tones and 660 stationary mixtures. Both builds had 37 stationary excursions over the full window and 30 on 655 eligible near-minimum tests. An excursion requires three adjacent readings beyond the string span plus five cents. No new false event was added. The pre-existing events still require work.

Coordinated motion held within five cents of the mapped dry reference on 466/924 trials. Nominal center holds were 306/924 and span-based holds were 641/924. One moving partner or changing spacing held within the span plus five cents on 600/660 trials. Single moving tones had 157/264 strict holds and 216/264 five-cent holds.

All four native tracks matched. The extracted Basic and Pro strobe integration block produced identical speeds for 2,285,580 simulated updates at 60 and 120 Hz. This check assumes direct delivery and redraw at fixed cadence. The [changed vibration cases](../continuity/README.md) show that display fallback can differ on other signals.
