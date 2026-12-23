#!/usr/bin/env bash
# Recreate the grouped dev9 vs dev11 bank study in a dedicated temporary folder.
set -euo pipefail
: "${APP9:?dev9 Android project}" "${APP11:?dev11 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app9="$(realpath "$APP9")"
app11="$(realpath "$APP11")"
if [[ ! -f "$AUDIO/clips.csv" ]]; then
    python3 "$d/tests/v0.1.1-dev10/bank/expanded.py" "$AUDIO" "$root/audio"
    AUDIO="$root/audio"
fi
export AUDIO="$(realpath "$AUDIO")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
prev="$root/base"
next="$root/next"
common="$d/tests/v0.1.1-dev3/bank/run.sh"
if (( $# == 0 )); then set -- prepare build restore oca_base mutes9 main controls range tails score levels mutes11 oca assess receipt; fi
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
            python3 tests/range/native.py --app-root "$app9" --out "$prev/native"
            python3 tests/range/native.py --app-root "$app11" --out "$next/native"
            ;;
        restore)
            python3 "$here/reference.py" --root "$next" --app "$app9" \
                --audio "$AUDIO" --build "$prev/native"
            mkdir -p "$next/compact"
            python3 "$here/bass_grid.py" prepare
            ;;
        mutes9|mutes11)
            if [[ "$stage" == "mutes9" ]];then
                app="$app9"
                bin="$prev/native"
            else
                app="$app11"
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
            CORE11="$next/native/core.a" python3 "$here/ocarina.py" dev11 compare
            ;;
        main|controls|range|tails|score|levels)
            APP="$app11" SCRATCH="$next" bash "$common" "$stage"
            ;;
        receipt)
            python3 "$here/receipt.py"
            python3 "$here/three_versions.py" "$next/compact"
            ;;
        assess)
            python3 "$here/assess.py" --root "$next" --base-app "$app9" --app "$app11" \
                --base-core "$prev/native/core.a" --jobs "$JOBS"
            python3 "$here/bass_grid.py" compare
            python3 "$here/boundary_steps.py" "$next"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
