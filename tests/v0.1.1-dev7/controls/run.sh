#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
D=$(cd "$here/../../.." && pwd)
mkdir -p "$WORK" "$OUT"
for i in ${ARMS:-6 7}; do
    var=APP$i
    export APP="${!var}"
    var=CORE$i
    core="${!var}"
    export BIN="$(dirname "$core")"
    for suite in bass swells;do
        options=()
        if [[ $suite == bass ]];then options+=(--blind);fi
        python3 "$here/$suite.py" --app "$APP" --core "$core" "${options[@]}" --out "$WORK/$suite$i.csv" --jobs "${JOBS:-1}"
    done
    arm="$WORK/dev$i"
    APP="$APP" CORE="$core" SCRATCH="$arm" bash "$D/tests/v0.1.1-dev2/motion/replay.sh" controls
done
for suite in bass swells; do
    python3 "$here/$suite.py" --base "$WORK/${suite}6.csv" --candidate "$WORK/${suite}7.csv" --out "$OUT/$suite.csv"
done
for suite in mix pairs identity;do python3 "$here/$suite.py" "$WORK/dev6" "$WORK/dev7" "$OUT";done
