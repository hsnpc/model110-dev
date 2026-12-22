#!/usr/bin/env bash
# Keep the original wall-clock budget and run it without competing audio workers.
set -euo pipefail
: "${APP:?Android sources}" "${CORE:?Built archive}" "${SCRATCH:?Output directory}"
suite="$(cd "$(dirname "$0")/../gemini/suites" && pwd)"
mkdir -p "$SCRATCH"
"${CXX:-g++}" -std=c++17 -O3 -Wall -Wextra -Werror -I"$APP/app/src/main/cpp" -I"$suite" \
    "$suite/test_v005_treble_sidecar_48k.cpp" "$CORE" -pthread -lm -o "$SCRATCH/sidecar"
MODEL110_NO_FIXTURES=1 MODEL110_REQUIRE_FIXTURES=0 "$SCRATCH/sidecar"
