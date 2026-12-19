# Isolate four MONO decisions

[Results](../../../validation/v012/decisions/README.md) · [Kalimba scoring](../kalimba/README.md)

This diagnostic replays the original 48 kHz float32 input from sample zero for both profiles. Use the builds in the [reproduction guide](../README.md). Copy the final kalimba archive into a sibling folder to authenticate the observed output. Use the exact release sources. For a later app, adapt the source anchors and regenerate the reference traces first.

~~~sh
mkdir -p build/diagnostic
cp -r validation/v012/kalimba build/diagnostic/
python3 tests/release12/decisions/run.py --out build/diagnostic/decisions \
    --old "$OLD_APP" --new "$APP" --build "$BIN" --pcm /path/to/99.f32
python3 tests/release12/decisions/run.py --out validation/v012/decisions
~~~

The script makes temporary translation units, compiles against the v0.0.12 headers and links before the unmodified release archive. The original app stays intact. Temporary sources and executables are removed on exit. The script checks every edit anchor and the SHA-256 of the decoded input.

| Variant | Components |
|---|---|
| previous | Frozen v0.0.11 driver measurements |
| admit | New short-window evidence in the observation table, no new legato nomination, bass protection or octave changes |
| handoff | Add verified handoff and cancellation of the conflicting upper nomination |
| handoff_bass | Add competition with apparent very low candidates, keeping the prior octave code |
| octave | Use v0.0.12 treble code with the new attack call disabled |
| full | Observe all changes and verify that the driver's six output columns exactly match the final application replay |

The four intermediate traces are stored in experiments.npz. The endpoint arrays are in the kalimba archives. First stable output uses the third consecutive in-tune observation. The full quoted results across nine starts are separate. The low count here covers the entire file, including silence. High and correct refer only to the three preselected bright intervals.

In standard.csv and strong.csv, hop starts at one and maps to video time as 0.0415 + hop × 1144 / 48000 seconds. Rows with a common hop describe the same analysis step. Some steps leave the selection path early. Each row records one diagnostic stage.

| Stage | Hz | Value 2 | Value 3 |
|---|---|---|---|
| rise | Fresh measured line | Corroborating high mode, if present | Old reference |
| evidence | Measured line | Candidate score after merging | Short-window amplitude |
| nominate | Requested line | Corroborating mode | Previous active pitch |
| bass | Discarded low alternative | Recent measured line | Other ringing note |
| track | Current tracked pitch | Verified upper octave, if any | Verified legato state index |
| winner | Selected candidate or zero | Winning score | Reserved |

Use the stock six-column traces for final frequency, target pitch and tracked status. The winning candidate can differ from the pitch published after phase tracking.
