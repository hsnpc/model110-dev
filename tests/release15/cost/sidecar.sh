#!/usr/bin/env bash
# Compile the historical timing suite unchanged and compare both input archives.
set -eu
out="$1"
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export MODEL110_REQUIRE_FIXTURES=0 MODEL110_NO_FIXTURES=1
lib=tests/gemini/suites
for ver in v014 v015; do
    if [[ "$ver" == v014 ]]; then
        cpp="$OLD_APP/app/src/main/cpp"
        archive="$OLD_BIN/core.a"
    else
        cpp="$APP/app/src/main/cpp"
        archive="$BIN/core.a"
    fi
    g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$cpp" -I"$lib" \
        "$lib/test_v005_treble_sidecar_48k.cpp" "$archive" -o "$tmp/$ver" -lm -pthread
done
fail=0
for order in first reverse; do
    if [[ "$order" == first ]]; then
        versions=(v014 v015)
    else
        versions=(v015 v014)
    fi
    for ver in "${versions[@]}"; do
        log="$out/$order-$ver.log"
        "$tmp/$ver" >"$log" 2>&1 || fail=1
        grep '6. 48 kHz Single-Core' "$log"
    done
done
exit "$fail"
