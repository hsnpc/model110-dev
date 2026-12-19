#!/usr/bin/env bash
# Run from the Dev root after replay.sh. The reference scorer writes to its
# input directory, so copy the frozen reference before invoking it.
set -euo pipefail
: "${OLD_APP:?v0.0.12 app}" "${APP:?v0.0.13 app}" "${WORK:?scratch}" "${AUDIO:?corpus}"
old="$OLD_APP/app/src/main/cpp"
new="$APP/app/src/main/cpp"
out="$WORK/motion"
mkdir "$out"
test "$(ar t "$WORK/base/core.a" | sed -n '20p')" = core_19.o
cp "$new/mono/strobe.cpp" "$out/candidate.cpp"
"${CXX:-g++}" -std=c++17 -O3 -Wall -Wextra -Werror -I"$old" -c "$out/candidate.cpp" -o "$out/candidate.o"
cp "$WORK/base/core.a" "$out/candidate.a"
ar d "$out/candidate.a" core_19.o
ar rs "$out/candidate.a" "$out/candidate.o"
"${CXX:-g++}" -std=c++17 -O3 -I"$old" tests/real/play.cpp "$out/candidate.o" \
    "$WORK/base/core.a" -pthread -o "$out/candidate"
syn=tests/motion9/synthetic
rec=tests/motion9/recorded
ref=validation/v009/motion
python3 "$syn/beat_holdout.py" --app-root "$OLD_APP" --core-lib "$out/candidate.a" --out "$out/candidatehold"
python3 "$syn/run.py" --app-root "$OLD_APP" --core-lib "$out/candidate.a" --out "$out/candidatesyn"
python3 "$rec/run.py" --corpus "$AUDIO" --play "$out/candidate" --out "$out/candidaterec"
cp -r "$ref/recorded009" "$out/refrec"
python3 "$rec/response.py" "$out/refrec" "$out/candidaterec"
python3 tests/release13/isolation/score_motion.py "$out" "$WORK/out"
