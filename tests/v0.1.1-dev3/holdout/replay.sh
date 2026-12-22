#!/usr/bin/env bash
# Recreate both captures or compare directly with the archived dev2 traces.
set -euo pipefail
: "${AUDIO:?Expanded RealAudio folder}" "${SCRATCH:?New work directory}"
here="$(cd "$(dirname "$0")" && pwd)"
dev="$(cd "$here/../../.." && pwd)"
pkg="$dev/validation/v0.1.1-dev3/holdout"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$dev/tests/release18/prestudy/utils:$dev/tests/release16"
mkdir -p "$SCRATCH"
work="$(realpath "$SCRATCH")"
out="$work/paired"
mkdir -p "$out"
python3 "$here/test_score.py"
python3 "$here/audit.py" --audio "$AUDIO" --dev2 "$pkg"
if [[ $# == 0 ]]; then
    set -- dev2 dev3 compare
fi
for stage; do
    case "$stage" in
        dev2|dev3)
            if [[ "$stage" = dev2 ]]; then
                app="${BASE_APP:?}"
                core="${BASE_CORE:?}"
            else
                app="${FINAL_APP:?}"
                core="${FINAL_CORE:?}"
            fi
            python3 "$here/capture.py" --app "$app" --audio "$AUDIO" --core "$core" \
                --work "$work/$stage" --jobs "${JOBS:-2}"
            if [[ "$stage" = dev2 ]]; then
                python3 "$here/score.py" --dev2 "$work/dev2" --out "$out"
            fi
            ;;
        compare|archived)
            old="$work/dev2"
            if [[ "$stage" = archived ]]; then old="$pkg"; fi
            python3 "$here/holdout_pair.py" --dev2 "$old" --dev3 "$work/dev3" --out "$out"
            python3 "$here/center.py" --dev2 "$old" --dev3 "$work/dev3" --out "$out"
            python3 "$here/troughs.py" --dev2 "$old" --dev3 "$work/dev3" --out "$out"
            python3 "$here/audit.py" --dev2 "$old" --out "$out"
            python3 "$here/report.py" --dev2 "$old" --out "$out"
            ;;
        *) echo "Unknown stage $stage" >&2; exit 2 ;;
    esac
done
