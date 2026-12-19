#!/usr/bin/env bash
# Linux x86-64 developer check. A separate instrumented binary never ships.
set -eu
: "${APP:?Path to the Android project}"
: "${BIN:?Path to the corresponding completed host build}"
here=$(cd "$(dirname "$0")" && pwd)
dev=$(cd "$here/../../.." && pwd)
core="$APP/app/src/main/cpp"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
flags=(-std=c++17 -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -no-pie "-I$core")
mapfile -t names < <(python3 -c 'import json,sys;print(*json.load(open(sys.argv[1]))["core_files"],sep="\n")' "$BIN/build.json")
# The MONO transition unit was added in v0.0.11. Verify the build
# manifest against the supplied source tree for either version.
PYTHONPATH="$dev/tests" python3 - "$core" "$BIN/build.json" <<'CHECK'
import json, sys
from pathlib import Path
from gemini.run_suites import core_sources
if core_sources(Path(sys.argv[1])) != json.loads(Path(sys.argv[2]).read_text())['core_files']:
    raise SystemExit("Mismatched build and application source lists")
CHECK
for name in "${names[@]}"; do
    "${CXX:-g++}" "${flags[@]}" -c "$core/$name" -o "$work/${name//\//_}.o"
done
"${CXX:-g++}" "${flags[@]}" "$here/probe.cpp" "$work"/*.o -pthread -o "$work/probe"
"${CXX:-g++}" "${flags[@]}" "$dev/tests/real/play.cpp" "$work"/*.o -pthread -o "$work/play"
export ASAN_OPTIONS="detect_leaks=${DETECT_LEAKS:-1}:halt_on_error=1"
export UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for rate in 44100 48000; do
    PYTHONPATH="$here/../thirds" python3 -c "from thirds import pcm;pcm(351,$rate,'swell').tofile('$work/test.f32')"
    "$work/probe" "$rate" "$work/test.f32" > /dev/null
done
python3 "$here/../bass/entry.py" --play "$work/play" --out "$work/entry.csv"
python3 "$here/../thirds/thirds.py" --play "$work/play" --jobs 1 --out "$work/thirds" >/dev/null
echo "PASS instrumented lifecycle, 48 sub-bass entries and 144 third-partial cases"
