# Reproducing the 0.1.1-dev14 comparison

[Summary](../../validation/v0.1.1-dev14/README.md) · [Engineering decisions](../../docs/v0.1.1-dev14/DEVELOPMENT.md) · [Offline explorer](../../validation/v0.1.1-dev14/index.html)

## Verify the archived evidence without audio

Extract the Dev ZIP and work in its InstrumentTuner110_Dev folder. The standard-library verifier accepts the exact AppOnly archive as an optional argument. Use Python 3.10 or newer with assertions enabled. The separate viewer check uses Node.js.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev14/checksums.sha256
python3 -B tests/v0.1.1-dev14/verify_report.py ../InstrumentTuner110_Android_v0.1.1-dev14_AppOnly.zip
node tests/v0.1.1-dev14/check_viewer.cjs validation/v0.1.1-dev14/index.html
~~~

These commands verify the payload and recount measurements from the archived tables. The offline explorer embeds the data. Its automated checks exercise an in-memory DOM at two widths. No recording, Android SDK or network request is needed for this review.

## Native replay

Use Linux, a C++17 compiler, GNU binutils, Python, NumPy, SciPy, libsndfile, Bash and Node.js. Exact native and stream hash checks require the original numerical toolchain. Consult [the build record](../../validation/v0.1.1-dev14/build/README.md). Point each APP variable at an unpacked source directory containing app/build.gradle. The expanded audio bank includes catalog.csv, sources.csv and the original audio. Use a fresh directory for scratch captures. Replaying all starts can take substantial time and disk space.

~~~bash
export PROJECTS="$(cd .. && pwd)"
for v in 6 9 12 13 14
do
    export "APP$v=$PROJECTS/dev$v/InstrumentTuner110_Android"
done
export AUDIO="$PROJECTS/InstrumentTuner110_RealAudio"
export SCRATCH="$(mktemp -d)" JOBS=4
runner=tests/v0.1.1-dev14/replay.sh
bash "$runner" build baseline candidate offsets controls isolation
bash "$runner" offgrid transfer safety bank viewer sanitize
bash "$runner" host timing
~~~

Start each individual stage with the same environment. The primary stage builds archives for the supplied projects. Baselines for dev12 and dev13 are scored before the candidate. The runner uses a fresh capture path. The archived evaluation used retained input-verified baseline traces where available and regenerated the added panels. Historical anchors include dev9 for the legacy start grid and dev6 and dev9 for the full-bank replay. The separate guides describe cached replay, individual stages, and the evidence retained in the published report.

- [Acquisition, reference range and natural motion](bank/README.md)
- [Reversals, matched holds, pause and transfer tests](transfer/README.md)
- [Beating, partial competition and modulation](safety/README.md)

For repeatability run the elapsed-time budget without competing workloads. Run the Android Gradle task in a separate working copy. The source check expects a clean project with its packaged local.properties and without local build caches.

## Scoring

[pair.py](pair.py) verifies PCM identifiers, output hashes, control alignment and all non-pitch columns. It uses the long-stop scorer and historical reference shared with previous versions. [persistence.py](persistence.py) measures the same sample positions after dev13 arrival and changes the duration and tolerance of the departure rule. [outcomes.py](outcomes.py) groups the results by actual commanded sign, family, recording, setting and trajectory. [references.py](references.py) compares the historical reference with the untreated dev13 recording and a spectral guide. The columns better and worse compare dev14 with dev13 for every version row in the same group.

[offsets.py](offsets.py) covers the 74 original departures on nine starts, with dev13 captured first. [reflected_starts.py](reflected_starts.py) covers the 178 opposite-sign departures using the same nine fractions of one hop and common dev13 controls. It rechecks the PCM and stream hash for each default start. [align_compare.py](align_compare.py) also compares the earlier 324-start panel. A fresh unshifted control is required for each starting position. Historical counts can change when the reference changes. Each table uses one reference for all three builds.

[grid_starts.py](grid_starts.py) checks the three off-grid recordings with pitch edits. It captures seven streams for each of two routes at nine alignments on each build. Every fresh control uses the same start as the adjusted recording. The script verifies the original stream hashes before comparing response metrics.

[clamp_check.py](clamp_check.py) removes the dev13 observation clamp in a temporary build. [ablation.py](ablation.py) checks ten configurations on the edited real signals. [state.py](state.py) replays changed inputs in arbitrary blocks and interrupts each track before, at and after corrections. [sanitized_paths.py](sanitized_paths.py) adds fixed targets, preset and pickup routes for the original-sign edits. These scripts preserve the original project and replace objects only in temporary archives.

## Optional private recordings

The field stage expects the three 48 kHz float files listed in [field.sha256](../../validation/v0.1.1-dev14/build/field.sha256). The older stage expects the 12 file stems in [older.csv](../../validation/v0.1.1-dev14/controls/older.csv) with a .f32 extension. The private recordings and other audio inputs are excluded from the source and evidence packages.

~~~bash
export FIELD_PCM=/absolute/path/to/three/recordings
export OLD_PCM=/absolute/path/to/twelve/recordings
bash "$runner" field older
~~~
