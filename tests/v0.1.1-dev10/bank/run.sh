#!/usr/bin/env bash
# Recreate the grouped dev9 vs dev10 bank study in a dedicated temporary folder.
set -euo pipefail
: "${APP9:?dev9 Android project}" "${APP10:?dev10 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app9="$(realpath "$APP9")"
app10="$(realpath "$APP10")"
if [[ ! -f "$AUDIO/clips.csv" ]]; then
    python3 "$here/expanded.py" "$AUDIO" "$root/audio"
    AUDIO="$root/audio"
fi
export AUDIO="$(realpath "$AUDIO")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
prev="$root/base"
next="$root/next"
common="$d/tests/v0.1.1-dev3/bank/run.sh"
if (( $# == 0 )); then set -- prepare build restore observer oca_base mutes9 main controls range tails score levels mutes10 oca assess receipt; fi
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
            python3 tests/range/native.py --app-root "$app10" --out "$next/native"
            ;;
        restore)
            python3 "$here/reference.py" --root "$next" --app "$app9" \
                --audio "$AUDIO" --build "$prev/native"
            mkdir -p "$next/compact"
            python3 "$here/bass_grid.py" prepare
            ;;
        observer)
            python3 "$here/observer.py"
            ;;
        mutes9|mutes10)
            if [[ "$stage" == "mutes9" ]];then
                app="$app9"
                bin="$prev/native"
            else
                app="$app10"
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
            CORE10="$next/native/core.a" python3 "$here/ocarina.py" dev10 compare
            ;;
        main|controls|range|tails|score|levels)
            APP="$app10" SCRATCH="$next" bash "$common" "$stage"
            ;;
        receipt)
            python3 "$here/receipt.py"
            ;;
        assess)
            python3 "$here/assess.py" --root "$next" --base-app "$app9" --app "$app10" \
                --base-core "$prev/native/core.a" --jobs "$JOBS"
            python3 "$here/bass_grid.py" compare
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
