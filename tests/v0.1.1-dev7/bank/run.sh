#!/usr/bin/env bash
# Recreate the grouped dev6 vs dev7 bank study in a dedicated temporary folder.
set -euo pipefail
: "${APP6:?dev6 Android project}" "${APP7:?dev7 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app6="$(realpath "$APP6")"
app7="$(realpath "$APP7")"
export AUDIO="$(realpath "$AUDIO")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export PYTHONPATH="$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
prev="$root/base"
next="$root/next"
common="$d/tests/v0.1.1-dev3/bank/run.sh"
if (( $# == 0 )); then set -- prepare build restore main controls range tails score levels assess; fi
for stage in "$@"; do
    case "$stage" in
        prepare)
            APP="$app6" SCRATCH="$prev" bash "$common" prepare
            mkdir -p "$next/lab" "$next/results"
            ln -s "$prev/lab/pcm" "$next/lab/pcm"
            cp "$prev/results/inputs.csv.gz" "$next/results/"
            python3 tests/range8/cache.py --audio "$AUDIO" --cache "$next/work/cache" \
                --plan "$d/validation/v016/range/range/probes.csv" --jobs "$JOBS"
            ;;
        build)
            python3 tests/range/native.py --app-root "$app6" --out "$prev/native"
            python3 tests/range/native.py --app-root "$app7" --out "$next/native"
            ;;
        restore)
            python3 "$here/reference.py" --root "$next" --app "$app6" \
                --audio "$AUDIO" --build "$prev/native"
            ;;
        spot)
            python3 "$here/spot.py" --app6 "$app6" --app7 "$app7" --pcm "$next/lab/pcm" \
                --bank "$next/base/bank" --base "$prev/native/core.a" --core "$next/native/core.a" \
                --out "$root/spot" --jobs "$JOBS"
            ;;
        main|controls|range|tails|score|levels)
            APP="$app7" SCRATCH="$next" bash "$common" "$stage"
            ;;
        assess)
            python3 "$here/assess.py" --root "$next" --base-app "$app6" --app "$app7" \
                --base-core "$prev/native/core.a" --jobs "$JOBS"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
