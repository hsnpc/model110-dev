#!/usr/bin/env bash
# Replay transfer tests in new WORK and OUT directories.
set -euo pipefail
: "${AUDIO:?Expanded recording bank}" "${WORK:?Scratch directory}" "${OUT:?Result directory}"
HERE=$(cd "$(dirname "$0")" && pwd)
TESTS=$(cd "$HERE/../.." && pwd)
OLD="$TESTS/v0.1.1-dev11/transfer"
PREV="$TESTS/v0.1.1-dev13/transfer"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS=${JOBS:-2}
export PYTHONPATH="$TESTS/release18/prestudy/utils:$TESTS/release16"
mkdir -p "$WORK" "$OUT" "$WORK/mirror"
boundary(){
    python3 "$OLD/boundary.py" capture "$WORK/boundary" "$WORK/series/dev$1/player" "$OUT/boundary" "dev$1" "$JOBS"
}
capture(){
    local app=APP$1 core=CORE$1
    python3 "$PREV/panel13.py" "$2" "dev$1" "$AUDIO" "$WORK" "$OUT" "${!app}" "${!core}"
}
mirror(){
    local v=$1 app=APP$1 core=CORE$1
    test ! -e "$WORK/mirror/dev$v"
    mkdir -p "$WORK/render$v"
    python3 "$TESTS/v0.1.1-dev7/transfer/reflect.py" --mode dev7 --app "${!app}" --core "${!core}" --audio "$AUDIO" --work "$WORK/render$v" --jobs "$JOBS"
    sha256sum "${!core}" | cut -d' ' -f1 > "$WORK/render$v/dev6/core.sha256"
    mv "$WORK/render$v/dev6" "$WORK/mirror/dev$v"
}
score(){
    local builds=(13 14) versions=(dev13 dev14) primary=("$PRIMARY13" "$PRIMARY14") options=(base)
    if [[ $1 == final ]];then
        builds+=(15)
        versions+=(dev15)
        primary+=("$PRIMARY15")
        options=()
    fi
    python3 "$HERE/mirror15.py" "$WORK/mirror" "$OUT/mirror" "${versions[@]}"
    python3 "$HERE/cross15.py" "$WORK/mirror" "$OUT/mirror" "${primary[@]}"
    python3 "$HERE/hold15.py" score "${builds[@]}"
    python3 "$HERE/steps15.py" "$WORK" "$OUT" "${versions[@]}"
    python3 "$HERE/paired15.py" "$WORK" "$OUT" "$1" series unseen reserve branch boundary timbre fresh release verify
    python3 "$HERE/common15.py" "$WORK" "$OUT" "$1"
    python3 "$HERE/auth15.py" "$WORK" "$OUT" "$1"
    python3 "$HERE/compare15.py" "$OUT" "${options[@]}"
    python3 "$HERE/handoff15.py" "$WORK" "$OUT" "$1"
    python3 "$HERE/subset15.py" "$OUT" "$1"
    python3 "$HERE/vibrato15.py" "$WORK" "$OUT" "$1"
    python3 "$HERE/verify.py" "$OUT" "${options[@]}"
}
if (( $#==0 ));then set -- render historical extension baseline inspect14 mirror series unseen boundary timbre branch hold reserve new final inspect15;fi
for stage;do
    echo "Starting $stage"
    date -u
    case "$stage" in
        render)
            python3 "$OLD/boundary.py" render "$WORK/boundary" "$AUDIO" "$OUT/boundary"
            ;;
        historical)
            for v in 13 14; do
                for panel in series unseen timbre;do capture "$v" "$panel";done
                boundary "$v"
                mirror "$v"
                python3 "$HERE/../.."/v0.1.1-dev14/transfer/reserve.py "$v"
                python3 "$HERE/../.."/v0.1.1-dev14/transfer/branch14.py "$v"
                python3 "$HERE/hold15.py" capture "$v"
            done
            ;;
        cache)
            for p in series boundary timbre unseen mirror reserve branch hold;do
                mkdir -p "$WORK/$p" "$OUT/$p"
                if [[ $p != mirror && $p != hold ]];then cp "$TESTS/../validation/v0.1.1-dev14/transfer/$p/plan.csv" "$OUT/$p/";fi
                for v in dev13 dev14;do
                    test ! -e "$WORK/$p/$v"
                    cp -aL "$CACHE14/$p/$v" "$WORK/$p/"
                done
            done
            ;;
        extension) python3 "$HERE/plateau15.py" 13 14
            python3 "$HERE/exposure15.py";;
        baseline)
            score base
            (cd "$OUT" && find . -type f \( -name 'plan.csv' -o -name 'exposure.csv' -o -name 'baseline-*' \) -print0 | sort -z | xargs -0 sha256sum > baseline.sha256)
            (cd "$OUT" && sha256sum release/before-vibrato*.csv > vibrato.sha256)
            ;;
        series|timbre|unseen) capture 15 "$stage";;
        mirror) mirror 15;;
        boundary) boundary 15;;
        reserve) python3 "$TESTS/v0.1.1-dev14/transfer/reserve.py" 15;;
        branch) python3 "$TESTS/v0.1.1-dev14/transfer/branch14.py" 15;;
        hold) python3 "$HERE/hold15.py" capture 15;;
        new) python3 "$HERE/plateau15.py" 15;;
        final) score final
            python3 "$HERE/deltas15.py" "$OUT" write
            python3 "$HERE/late15.py";;
        inspect14)
            python3 "$HERE/arbitration15.py" 14
            python3 "$HERE/interrupt15.py" 14
            python3 "$HERE/verify_arbitration.py" "$OUT" base write
            ;;
        inspect15)
            python3 "$HERE/arbitration15.py" 15
            python3 "$HERE/interrupt15.py" 15
            python3 "$HERE/verify_arbitration.py" "$OUT" write
            ;;
        *) exit 2;;
    esac
    echo "Finished $stage"
done
