# Device diagnostics validation

Run `python3 tests/release11/device/check.py /path/to/InstrumentTuner110_Android` from the Dev root. The saved host output is in `host.txt`. These are host checks on source code and synthetic records. No Android device, Oboe stream, real dumpsys output or screen presentation was measured here.

- The transport compiled with and without the observer. Only the debug path referenced the trace recorder. The release serializer and the unarmed debug serializer emitted identical bytes for the fixture.
- A synthetic five-event handoff preserved pitch, harmonic confidence, sample positions, queue, drops, input device, rate, gain and event order. A 4,100-event stress case kept sequence 5 through 4,100 and reported four overwritten records. A stale session was rejected.
- A Java compiler checked the dispatch code against a small Activity stub. Disabling the debug constant removed the three command strings from the stub bytecode.
- A Node replay exercised accepted, deferred, missing and muted frames, including retention of the previous displayed pitch during debounce. The six state snapshots matched with tracing on and off. A simulated dumpsys capture round-tripped through the local CSV extractor.

For phone reproduction and table definitions, see `tests/release11/device/README.md`. The earlier 260.24 Hz plateau and C8 display gap remain unassigned to a specific layer until synchronized evidence is available.
