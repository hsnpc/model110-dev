# Supplementary direct A9 checks

These replays add fresh evidence to the retained interference and field comparisons in the main dev17 regression report. Keep the original regression report intact. The supplement overlaps those counts. The direct replay compares the unchanged selected A9 archive against the archived dev16 callback stream hashes. It also compares every unison measurement against the earlier A8 capture. No standalone host fixture check is replaced by either panel.

## Audit

Python 3.11 or newer is sufficient to audit the published results. Set DEV to the developer kit root, HERE to this test directory and REPORT to the supplemental results directory. Use absolute paths. No private media is needed for the audit. The optional --complete flag requires all 864 unison and 93 field traces.

~~~bash
python3 -B "$HERE/verify.py" "$DEV" "$REPORT"
~~~

## Direct replay

Use a fresh working directory outside the repositories. Set APP17 to the selected A9 Android project and CORE17 to its tests/range/native.py build of core.a. Use the dev17 regression toolchain with Python, NumPy, g++, ffmpeg and matching native dependencies. Set VIDEOS to a private directory containing the 15 original videos. The field runner checks both source and decoded PCM hashes. It uses the historical microphone gain driver, 48 kHz mono float input and the same leading zero pads. Results contain only numerical measurements and digests. Keep all videos, the work directory and captured PCM private.

~~~bash
export JOBS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -B "$HERE/replay_unisons.py"
python3 -B "$HERE/replay_field.py" "$VIDEOS"
python3 -B "$HERE/verify.py" "$DEV" "$PWD/results" --checkpoint --complete
~~~

Each unison scene adds nine output streams atomically. Each field trace also commits its result atomically. Rerun the same command from the same directory to resume. Use --limit 15 on the field command for one standard zero-pad trial per recording. Additional trials alternate recordings within each pad and profile group. Run verify.py with --checkpoint and without --complete to summarize an incomplete capture. A completed supplement is verified against both the old manifests and the selected archive identity. The Linux host timing is separate from on-device tuning latency.
