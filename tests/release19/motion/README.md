# MONO motion replay for v0.1.0

Set the following environment variables to absolute paths. Use a new temporary work directory outside the archives.

- `DEV` points to the development kit.
- `APP` points to the unpacked Android source.
- `AUDIO` points to InstrumentTuner110_RealAudio from the expanded v0.0.6 bank.
- `SCRATCH` receives the host build, traces and compact results.

Run `bash replay.sh` on a Linux host with GCC C++17, GNU ar, Python 3.12, libsndfile, NumPy and SciPy. The script compiles the portable Android core and reuses the historical test drivers. No Android SDK or device is required. No original recordings are written into the release.

The short panel uses paired, time-mapped control recordings for each build. The long panel uses the same frozen v0.0.17 control archive as v0.0.18. The scripts verify input hashes and keys. The output includes metric totals and per-trial differences. An increase in an error or missing count is unfavorable. Time changes should be interpreted with the event counts and the matching keys in `changes.csv`. Exact compiler and archiver identities can vary, so compare streams and numeric scores before interpreting a different build hash.

To reproduce the two Standard-mode detail tables, run the replay twice in separate scratch directories using v0.0.18 and v0.1.0. Then run `python3 detail.py "$OLD/traces" "$NEW/traces" "$NEW/results"` with `DEV` set and the two scratch directories exported as `OLD` and `NEW`. Use the same Python packages as for the main replay and set `PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"`.
