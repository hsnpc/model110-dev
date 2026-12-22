# Full bank and range comparison

The comparison uses the 3,247 expanded-bank clips, all ten native onset chains and the same rotated start panels as dev1. Input conditions come directly from the dev1 key table. The new host driver uses an independent player process for each batch and initializes a fresh tuner per stream. The candidate has no tracing code. Its plain output consists of the sample number, tracking flag, measured and target Hz, clarity and RMS. A second capture adds four harmonic observations for the exact streams whose plain output changed.

## Replay

Use the Python and native build dependencies in [dev1](../../v0.1.1-dev1/README.md). Keep the app and audio inputs outside the Dev tree. Run the commands from the Dev directory. Set APP, AUDIO and SCRATCH to absolute paths. SCRATCH should be a fresh directory with room for about 7 GB of working data.

```sh
export APP=/path/to/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev2/bank/run.sh
```

To reproduce the selective independent ring audit, supply the dev1 app and its native archive. The original archive was compiled with GCC 14.2 and the flags in the historical host driver. The script checks its digest to avoid attributing toolchain changes to the original program.

```sh
export BASE_APP=/path/to/InstrumentTuner110_Android_dev1
export BASE_CORE="$(mktemp -d)/core.a"
python3 tests/range/native.py --app-root "$BASE_APP" --out "$(dirname "$BASE_CORE")"
bash tests/v0.1.1-dev2/bank/run.sh rings compare
```

The scripts keep the archived score definitions. The probe table contains 10,504 trials. The 2,280 acoustic and boundary tests include real low instruments transposed to C0, altered low spectra, preset and locked routes, the simulated pickup route, and synthetic edge signals. The 1,512 extra starts belong to the original 24-source tail review and stay separate from the 69,390 main streams. The 6,240 high-register level checks include 1,560 repeats of the −42 dB chain. Controls inherited from older test scripts can use the filename v018.csv for a newly linked candidate.

## Reproducibility

- The input manifest records the unpadded float32 PCM for both rates and both gain paths. The pad column in the baseline key table gives the number of leading zero samples. To check a previous dev1 host cache as well as the inputs, set BASE_CACHE to its cache directory before running the prepare step. Each archived stream digest is checked before comparing versions.
- The main playback stage can resume under the same core digest if stopped. Keep the player, source bank and plans unchanged when reusing a workspace. If the host is shared, a positive integer in SCRATCH/lab/slots limits active players up to JOBS.
- The score and comparison steps produce a full candidate result tree in SCRATCH/results. Their paired-change table maps A to dev1 and B to dev2. The dev1 score script preserves its own historical v0.0.18 comparison columns in the regenerated runs table. The dedicated bank-pairs and changed-streams tables compare directly with dev1.
- The independent ring player writes every harmonic field in exact hexadecimal floating-point or integer form. It verifies the regular output digest on both builds before comparing the four ring records. Neither app build contains this player.
- The compact validation folder contains differences and summaries. Original and candidate judgments are paired on the same key and audio. Do not add denominator counts from different panels or count repeated starts as independent recordings.

## Inspecting pitch changes

The rings stage locates every changed stream using the two ordinary players. The independent ring player checks that exposing extra fields preserves the plain output. It compares the order, detection state, target, measured Hz, cents, amplitude, confidence and phase for all four orders on those streams. The local and excursion tables use those same paired readings.

The peaks script rechecks every new excursion above five cents with 36 and 60 ms Hann spectra at callback time and at the center of the most recent three-hop measurement. It estimates the first five orders near the note label, divides each by its order and requires two consistent peaks within five cents. Each peak needs seven cycles in the window and at least 2.5% of the maximum spectral amplitude. Values outside the excerpt, ambiguous peaks and insufficient support stay blank. A local turnaround can create a real excursion. These diagnostics measure local pitch accuracy and continuation, with no effect on the engine.

The compact tables in the delivery can be regenerated after the comparison step. Choose a fresh output folder for the tables.

```sh
python3 tests/v0.1.1-dev2/bank/export.py --source "$SCRATCH/results" --dest "$SCRATCH/compact"
```

## Auditing the P10 comparison

The default command plays the delivered app directly on all 69,390 main inputs, including the keys that were unchanged in the pilot. It requires no pilot build. The development run used the verified reduction in [the experiment notes](../../../validation/v0.1.1-dev2/pilots/README.md). The [amendment ledger](../../../validation/v0.1.1-dev2/bank/amendment.csv) stores only the exceptions. For any other exact key, the P10 and P13 output hashes are the dev1 hash from runs.csv.gz.

To validate that the delivered source preserves this reduction, run the scope check from the Dev root.

```sh
python3 tests/v0.1.1-dev2/verify_scope.py "$APP"
```

A full independent comparison with the pilot can be made from a temporary copy. This optional procedure builds the original P10 fragment only in that fresh copy and leaves the delivered files untouched. It runs the bank and range stages on P10, then audits the ledger against the two complete outputs.

```sh
export PILOT_WORK="$(mktemp -d)"
export PILOT_APP="$PILOT_WORK/app"
cp -a "$APP" "$PILOT_APP"
python3 - <<'PY'
import os
from pathlib import Path
p = Path(os.environ["PILOT_APP"]) / "app/src/main/cpp/mono/strobe.cpp"
text = p.read_text()
start = text.index("// A new direction can outrun")
end = text.index("bool MonoEngine::trebleCarrier", start)
fragment = Path("validation/v0.1.1-dev2/pilots/P10.txt").read_text()
p.write_text(text[:start] + fragment + text[end:])
PY
APP="$PILOT_APP" SCRATCH="$PILOT_WORK/host" bash tests/v0.1.1-dev2/bank/run.sh compile prepare main range score
python3 tests/v0.1.1-dev2/bank/amendment.py --pilot "$PILOT_WORK/host/results" --final "$SCRATCH/results" --out "$SCRATCH/compact" --inspect validation/v0.1.1-dev2/bank
```

The audit checks the archive digests produced with the reference GCC toolchain. It verifies the key, source identity and output hash implication on every stream. P10 and P13 are the internal build labels, and P13 is the final dev2 build.
