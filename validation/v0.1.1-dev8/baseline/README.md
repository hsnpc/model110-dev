# Frozen dev7 baseline

[Recorded results](../real/README.md) · [Cases](cases.csv) · [Cohorts](persistence.csv) · [Observer](observer.csv.gz)

The replay began with the final dev7 portable build. The [audit](../../../tests/v0.1.1-dev8/audit.py) checks the input manifest digest, reads all 2,772 saved traces, reconstructs their native stream hashes and recalculates each outcome from the original PCM clock. The matching digest covers all movement, control and generated streams. The [observer](../../../tests/v0.1.1-dev8/trace.py) separately replays 159 affected and unturned streams against the original PCM hashes. These replays yielded 6,673 internal observations. All 159 public output hashes match. The observer is built in temporary storage only.

Of the 94 dev7 departures, 51 ended with three in-band readings. There were 42 departures with a three-reading run over one cent and 26 with both that run and incomplete terminal recovery. The [ledger](ledger.csv) keeps the original trial IDs. Direction counts overlap where a trajectory crosses both sides.

The historical control is the untouched source played at the matched source clock. A separate partial comparison in [orders.csv](orders.csv) tests the validity of the reference. Lack of support in a spectral window is an unknown, not proof of error or success. The pre-change observer includes public estimates, internal filtered and raw estimates, agreement indicators, level, and phase information for up to eight orders. The affected flag identifies a departure path. Corresponding dry or fixed controls use the same settings.
