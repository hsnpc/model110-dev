#!/usr/bin/env bash
set -euo pipefail
here="$DEV/tests/v0.1.1-dev15/safety"
export SCRATCH="$PWD/safety" OUT="$PWD/report/safety"
mkdir -p "$SCRATCH" "$OUT"
# Import replay and comparison functions, keeping paths bound to the original runner.
source <(sed -e '/^here=/d' -e '/^root=/c root="$DEV"' -e '/^if \[\[ \$# -eq 0/,$d' "$here/replay.sh")
mode="$1"
shift
case "$mode" in
    reference) replay_version 15 "$@";;
    candidate) replay_version 16 "$@";;
    compare) arms=(dev15 dev16); compare "$@";;
esac
