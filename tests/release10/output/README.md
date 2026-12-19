# MONO output and lifecycle checks

Use the two C++17 host builds described in the [release guide](../README.md). Each build must be paired with its own source tree. Run from the Dev root with Python 3 and NumPy.

```sh
python3 tests/release10/output/check.py \
  --old-app "$OLD_APP" --old-build "$OLD_BIN" \
  --app "$APP" --build "$BIN" --output build/output-check.json
```

The driver feeds the 351 Hz swell from the third-partial panel to the public C++ API with repeating 17, 128, 251, 512 and 96 sample blocks. Input goes directly to the host API. The panel covers 44.1 and 48 kHz, both suppression profiles and four scenarios. The automatic MIC run changes A4 from 440 to 390 to 490 Hz in flight. The other runs use a locked target, a two-string MONO preset, or the pickup profile.

Each scenario plays twice on one instance. After the first run, the driver resets the instance, replays the same input, and mutes it after 920 ms. Before mute, every recorded scalar in the second pass has to equal its first-pass counterpart. The tracked pitch must stop on mute. Tracked harmonics must use the correct multiple of the target and finite phase and confidence. The chromatic target must stay on the current reference grid. The automatic run must exercise a changed output, while the other three runs must agree with the previous release across both passes. Do not compile with assertions disabled.

[Reference summary](../../../validation/v010/metadata/output.json) records the object sizes on this host. The probe checks consistency of the public frame data. It cannot assess visual strobe smoothness on a particular phone.

## Instrumented build

Run `bash tests/release10/output/sanitize.sh` with the absolute APP and BIN paths from the reproduction guide. This compiles a temporary GCC host build with AddressSanitizer and UndefinedBehaviorSanitizer and executes the public lifecycle probe, 48 bass transitions and the 144 development cases for the third partial. The script exits on the first failed process. Leak checking is enabled by default. The release validation used `DETECT_LEAKS=0` because LeakSanitizer could not inspect threads in the sandbox. No memory-leak certification is implied.
