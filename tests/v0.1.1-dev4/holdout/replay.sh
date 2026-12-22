#!/usr/bin/env bash
# Reproduce the real-recording comparisons in a new scratch directory.
set -euo pipefail
: "${SCRATCH:?set an output directory}" "${AUDIO:?set the expanded bank root}"
here="$(cd "$(dirname "$0")" && pwd)"
dev="$(cd "$here/../../.." && pwd)"
prev="$dev/tests/v0.1.1-dev3/holdout"
export PYTHONPATH="$dev/tests/release18/prestudy/utils:$dev/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$SCRATCH"
root="$(realpath "$SCRATCH")"
python3 "$here/check.py"
if [[ $# -eq 0 ]]; then
    set -- baseline3 confirm3 baseline4 confirm4 compare historical
fi
for stage in "$@"; do
    case "$stage" in
        baseline3|confirm3|baseline4|confirm4)
            build="${stage: -1}"
            panel="${stage%?}"
            if [[ "$build" == 3 ]];then
                app="${BASE_APP:?}"
                core="${BASE_CORE:?}"
            else
                app="${FINAL_APP:?}"
                core="${FINAL_CORE:?}"
            fi
            python3 "$here/trials.py" --app "$app" --core "$core" --audio "$AUDIO" \
                --panel "$panel" --work "$root/$panel/dev$build"
            ;;
        compare)
            for panel in baseline confirm; do
                python3 "$here/pair.py" --base "$root/$panel/dev3" --new "$root/$panel/dev4" \
                    --out "$root/export/$panel"
            done
            ;;
        historical)
            python3 "$here/prior.py" restore --base "$root/old/dev3"
            python3 "$prev/capture.py" --app "${FINAL_APP:?}" --core "${FINAL_CORE:?}" --audio "$AUDIO" \
                --work "$root/old/dev4" --jobs "${JOBS:-1}"
            python3 "$here/prior.py" compare --base "$root/old/dev3" --new "$root/old/dev4" \
                --out "$root/export/historical"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
if [[ -e "$root/export/confirm/summary.csv" && -e "$root/export/historical/streams.csv.gz" ]]; then
    python3 "$here/audit.py" "$root/export"
fi
