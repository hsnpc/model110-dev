#!/usr/bin/env bash
# Three-way native replay. The archived dev9 deltas supply a shared reference.
set -euo pipefail
: "${APP9:?dev9 Android project}" "${APP15:?dev15 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app9="$(realpath "$APP9")"
app15="$(realpath "$APP15")"
if [[ ! -f "$AUDIO/clips.csv" ]]; then
    python3 "$d/tests/v0.1.1-dev10/bank/expanded.py" "$AUDIO" "$root/audio"
    AUDIO="$root/audio"
fi
export AUDIO="$(realpath "$AUDIO")"
export APP9="$app9" APP15="$app15" SCRATCH="$root"
for var in APP6 APP13 APP14; do
    if [[ -n "${!var:-}" ]]; then export "$var=$(realpath "${!var}")"; fi
done
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export PYTHONPATH="$d/tests/v0.1.1-dev12/bank:$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
prev="$root/base"
next="$root/next"
common="$d/tests/v0.1.1-dev3/bank/run.sh"
if (( $# == 0 )); then set -- prepare build restore oca_base mutes9 preflight main controls range tails score levels mutes15 oca recapture limits report; fi
for stage in "$@"; do
    # A live host may rebalance auxiliary workers between complete stages.
    export JOBS="${JOBS_DEFAULT:=$JOBS}"
    case "$stage" in
        tails|controls|oca|mutes15)
            if [[ -r "$root/aux-jobs" ]]; then
                read -r JOBS < "$root/aux-jobs"
                [[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || exit 2
            fi
            export TAIL_WORKERS="$JOBS"
            ;;
    esac
    case "$stage" in
        prepare)
            APP="$app9" SCRATCH="$prev" bash "$common" prepare
            mkdir -p "$next/lab" "$next/results"
            ln -s "$prev/lab/pcm" "$next/lab/pcm"
            cp "$prev/results/inputs.csv.gz" "$next/results/"
            python3 tests/range8/cache.py --audio "$AUDIO" --cache "$next/work/cache" \
                --plan "$d/validation/v016/range/range/probes.csv" --jobs "$JOBS"
            ;;
        build)
            for tag in 13 14; do
                variable="APP$tag"
                python3 tests/range/native.py --app-root "${!variable}" --out "$root/core$tag"
            done
            python3 tests/range/native.py --app-root "$app9" --out "$prev/native"
            python3 tests/range/native.py --app-root "$app15" --out "$next/native"
            ;;
        restore)
            python3 "$d/tests/v0.1.1-dev12/bank/reference.py" --root "$next" --app "$app9" \
                --audio "$AUDIO" --build "$prev/native"
            mkdir -p "$next/compact"
            python3 "$here/bass_grid.py" prepare
            ;;
        mutes9|mutes15)
            if [[ "$stage" == "mutes9" ]];then
                app="$app9"
                bin="$prev/native"
            else
                app="$app15"
                bin="$next/native"
            fi
            python3 "$here/mutes.py" "dev${stage#mutes}" --root "$next" --core "$bin/core.a" --app "$app" --jobs "$JOBS"
            ;;
        oca_base)
            : "${APP6:?dev6 Android project}"
            python3 tests/range/native.py --app-root "$APP6" --out "$root/dev6"
            CORE6="$root/dev6/core.a" CORE9="$prev/native/core.a" python3 "$here/ocarina.py" dev6 dev9 baseline
            ;;
        oca)
            CORE15="$next/native/core.a" python3 "$here/ocarina.py" dev15 compare
            ;;
        preflight)
            export CORE13="${CORE13:-$root/core13/core.a}" CORE14="${CORE14:-$root/core14/core.a}"
            python3 "$here/test_windows.py"
            python3 "$here/strobe_sample.py" dev14
            python3 "$here/strobe_sample.py" dev13
            python3 "$here/alignments.py" "$next" --baseline
            ;;
        main)
            python3 "$here/play.py" --root "$next" --app "$app15" --jobs "$JOBS"
            ;;
        controls|range|tails|score|levels)
            APP="$app15" SCRATCH="$next" bash "$common" "$stage"
            ;;
        recapture)
            export CORE13="${CORE13:-$root/core13/core.a}" CORE14="${CORE14:-$root/core14/core.a}"
            python3 "$here/recapture.py"
            ;;
        limits)
            export CORE14="${CORE14:-$root/core14/core.a}"
            python3 "$here/limits.py"
            PYTHONPATH="$here:$PYTHONPATH" python3 - <<'PYTHON'
from pathlib import Path
import os
import spot_checks
import plateau
root=Path(os.environ['SCRATCH'])/'next'
players=[root/'limits'/name/'trace'for name in ('APP14','APP15')]
spot_checks.run(root,players)
plateau.examine(root,players)
PYTHON
            python3 "$here/upper.py"
            ;;
        report)
            python3 "$here/pair_changes.py"
            python3 "$here/waveform.py" "$next"
            python3 "$here/compare_bank.py" "$next"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
