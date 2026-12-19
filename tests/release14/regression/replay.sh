#!/usr/bin/env bash
# Replay the frozen real recordings and checks against the v0.0.13 records.
set -euo pipefail
cd "$(dirname "$0")/../../.."
DEV=$(pwd)
HERE=tests/release14/regression
SHARED=tests/release10/regression
export APP=${APP:-"$DEV/../InstrumentTuner110_Android"}
export AUDIO=${AUDIO:-"$DEV/../InstrumentTuner110_RealAudio"}
export REGRESSION_BASE=${REGRESSION_BASE:-"$DEV/build/restored13"}
export REGRESSION_REFERENCE=13
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export JOBS=${JOBS:-2}
script="$DEV/$HERE/replay.sh"
[[ -z "${PYTHONOPTIMIZE:-}" ]] || { echo "Enable Python assertions" >&2; exit 1; }
case "${1:-}" in
    restore)
        [[ "$REGRESSION_BASE" == /* && "$(realpath -m "$REGRESSION_BASE")/" != "$DEV/validation/"* ]]
        exec python3 "$SHARED/storage.py" --archive "$DEV/validation/v013/regression" --restore "$REGRESSION_BASE" ;;
    verify)
        exec python3 "$SHARED/storage.py" --archive "$DEV/validation/v014/regression" ;;
esac
: "${OUT:?Choose a fresh scratch directory}"
: "${OLD_BIN:?Provide the v0.0.13 native build}"
: "${BIN:?Provide the candidate native build}"
[[ "$OUT" == /* && "$REGRESSION_BASE" == /* && -s "$REGRESSION_BASE/range/catalog.csv" ]]
[[ "$(realpath -m "$OUT")/" != "$DEV/validation/"* ]]
[[ "$(realpath -m "$OUT")/" != "$(realpath -m "$REGRESSION_BASE")/"* ]]
mkdir -p "$OUT"
case "${1:-}" in
    all)
        [[ ! -e "$OUT/stage-status.csv" ]]
        for stage in reference daily live poly overtones strikes edges dynamics native controlled probes audio legacy gemini summary
        do
            bash "$script" "$stage"
        done
        exec bash "$script" audit ;;
    audit)
        exec python3 "$HERE/audit.py" ;;
    preview)
        args=()
        if [[ -n "${CACHE:-}" ]]; then args+=(--cache "$CACHE/native"); fi
        exec python3 "$SHARED/high.py" "$BIN" --base "$REGRESSION_BASE" --audio "$AUDIO" \
            --jobs "$JOBS" --subset "${2:-fast}" "${args[@]}" ;;
    overlap|struck)
        exec python3 tests/release12/regression/preview.py "$1" ;;
    reference)
        command=(python3 "$SHARED/baseline.py" --base "$REGRESSION_BASE" --build "$OLD_BIN"
                 --audio "$AUDIO" --out "$OUT/v013-crosscheck.json") ;;
    native|probes)
        command=(python3 tests/release13/regression/prioritized.py "$1") ;;
    daily|live|poly|overtones|strikes|edges|dynamics|controlled|audio|legacy|gemini|summary)
        command=(bash "$SHARED/replay.sh" "$1") ;;
    *) echo "Choose restore, verify, preview, overlap, struck, a replay stage, audit or all." >&2; exit 2 ;;
esac
# Parallel schedulers may share a scratch directory. The receipt belongs to
# one stage of this run and both binaries must still match before reuse.
if [[ -d "$OUT/.workers" ]]; then
    receipt="$OUT/.workers/$1"
    exec 9>>"$receipt"
    flock 9
    if [[ -s "$receipt" ]]; then
        grep -Fxq "$1,0" "$OUT/stage-status.csv"
        sha256sum "$BIN"/{core.a,play,jobs} "$OLD_BIN"/{core.a,play,jobs} | cmp - "$receipt"
        echo "Already finished $1 for these builds"
        exit 0
    fi
fi
echo "Starting $1"
rc=0
"${command[@]}" > "$OUT/$1.log" 2>&1 || rc=$?
printf '%s,%d\n' "$1" "$rc" >> "$OUT/stage-status.csv"
if [[ "$rc" == 0 ]]; then tail -n 3 "$OUT/$1.log"; else tail -n 18 "$OUT/$1.log" >&2; fi
if [[ -n "${receipt:-}" && "$rc" == 0 ]]; then
    sha256sum "$BIN"/{core.a,play,jobs} "$OLD_BIN"/{core.a,play,jobs} >&9
fi
exit "$rc"
