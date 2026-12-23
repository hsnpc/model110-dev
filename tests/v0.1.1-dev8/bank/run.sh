#!/usr/bin/env bash
# Recreate the grouped dev7 vs dev8 bank study in a dedicated temporary folder.
set -euo pipefail
: "${APP7:?dev7 Android project}" "${APP8:?dev8 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app7="$(realpath "$APP7")"
app8="$(realpath "$APP8")"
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
if (( $# == 0 )); then set -- prepare build restore mutes7 main controls range tails score levels mutes8 assess; fi
for stage in "$@"; do
    case "$stage" in
        prepare)
            APP="$app7" SCRATCH="$prev" bash "$common" prepare
            mkdir -p "$next/lab" "$next/results"
            ln -s "$prev/lab/pcm" "$next/lab/pcm"
            cp "$prev/results/inputs.csv.gz" "$next/results/"
            python3 tests/range8/cache.py --audio "$AUDIO" --cache "$next/work/cache" \
                --plan "$d/validation/v016/range/range/probes.csv" --jobs "$JOBS"
            ;;
        build)
            python3 tests/range/native.py --app-root "$app7" --out "$prev/native"
            python3 tests/range/native.py --app-root "$app8" --out "$next/native"
            ;;
        restore)
            python3 "$here/reference.py" --root "$next" --app "$app7" \
                --audio "$AUDIO" --build "$prev/native"
            ;;
        mutes7|mutes8)
            if [[ "$stage" == "mutes7" ]];then
                app="$app7"
                bin="$prev/native"
            else
                app="$app8"
                bin="$next/native"
            fi
            python3 "$here/mutes.py" "dev${stage: -1}" --root "$next" --core "$bin/core.a" --app "$app" --jobs "$JOBS"
            ;;
        spot)
            python3 "$here/spot.py" --app7 "$app7" --app8 "$app8" --pcm "$next/lab/pcm" \
                --bank "$next/base/bank" --base "$prev/native/core.a" --core "$next/native/core.a" \
                --out "$root/spot" --jobs "$JOBS"
            ;;
        main|controls|range|tails|score|levels)
            APP="$app8" SCRATCH="$next" bash "$common" "$stage"
            ;;
        assess)
            python3 "$here/assess.py" --root "$next" --base-app "$app7" --app "$app8" \
                --base-core "$prev/native/core.a" --jobs "$JOBS"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
