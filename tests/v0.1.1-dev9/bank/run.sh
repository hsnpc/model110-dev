#!/usr/bin/env bash
# Recreate the grouped dev8 vs dev9 bank study in a dedicated temporary folder.
set -euo pipefail
: "${APP8:?dev8 Android project}" "${APP9:?dev9 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app8="$(realpath "$APP8")"
app9="$(realpath "$APP9")"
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
if (( $# == 0 )); then set -- prepare build restore oca_base mutes8 main controls range tails score levels mutes9 oca assess receipt; fi
for stage in "$@"; do
    case "$stage" in
        prepare)
            APP="$app8" SCRATCH="$prev" bash "$common" prepare
            mkdir -p "$next/lab" "$next/results"
            ln -s "$prev/lab/pcm" "$next/lab/pcm"
            cp "$prev/results/inputs.csv.gz" "$next/results/"
            python3 tests/range8/cache.py --audio "$AUDIO" --cache "$next/work/cache" \
                --plan "$d/validation/v016/range/range/probes.csv" --jobs "$JOBS"
            ;;
        build)
            python3 tests/range/native.py --app-root "$app8" --out "$prev/native"
            python3 tests/range/native.py --app-root "$app9" --out "$next/native"
            ;;
        restore)
            python3 "$here/reference.py" --root "$next" --app "$app8" \
                --audio "$AUDIO" --build "$prev/native"
            ;;
        mutes8|mutes9)
            if [[ "$stage" == "mutes8" ]];then
                app="$app8"
                bin="$prev/native"
            else
                app="$app9"
                bin="$next/native"
            fi
            python3 "$here/mutes.py" "dev${stage: -1}" --root "$next" --core "$bin/core.a" --app "$app" --jobs "$JOBS"
            ;;
        oca_base)
            : "${APP6:?dev6 Android project}"
            python3 tests/range/native.py --app-root "$APP6" --out "$root/dev6"
            CORE6="$root/dev6/core.a" CORE8="$prev/native/core.a" python3 "$here/ocarina.py" dev6 dev8 baseline
            ;;
        oca)
            CORE9="$next/native/core.a" python3 "$here/ocarina.py" dev9 compare
            ;;
        main|controls|range|tails|score|levels)
            APP="$app9" SCRATCH="$next" bash "$common" "$stage"
            ;;
        observe|priority|finish|receipt)
            # Optional staged order for the same complete native replay.
            case "$stage" in
                observe) STAGE_BATCHES=1417 python3 "$here/stage.py" ;;
                priority) python3 "$here/resume.py" ;;
                finish) python3 "$here/finish.py" ;;
                receipt) python3 "$here/receipt.py" ;;
            esac
            ;;
        assess)
            python3 "$here/assess.py" --root "$next" --base-app "$app8" --app "$app9" \
                --base-core "$prev/native/core.a" --jobs "$JOBS"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
