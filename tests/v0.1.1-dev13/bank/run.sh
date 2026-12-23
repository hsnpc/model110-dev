#!/usr/bin/env bash
# Recreate the grouped dev9 vs dev13 bank study in a dedicated temporary folder.
set -euo pipefail
: "${APP9:?dev9 Android project}" "${APP13:?dev13 Android project}"
: "${AUDIO:?Expanded recording directory}" "${SCRATCH:?empty bank scratch directory}"
here="$(cd "$(dirname "$0")" && pwd)"
d="$(cd "$here/../../.." && pwd)"
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
app9="$(realpath "$APP9")"
app13="$(realpath "$APP13")"
if [[ ! -f "$AUDIO/clips.csv" ]]; then
    python3 "$d/tests/v0.1.1-dev10/bank/expanded.py" "$AUDIO" "$root/audio"
    AUDIO="$root/audio"
fi
export AUDIO="$(realpath "$AUDIO")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 JOBS="${JOBS:-4}"
export PYTHONPATH="$d/tests/v0.1.1-dev12/bank:$d/tests/release18/prestudy/utils:$d/tests/release16"
cd "$d"
prev="$root/base"
next="$root/next"
common="$d/tests/v0.1.1-dev3/bank/run.sh"
if (( $# == 0 )); then set -- prepare build restore oca_base mutes9 main controls range tails score levels mutes13 oca assess receipt; fi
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
            python3 tests/range/native.py --app-root "$app13" --out "$next/native"
            ;;
        restore)
            python3 "$d/tests/v0.1.1-dev12/bank/reference.py" --root "$next" --app "$app9" \
                --audio "$AUDIO" --build "$prev/native"
            mkdir -p "$next/compact"
            python3 "$here/bass_grid.py" prepare
            ;;
        mutes9|mutes13)
            if [[ "$stage" == "mutes9" ]];then
                app="$app9"
                bin="$prev/native"
            else
                app="$app13"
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
            CORE13="$next/native/core.a" python3 "$here/ocarina.py" dev13 compare
            ;;
        main)
            python3 "$here/play.py" --root "$next" --app "$app13" --jobs "$JOBS"
            ;;
        controls|range|tails|score|levels)
            APP="$app13" SCRATCH="$next" bash "$common" "$stage"
            ;;
        receipt)
            python3 "$here/receipt.py"
            python3 "$here/three_versions.py" "$next/compact"
            python3 "$here/pair_changes.py"
            python3 "$here/muted_tail.py"
            python3 "$here/signals.py" "$next"
            python3 "$here/direction.py" "$next"
            if [[ -n "${CORE11:-}" && -n "${CORE12:-}" ]]; then
                python3 "$here/changed_rings.py"
                python3 "$here/direct.py" "$next/compact"
            fi
            if [[ -e "$next/boundary-baseline.csv" ]]; then
                cp "$next/boundary-baseline.csv" "$next/compact/"
            else
                cp validation/v0.1.1-dev11/bank/boundary-baseline.csv "$next/compact/"
            fi
            ;;
        assess)
            python3 "$here/assess.py" --root "$next" --base-app "$app9" --app "$app13" \
                --base-core "$prev/native/core.a" --jobs "$JOBS"
            python3 "$here/bass_grid.py" compare
            python3 "$here/boundary_steps.py" "$next"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
