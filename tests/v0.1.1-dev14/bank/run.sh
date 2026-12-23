#!/usr/bin/env bash
# Three-way native replay. The archived dev9 deltas supply a shared reference.
set -euo pipefail
: "${APP9:?dev9 Android project}" "${APP14:?dev14 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app9="$(realpath "$APP9")"
app14="$(realpath "$APP14")"
if [[ ! -f "$AUDIO/clips.csv" ]]; then
    python3 "$d/tests/v0.1.1-dev10/bank/expanded.py" "$AUDIO" "$root/audio"
    AUDIO="$root/audio"
fi
export AUDIO="$(realpath "$AUDIO")"
export APP9="$app9" APP14="$app14" SCRATCH="$root"
for var in APP6 APP12 APP13; do
    if [[ -n "${!var:-}" ]]; then export "$var=$(realpath "${!var}")"; fi
done
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export PYTHONPATH="$d/tests/v0.1.1-dev12/bank:$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
prev="$root/base"
next="$root/next"
common="$d/tests/v0.1.1-dev3/bank/run.sh"
if (( $# == 0 )); then set -- prepare build restore oca_base mutes9 main controls range tails score levels mutes14 oca recapture limits report; fi
for stage in "$@"; do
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
            for tag in 12 13; do
                variable="APP$tag"
                python3 tests/range/native.py --app-root "${!variable}" --out "$root/core$tag"
            done
            python3 tests/range/native.py --app-root "$app9" --out "$prev/native"
            python3 tests/range/native.py --app-root "$app14" --out "$next/native"
            ;;
        restore)
            python3 "$d/tests/v0.1.1-dev12/bank/reference.py" --root "$next" --app "$app9" \
                --audio "$AUDIO" --build "$prev/native"
            mkdir -p "$next/compact"
            python3 "$here/bass_grid.py" prepare
            ;;
        mutes9|mutes14)
            if [[ "$stage" == "mutes9" ]];then
                app="$app9"
                bin="$prev/native"
            else
                app="$app14"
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
            CORE14="$next/native/core.a" python3 "$here/ocarina.py" dev14 compare
            ;;
        main)
            python3 "$here/play.py" --root "$next" --app "$app14" --jobs "$JOBS"
            ;;
        controls|range|tails|score|levels)
            APP="$app14" SCRATCH="$next" bash "$common" "$stage"
            ;;
        recapture)
            export CORE12="${CORE12:-$root/core12/core.a}" CORE13="${CORE13:-$root/core13/core.a}"
            python3 "$here/recapture.py"
            ;;
        limits)
            export CORE13="${CORE13:-$root/core13/core.a}"
            python3 "$here/limits.py"
            python3 "$here/spot_checks.py"
            python3 "$here/plateau.py"
            ;;
        report)
            python3 "$here/pair_changes.py"
            python3 "$here/waveform.py" "$next"
            python3 "$here/compare_bank.py" "$next"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
