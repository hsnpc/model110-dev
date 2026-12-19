# Callback cost on Linux

[Host results](../../../validation/v012/cost/README.md) · [Build guide](../README.md)

Use a quiet host when possible. Use the decoded kalimba PCM referenced in [inputs.csv](../kalimba/inputs.csv) and the paired native core archives.

~~~sh
python3 tests/release12/cost/run.py --old "$OLD_APP" --new "$APP" \
    --left "$OLD_BIN" --right "$BIN" --pcm /path/to/99.f32 --out build/new-cost
python3 tests/release12/cost/run.py --rescore validation/v012/cost --out build/rescored-cost
~~~

Both versions use identical samples. The original MIC gain emulator runs outside the timing loop in 256-sample blocks. Each timed call pushes 1,144 pre-gained samples at 48 kHz and checks exactly one output frame. There are 4,058 full hops per stream. The run order is Standard old, Standard new, Strong new, Strong old. Run times and scheduling depend on the host. Repeat locally for variance estimates.

The Linux thread clock measures computation and the monotonic clock includes interruptions. Columns ending in over count elapsed intervals above the 23.833 ms hop duration. One long call on this host cannot establish an Android underrun. mono_bytes records sizeof(MonoEngine) in the host ABI. new_calls includes ordinary C++ scalar and array allocation calls during push. It omits initialization, aligned allocation, raw malloc and external audio buffers. The measurement excludes Android, Oboe, JNI, display, thermal throttling on a handset and microphone pre-gain.

The second archived run appends `--reverse` to the measurement command, with a different output directory. To recalculate its statistics use `--rescore validation/v012/cost/reversed` and an unused output directory.
