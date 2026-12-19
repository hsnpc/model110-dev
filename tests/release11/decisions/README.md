# Tracing the MONO decision inside a replay

The host probes compare v0.0.10 with v0.0.11. They never write to the Android source tree. Rebuild each unmodified source release into a distinct directory with the development archive's existing batch driver. From the Dev root, with both app releases and decoded recordings available, run the following.

```sh
python3 tests/range/native.py --app-root ../stock/InstrumentTuner110_Android --out build/stock
python3 tests/range/native.py --app-root ../InstrumentTuner110_Android --out build/new
python3 tests/release11/decisions/run.py \
  --app10 ../stock/InstrumentTuner110_Android --build10 build/stock \
  --app11 ../InstrumentTuner110_Android --build11 build/new \
  --pcm /path/to/field-pcm --out build/decisions
```

The input directory must contain 92.f32 at 48 kHz, mono float32 little-endian. The script verifies the full original PCM hashes from `../field/inputs.csv`. The input recordings and temporary source copies are excluded from the archive. The probe uses only Python 3 standard library modules and the same C++17 compiler as the uninstrumented build. The native build utility has its own dependencies listed in the real-audio suite.

## Scope and controls

Every run starts from sample zero with fresh DSP and gain state. Recording 2592 gets 1,792 leading zeros and the first 127 seconds of audio. The archived paired diagnostic covers 2592. Add `--include-93` and supply 93.f32 to run 2593 through the entire file without padding as well. Both options use the Standard MIC emulator, 256-sample blocks, 1,144-sample hops, automatic chromatic mode and A4 = 440 Hz. Standard is a comparison setting for 2593 because the device setting is uncertain.

The first control is the unmodified `play` executable. The second links a temporary callback observer to the untouched `core.a` and records the four bands' detection states, frequencies, phase in radians and confidence with 17 significant digits. The probe links the same callback with instrumented copies of selected translation units ahead of that archive. Every main output byte must match the first control, and every partial record must also match the callback-only control. All three runs are sequential. Temporary files disappear at completion. The generated records are selective examples, with every frame in the played prefix checked before reduction.

## Reading the tables

- `checks.json` records input and build digests, compared hop counts and output hashes. The harmonic hash includes one newline after each record.
- `decisions.csv` follows the prior HMM state, preselection PLL, legato nomination before and after the series check, fit to lower orders, optional HMM preview, suppression write, HMM flags, winning candidate, loop output, selected output and final published Hz. The selected column precedes the last series recovery. A blank field indicates no corresponding diagnostic event. Suppression counts are in hops.
- `harmonics.csv` uses the same frame keys and records all four final partials. Status 0 means missing, 1 tracked and 2 ambiguous. Interpret phase and confidence only for active partials. Native phase can wrap.
- `states.csv` retains the highest-scoring valid candidate within ±50 cents of each listed guide. Rows are saved on changes during candidate construction, then explicitly before the series guard, before the forced handoff and at HMM input. An empty state at a listed stage means no candidate in that band. Short and sub indicate the engine's window flags. An unchanged stage may be omitted.
- `scoring.csv` lists the relevant initial seeds at each event anchor. An empty score with a rejection line refers to the final continue site before assignment in the original `mono/scoring.cpp`. Multiple seeds or spectral banks can address one state. A rejected seed does not establish that the corresponding note was lost.

The event anchors are fixed input samples 5,945,368 on 2592 and 4,865,432 and 6,143,280 on the optional 2593 runs. Each decision table covers relative hops −2 through +13. State snapshots cover −1, 0, 1, 3, 7 and 10. Video time adds the audio stream origin after removing the silence prefix. Guide frequencies and sample positions select diagnostic output only. The playback describes the decoded recording. It cannot establish which string was played or which pitch appeared in a particular Android draw.

## Check the archived rows

From the Dev root, run `python3 tests/release11/decisions/check.py validation/v011/decisions`. To also verify the selected pitches against the independent whole-recording replays, add `--field validation/v011/field` with NumPy installed. This checks the executable hashes as well as the published pitch values.
