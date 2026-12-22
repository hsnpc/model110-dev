#!/bin/bash
set -euo pipefail
: "${SRC:?Set SRC to the absolute path of app/src/main/cpp}"
mkdir -p tmp
sed -n '/^const char\* modeToJson/,/^inline float applySmoothPreGainBlock/{ /^inline float applySmoothPreGainBlock/!p; }' "$SRC/android_jni_bridge.cpp" > tmp/serialize.hpp
awk '/\.cpp$/{print $1}' "$SRC/core_sources.cmake" | xargs -P 3 -n1 bash -c 'g++ -O2 -I"$SRC" -std=c++17 -c "$SRC/$0" -o "tmp/${0//\//_}.o"'
g++ -O2 -Itmp -I"$SRC" -std=c++17 capture_tones.cpp tmp/*.cpp.o -pthread -o tmp/tones
for i in {0..4};do tmp/tones "$i" > "tmp/$i.jsonl"; done
