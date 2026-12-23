#!/usr/bin/env bash
# Stage names can also be invoked separately.
set -euo pipefail
: "${AUDIO:?audio bank}" "${WORK:?scratch}" "${OUT:?reports}"
HERE=$(cd "$(dirname "$0")" && pwd)
TESTS=$(cd "$HERE/../.." && pwd)
PREV="$TESTS/v0.1.1-dev11/transfer"
export PYTHONPATH="$TESTS/release18/prestudy/utils:$TESTS/release16"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS=${JOBS:-2}
mkdir -p "$WORK" "$OUT"
timbre() {
    local label="$1" app="APP$1" core="CORE$1"
    python3 "$HERE/timbre.py" "dev$label" "${!app}" "${!core}" "$AUDIO" "$WORK/timbre" "$OUT/timbre"
}
if (( $# == 0 ));then set -- baseline timbre boundary series authenticate relative directions crests candidate score levels verify posthoc report;fi
for stage; do
    date -u
    echo "Start $stage"
    case "$stage" in
        baseline)
            if [[ -z "${CACHE11:-}" ]]; then
                CACHE11="$WORK/reference11"
                WORK="$CACHE11" OUT="$WORK/previous" bash "$PREV/replay.sh" baseline series boundary
            fi
            bash "$PREV/replay.sh" prepare
            python3 "$HERE/prepare.py" "$CACHE11" "$WORK" "$OUT" "$AUDIO"
            timbre 10
            timbre 11
            python3 "$HERE/overlap.py" "$AUDIO" "$OUT/timbre"
            python3 "$HERE/check_capture.py" "$WORK" dev10 dev11
            python3 "$HERE/timbre_score.py" "$WORK/timbre" "$OUT/timbre" dev10 dev11
            for set in series boundary; do python3 "$HERE/score.py" "$WORK" "$OUT" "$set" dev10 dev11;done
            ;;
        timbre)
            timbre 12
            python3 "$HERE/timbre_score.py" "$WORK/timbre" "$OUT/timbre" dev10 dev11 dev12
            ;;
        boundary)
            python3 "$PREV/boundary.py" capture "$WORK/boundary" "$WORK/timbre/dev12/player" "$OUT/boundary" dev12 "$JOBS"
            python3 "$HERE/score.py" "$WORK" "$OUT" boundary dev10 dev11 dev12
            python3 "$HERE/support.py" "$WORK/boundary" "$OUT/boundary"
            python3 "$HERE/spectrum.py" "$WORK/boundary" "$OUT/boundary" "$AUDIO"
            ;;
        series)
            python3 "$HERE/series.py" "$WORK" "$OUT" "$AUDIO"
            python3 "$HERE/score.py" "$WORK" "$OUT" series dev10 dev11 dev12
            python3 "$HERE/local.py" "$WORK" "$OUT"
            ;;
        authenticate)
            python3 "$HERE/check_capture.py" "$WORK" dev12
            ;;
        relative|directions|crests|candidate|score|levels|verify|posthoc)
            # The older runner assigns its second engine to a provisional tag.
            APP11="$APP12" CORE11="$CORE12" bash "$PREV/replay.sh" "$stage"
            ;;
        report)
            python3 "$HERE/legacy.py" "$WORK" "$OUT/legacy" "$CORE12"
            python3 "$HERE/changes.py" "$WORK" "$OUT/legacy"
            python3 "$HERE/effects.py" "$WORK" "$OUT/legacy"
            python3 "$HERE/verify.py" "$OUT"
            ;;
        *) exit 2;;
    esac
    echo "Passed $stage"
done
