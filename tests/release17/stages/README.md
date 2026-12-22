# Replay the five-hop v0.0.16 audit

[Findings and table definitions](../../../validation/v017/stages/README.md) · [Pilot procedure](../pilot/REPLAY.md)

Run these commands from the Dev root after the [pilot replay](../pilot/replay.sh). A is the directory containing the frozen v0.0.16 Android project. W is the completed pilot working directory, including its PCM, streams, core archive, driver and temporary stage sources. The replay checks the portable source inventory and the build identities against the recorded baseline. Use the toolchain specified in the pilot guide and keep Python assertions enabled.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out="$(mktemp -d)"
python3 tests/release17/stages/replay.py --app "$A" --cache "$W" --work "$out/build" --out "$out/results"
python3 tests/release17/stages/summarize.py "$out/results"
diff -u validation/v017/stages/summary.csv "$out/results/summary.csv"
~~~

The script compiles one translation unit at a time in a separate work directory. Each temporary binary extends the pilot stage instrumentation for that driver. It observes all 43 scoring exits, the labelled pitch at the end of each scoring pass, the retained slot after each merge, the prerequisites for PLL sustain and the tracker margin. The event's MIDI label selects the slot to log. It never changes the tuning configuration or a candidate decision.

For every event the script compares all six output columns, including every hop before and after the selected interval, byte for byte against the unmodified pilot stream. It also checks every first-blank stage field against the pilot trace. The final tracker call supersedes any earlier preview within the same hop. For every observed scoring pass the number of logged hypotheses plus the number outside the guide band must account for the entire candidate pool.

The replay runs serially on the pilot’s cached public instrument excerpts.
