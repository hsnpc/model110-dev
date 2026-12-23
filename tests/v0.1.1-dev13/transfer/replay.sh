#!/usr/bin/env bash
# Pass "cache" only for historical snapshots with native streaming logs.
set -euo pipefail
: "${AUDIO:?Expanded bank}" "${WORK:?Scratch directory}" "${OUT:?Report directory}"
HERE=$(cd "$(dirname "$0")" && pwd)
TESTS=$(cd "$HERE/../.." && pwd)
OLD="$TESTS/v0.1.1-dev11/transfer"
REFLECT="$TESTS/v0.1.1-dev7/transfer/reflect.py"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 JOBS=${JOBS:-2}
export PYTHONPATH="$TESTS/release18/prestudy/utils:$TESTS/release16"
mkdir -p "$WORK" "$OUT" "$WORK/mirror"
boundary(){
    python3 "$OLD/boundary.py" capture "$WORK/boundary" "$WORK/series/dev$1/player" "$OUT/boundary" "dev$1" "$JOBS"
}
capture(){
    local v=$1 name=$2 app=APP$1 core=CORE$1
    python3 "$HERE/panel13.py" "$name" "dev$v" "$AUDIO" "$WORK" "$OUT" "${!app}" "${!core}"
}
mirror(){
    local v=$1 app=APP$1 core=CORE$1
    mkdir -p "$WORK/render$v"
    python3 "$REFLECT" --mode dev7 --app "${!app}" --core "${!core}" --audio "$AUDIO" --work "$WORK/render$v" --jobs "$JOBS"
    test ! -e "$WORK/mirror/dev$v"
    mv "$WORK/render$v/dev6" "$WORK/mirror/dev$v"
    sha256sum "${!core}" | cut -d' ' -f1 > "$WORK/mirror/dev$v/core.sha256"
}
if (( $#==0 ));then set -- render historical extension baseline series mirror unseen boundary timbre final;fi
for stage;do
    echo "Starting $stage"
    date -u
    case "$stage" in
        render)
            python3 "$OLD/boundary.py" render "$WORK/boundary" "$AUDIO" "$OUT/boundary"
            ;;
        historical)
            python3 "$OLD/multiple.py" --audio "$AUDIO" --app "$APP9" --core "$CORE9" --work "$WORK/series/dev9" --tag dev9 --out "$OUT/series" --jobs "$JOBS"
            boundary 9
            python3 "$OLD/multiple.py" --audio "$AUDIO" --app "$APP10" --core "$CORE10" --work "$WORK/series/dev10" --tag dev10 --out "$OUT/series" --jobs "$JOBS"
            boundary 10
            for v in 11 12; do
                capture "$v" series
                boundary "$v"
                capture "$v" timbre
                mirror "$v"
            done
            ;;
        cache)
            for p in series boundary timbre;do
                mkdir -p "$WORK/$p" "$OUT/$p"
                cp "$TESTS/../validation/v0.1.1-dev12/transfer/$p/plan.csv" "$OUT/$p/"
                for v in dev9 dev11 dev12;do
                    if [[ $p == timbre && $v == dev9 ]];then continue;fi
                    cp -a "$CACHE12/$p/$v" "$WORK/$p/"
                done
            done
            cp -a "$CACHE12"/boundary/dev10 "$WORK/boundary/dev10"
            cp -a "$CACHE11"/legacy/reflect/dev6 "$WORK/mirror/dev11"
            cp -a "$CACHE12"/legacy/reflect/dev6 "$WORK/mirror/dev12"
            ;;
        extension)
            capture 11 unseen
            capture 12 unseen
            ;;
        baseline)
            python3 "$HERE/paired13.py" "$WORK" "$OUT" base unseen series boundary timbre verify
            python3 "$HERE/mirror13.py" "$WORK/mirror" "$OUT/mirror" dev11 dev12
            python3 "$HERE/auth13.py" "$WORK" "$OUT" base
            python3 "$HERE/common13.py" "$WORK" "$OUT" base
            python3 "$HERE/cross13.py" "$WORK/mirror" "$OUT/mirror" "$PRIMARY11" "$PRIMARY12"
            python3 "$HERE/verify.py" "$OUT" base
            ;;
        series|timbre|unseen) capture 13 "$stage";;
        mirror) mirror 13;;
        boundary) boundary 13;;
        final)
            python3 "$HERE/paired13.py" "$WORK" "$OUT" final unseen series boundary timbre verify
            python3 "$HERE/mirror13.py" "$WORK/mirror" "$OUT/mirror" dev11 dev12 dev13
            python3 "$HERE/auth13.py" "$WORK" "$OUT" final
            python3 "$HERE/common13.py" "$WORK" "$OUT" final
            python3 "$HERE/cross13.py" "$WORK/mirror" "$OUT/mirror" "$PRIMARY11" "$PRIMARY12" "$PRIMARY13"
            python3 "$HERE/verify.py" "$OUT"
            ;;
        *) exit 2;;
    esac
    echo "Finished $stage"
done
