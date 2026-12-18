#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
if (( $# < 1 || $# > 2 )); then
    echo "Usage: bash replay.sh CPP_DIR [CANDIDATE_CPP_DIR]" >&2
    exit 2
fi
runs=()
if (( $# == 2 )); then
    python3 "$here/run_suites.py" "$1" replay/baseline
    runs+=(replay/baseline)
    shift
fi
python3 "$here/run_suites.py" "$1" replay/candidate
runs+=(replay/candidate)
python3 "$here/summary.py" "${runs[@]}" | tee replay/summary.txt
