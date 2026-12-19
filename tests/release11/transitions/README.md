# Independent attacks at partial frequencies

This panel tests the cost of protecting an existing series. A later attack has the exact frequency of an existing partial or a submultiple of the earlier string. The two tones can be intrinsically ambiguous in a single microphone channel. The desired pitch is specified by the generator.

Start in the extracted Dev directory with two host executables built as in the [release guide](../README.md).

```sh
python3 tests/release11/transitions/check.py build/stock/play build/new/play --out build/transition-comparison
```

The generator uses NumPy and deterministic phase and noise seeds. Every 48 kHz trial begins with a fresh automatic chromatic MIC tracker and uses the existing 256-sample gain stage. Three detuned roots (141.82, 182.36 and 257.74 Hz) and two stiffness values (0.00015 and 0.00112) span different string spacings. The first tone attacks at 137 ms. A second event follows at 931–941 ms, leaving the original string ringing. Two suppression modes give 156 paired trials.

| Event | Expected target | Stable detections, v0.0.10 | Stable detections, v0.0.11 |
|---|---|---:|---:|
| One old partial swells at 4f, 5f or 9f | Existing fundamental | 36/36 | 36/36 |
| Independent pluck exactly on that partial | Upper tone | 5/36 | 5/36 |
| Independent sine exactly on that partial | Upper tone | 0/36 | 0/36 |
| New lower tone at a third or quarter of the original frequency | Lower tone | 22/24 | 22/24 |
| Same new lower tone without its 1f component | Lower tone | 18/24 | 18/24 |

Here 4f, 5f and 9f include string stretch. A hit is a run of three readings within ±50 cents in the first 550 ms. This panel reports latency at the beginning of the run, unlike the field panel which reports the confirming third hop. Separate frame totals cover 130–600 ms. The [trial table](../../../validation/v011/transitions/trials.csv) includes the input hash and the SHA-256 of the entire CSV response for each executable. All 156 response pairs match byte for byte.

The alert here is the weak response to a second upper note exactly on a ringing partial. The isolated sine and the swell contain very little information to distinguish the two sources. The independent pluck adds its own partials and should be a priority for later work. The more favorable independent-upper tests in the earlier release use different amplitude envelopes and intervals. Keep the panels separate. The initial attempt to delay both 1/3 and 1/4 bass switches delayed two genuine attacks by two hops. A narrower rule also disturbed an earlier field test. Both versions of the new bass rule were removed before release.
