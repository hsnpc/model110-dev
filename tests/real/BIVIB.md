# BiVib acquisition and indexing

**Status.** The recording host refused access (HTTP 403) during this evaluation. The downloader was exercised with mock metadata and local byte streams. The indexer was exercised on temporary synthetic WAV files following the published naming scheme. No BiVib recording or benchmark result is included. A successful dry run does not establish that the network, archives or local files are available.

## Source and scope

Stefano Papetti, Federico Avanzini and Federico Fontana, [BiVib, Zenodo record 2573232](https://doi.org/10.5281/zenodo.2573232). Consult the record and the [authors’ publication, sections 2.3–2.4 and Table 1](https://www.mdpi.com/2076-3417/9/5/914) for recording conditions, file organization and use terms. The publication specifies CC BY-NC-SA 4.0 for the data. Check that the planned use is covered before downloading or distributing recordings or excerpts. Keep local audio and generated excerpts outside public source control.

The recording sets are Yamaha Disklavier grand and upright pianos with three lid positions each. All six complete binaural sets would yield 5,280 files, each set containing 88 keys at ten velocities. The paper describes onset trimming. File time zero cannot establish physical key-to-sound delay. The name labels a key and a MIDI velocity interval. The key name alone cannot establish the measured pitch to a fraction of a cent.

## Obtain the archives

Run from the development kit root. The default command is an offline list. The second command reads Zenodo metadata and checks existing parts, without downloading archives. Only the third command requests audio archives.

~~~sh
python3 tests/real/bivib.py
python3 tests/real/bivib.py --group upright --check
python3 tests/real/bivib.py --group upright --fetch
~~~

Use `--group grand` for the grand or `--group both` for both. The default group is both. The script expects 22 upright and 26 grand volumes. The complete archives total about 33.1 GB. Allow a further 65 GB or more for full extraction, plus room for derived clips. The downloader checks free space for pending compressed parts only, with 256 MiB headroom.

The default archive directory is `recordings/bivib/parts`. Use `--parts DIR` to change it. The script verifies the record ID, DOI, part sizes and Zenodo MD5 digests. Valid existing volumes are reused. Each missing or damaged volume is fetched to a temporary file and installed only after validation. On failure rerun the command. Individual failed volumes restart from byte zero. Check mode lists pending files without fetching them. It is an inventory, not a completeness assertion.

Once every part is verified, use 7-Zip to extract from the first volume of each selected group. Keep each group of split volumes together. The script does not extract archives. For example, to extract the upright with the command-line version of 7-Zip, run

~~~sh
7z x recordings/bivib/parts/Upright.7z.001 -orecordings/bivib/extracted
~~~

Alternatively, download all required volumes for the selected piano from the pinned Zenodo page, then extract locally. Indexing itself is fully offline.

## Prepare input for the tuner

~~~sh
python3 tests/real/bivib.py --index recordings/bivib/extracted --group upright --strict
python3 tests/real/prepare.py recordings/bivib/manifest.csv --out recordings/bivib/prepared
python3 tests/real/measure.py --corpus recordings/bivib/prepared --out build/real-upright
~~~

The indexer uses Python's standard library. Python 3.12+ also supports PCM in WAVE_FORMAT_EXTENSIBLE containers. The separate preparation step requires NumPy, SciPy and SoundFile. Use the same evaluation options as the comparison dataset when running the tuner.

- Only stereo, 96 kHz, 24-bit PCM WAVs under a `binaural` directory and a documented piano/lid subdirectory are indexed. Vibration and room impulse responses are excluded. Expected labels are `grand-open`, `grand-closed`, `grand-removed`, `upright-open`, `upright-closed` and `upright-semi-open`. Check the extraction layout against the paper if no rows are found.
- The file `A4_100_110.wav` maps to MIDI 69 and recorded velocity 100. The upper endpoint 110 describes the sampler mapping. Sharp and flat spellings are accepted. Channel 0 uses the left ear. The manifest retains each WAV's SHA-256 and a path relative to the CSV, with no preselected crop.
- `--strict` requires ten distinct recorded velocities per key for all three lids of each requested piano. Omit it for a deliberately partial index and inspect the reported coverage. Duplicates and out-of-range labels are rejected. The indexer cannot verify the provenance of arbitrary files copied into an extracted directory.
- `--out PATH.csv` sets a different index path. Reusing a path replaces the previous manifest. The resulting `clips.csv` is the input to the common evaluation workflow. Report each piano and lid configuration separately to distinguish an octave error from a change in the recording environment.
