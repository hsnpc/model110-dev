#!/usr/bin/env bash
# Use a fresh working directory, never run in either source tree.
set -euo pipefail
export HERE=$(cd "$(dirname "$0")" && pwd)
case "${1:-}" in
    setup)
        : "${APP17:?Set APP17}" "${APP18:?Set APP18}" "${BANK:?Set BANK to the directory containing catalog.csv}"
        [[ ! -e kit && ! -e app17 && ! -e app18 && ! -e out ]]
        ln -s "$(realpath "$APP17")" app17
        ln -s "$(realpath "$APP18")" app18
        ln -s "$(realpath "$HERE/../..")" kit
        ln -s "$(realpath "$BANK")" audio
        cp "$HERE"/*.py "$HERE"/*.sh "$HERE"/{env,replay.cpp,core.mk,pitch-trial.patch} .
        mkdir -p scratch out report/transfer transfer plans
        source ./env
        bash build.sh
        exit 0;;
esac
source ./env
for task in "$@";do
    case "$task" in
    native)
        for arm in base product;do bash raw.sh "$arm";python3 realstats.py "$arm";done
        python3 panel.py product; python3 compare18.py product;;
    motion)
        for arm in base product;do
            case "$arm" in base) n=17;; product) n=22;; esac
            bash hist.sh "$n" "$arm"
            python3 evaluate.py "hist/$n"
            python3 series.py "$arm"
            python3 evaluate.py "series/$arm"
            bash fastcalls.sh "$arm"
            python3 evaluate.py "beats/$arm"
        done; python3 compare18.py 22;;
    calibration) bash cal.sh;;
    host) bash checkhost.sh;;
    private)
        : "${GUITAR_PCM:?Set GUITAR_PCM to your original 48 kHz float32 mono input}"
        for arm in base product p3 combined;do
            for pad in 0 286 572 858;do
                "$arm/runner" -66 0 0 "$pad" < "$GUITAR_PCM" > "$arm/$pad.csv"
            done
        done
        python3 personal.py base product p3 combined
        python3 matched.py
        python3 events.py
        python3 handoff.py; python3 b3.py;;
    *) echo "Unknown stage $task" >&2;exit 2;;
    esac
done
