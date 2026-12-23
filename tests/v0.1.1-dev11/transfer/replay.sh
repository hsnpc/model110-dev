#!/usr/bin/env bash
# Use a fresh WORK and OUT. Stage names allow individual candidate reruns.
set -euo pipefail
: "${AUDIO:?audio bank}" "${WORK:?scratch}" "${OUT:?reports}"
HERE=$(cd "$(dirname "$0")" && pwd)
TESTS=$(cd "$HERE/../.." && pwd)
OLD="$TESTS/v0.1.1-dev10/transfer"
export PYTHONPATH="$TESTS/release18/prestudy/utils:$TESTS/release16"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS=${JOBS:-2}
mkdir -p "$WORK" "$OUT"
series() {
    local ver=$1 app=APP$1 core=CORE$1
    python3 "$HERE/multiple.py" --audio "$AUDIO" --app "${!app}" --core "${!core}" \
        --work "$WORK/series/dev$ver" --tag "dev$ver" --out "$OUT/series" --jobs "$JOBS"
}
boundary() {
    local ver=dev$1
    python3 "$HERE/boundary.py" capture "$WORK/boundary" "$WORK/series/$ver/player" "$OUT/boundary" "$ver" "$JOBS"
}
legacy() {
    # Old driver slot dev10 is occupied by dev11. Only scratch contains this alias.
    APP10="$APP11" CORE10="$CORE11" OUT="$WORK/old" WORK="$WORK/legacy" bash "$OLD/replay.sh" "$@"
}
if (( $# == 0 )); then set -- baseline prepare series boundary relative crests directions candidate score levels verify posthoc report; fi
for stage;do
    date -u
    echo "$stage"
    case "$stage" in
        baseline)
            series 9
            series 10
            python3 "$HERE/measure.py" "$WORK/series" "$OUT/series" dev9 dev10
            python3 "$HERE/boundary.py" render "$WORK/boundary" "$AUDIO" "$OUT/boundary"
            boundary 9
            boundary 10
            python3 "$HERE/score_boundary.py" "$WORK/boundary" "$OUT/boundary" dev9 dev10
            ;;
        prepare)
            if [[ -n "${CACHE10:-}" ]];then
                python3 "$HERE/import_legacy.py" "$WORK/legacy" "$WORK/old" "$CACHE10"
            else
                python3 "$HERE/import_legacy.py" "$WORK/legacy" "$WORK/old"
                legacy baseline-crests directions-base relative-base base
            fi
            ;;
        series)
            series 11
            python3 "$HERE/measure.py" "$WORK/series" "$OUT/series" dev9 dev10 dev11
            ;;
        boundary)
            boundary 11
            python3 "$HERE/score_boundary.py" "$WORK/boundary" "$OUT/boundary" dev9 dev10 dev11
            python3 "$HERE/support.py" "$WORK/boundary" "$OUT/boundary"
            python3 "$HERE/spectrum.py" "$WORK/boundary" "$OUT/boundary" "$AUDIO"
            python3 "$HERE/changes.py" "$OUT/boundary"
            ;;
        relative|directions|crests|candidate|score|levels|verify|posthoc)
            legacy "$stage"
            ;;
        report)
            python3 "$HERE/compare_legacy.py" "$WORK/old" "$OUT/legacy" "$CORE11"
            python3 "$HERE/verify.py" "$OUT"
            ;;
        *) exit 2;;
    esac
done
