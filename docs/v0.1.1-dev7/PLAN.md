# 0.1.1-dev7 evaluation plan

[Engineering record](DEVELOPMENT.md) · [Results](../../validation/v0.1.1-dev7/README.md)

1. Reproduce the dev6 baseline of 102 departures with the frozen control and the original callback clock. Separate small strict-band excursions, errors over one or five cents, and failures to recover by the final readings. Inspect the entire run around each departure.
2. Compare dev5, dev6 and dev7 on rapid changes of direction. Check the first 100 ms, arrival time, terminal agreement and a second turn. Vary the analysis start and evaluate both polarities.
3. Limit changes to the published MONO estimate. Keep the original safeguards around first attack, note changes and beat minima. Require sufficient evidence before changing a frequency on the same note.
4. Check the candidate on recorded, shifted and generated material from all eight families. Include held-out schedules, unchanged pitch, vibrato, unequal mixtures, treble, bass, quiet levels, arbitrary tuning references and private field captures. Compare note identities, missed notes and timing independently of cents.
5. Trace any regression back to its waveform, compare the corrected candidate on the same input, rerun the affected panels and identify the final binary by digest. Report isolated gains separately from improvements that transfer to new recordings.
6. Keep version code 19 and the closed-test history. Ship the Android sources and the cumulative English development kit separately. Keep the audio outside both archives.
