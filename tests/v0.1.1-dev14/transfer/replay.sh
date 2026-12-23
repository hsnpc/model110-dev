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
    local builds=(12 13) versions=(dev12 dev13) primary=("$PRIMARY12" "$PRIMARY13") options=(base)
    if [[ $1 == final ]];then
        builds+=(14)
        versions+=(dev14)
        primary+=("$PRIMARY14")
        options=()
    fi
    python3 "$HERE/mirror14.py" "$WORK/mirror" "$OUT/mirror" "${versions[@]}"
    python3 "$HERE/cross14.py" "$WORK/mirror" "$OUT/mirror" "${primary[@]}"
    python3 "$HERE/hold14.py" score "${builds[@]}"
    python3 "$HERE/steps14.py" "$WORK" "$OUT" "${versions[@]}"
    python3 "$HERE/paired14.py" "$WORK" "$OUT" "$1" series unseen reserve branch boundary timbre verify
    python3 "$HERE/common14.py" "$WORK" "$OUT" "$1"
    python3 "$HERE/auth14.py" "$WORK" "$OUT" "$1"
    python3 "$HERE/compare14.py" "$OUT" "${options[@]}"
    python3 "$HERE/verify.py" "$OUT" "${options[@]}"
}
if (( $#==0 ));then set -- render historical extension baseline mirror series unseen boundary timbre branch hold reserve final;fi
for stage;do
    echo "Starting $stage"
    date -u
    case "$stage" in
        render)
            python3 "$OLD/boundary.py" render "$WORK/boundary" "$AUDIO" "$OUT/boundary"
            ;;
        historical)
            for v in 12 13; do
                for panel in series unseen timbre;do capture "$v" "$panel";done
                boundary "$v"
                mirror "$v"
            done
            ;;
        cache)
            for p in series boundary timbre unseen mirror;do
                mkdir -p "$WORK/$p" "$OUT/$p"
                if [[ $p != mirror ]];then cp "$TESTS/../validation/v0.1.1-dev13/transfer/$p/plan.csv" "$OUT/$p/";fi
                for v in dev12 dev13;do
                    test ! -e "$WORK/$p/$v"
                    cp -aL "$CACHE13/$p/$v" "$WORK/$p/"
                done
            done
            ;;
        extension)
            for file in reserve branch14;do python3 "$HERE/$file.py" 12 13;done
            python3 "$HERE/hold14.py" capture 12 13
            ;;
        baseline) score base;;
        series|timbre|unseen) capture 14 "$stage";;
        mirror) mirror 14;;
        boundary) boundary 14;;
        reserve) python3 "$HERE/reserve.py" 14;;
        branch) python3 "$HERE/branch14.py" 14;;
        hold) python3 "$HERE/hold14.py" capture 14;;
        final) score final;;
        *) exit 2;;
    esac
    echo "Finished $stage"
done
