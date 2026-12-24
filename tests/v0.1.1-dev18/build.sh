#!/usr/bin/env bash
# Call from the workspace initialized by run.sh.
set -euo pipefail
buildcore() {
    local app="$1" tag="$2"
    make -j"${JOBS:-4}" -f "$HERE/core.mk" root="$app/app/src/main/cpp" dest="$tag"
}
buildcore app17 base
buildcore app18 product
# The display experiment is compiled only for comparison. Never patch the app.
mkdir -p trial
patch --silent --batch --fuzz=0 -o trial/strobe.cpp app17/app/src/main/cpp/mono/strobe.cpp pitch-trial.patch
g++ -std=c++17 -O3 -Wall -Wextra -Werror -fno-math-errno -Iapp18/app/src/main/cpp -c trial/strobe.cpp -o trial/strobe.o
for arm in p3 combined;do
    mkdir -p "$arm"
    if [[ "$arm" == p3 ]];then ref=base;else ref=product;fi
    cp "$ref/core.a" "$arm/"
    ar rcs "$arm/core.a" trial/strobe.o
    g++ -std=c++17 -O3 -fno-math-errno -Iapp18/app/src/main/cpp replay.cpp "$arm/core.a" -o "$arm/runner"
done
