#!/usr/bin/env bash
# Run from anywhere with APP, DEV, AUDIO and SCRATCH set to absolute paths.
# Use a new SCRATCH directory outside the application and the development kit.
set -euo pipefail
: "${DEV:?Path to the Dev kit}" "${APP:?Path to Android source}"
: "${AUDIO:?Path to expanded recordings}" "${SCRATCH:?Empty work directory}"
here="$(cd "$(dirname "$0")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DEV/tests/release18/prestudy/utils:$DEV/tests/release16"
export DEV
mkdir -p "$SCRATCH"
cd "$SCRATCH"
mkdir objects
src="$APP/app/src/main/cpp"
while read -r file; do
  g++ -std=c++17 -O3 -I"$src" -c "$src/$file" -o "objects/$(basename "$file" .cpp).o"
done < <(awk '/\.cpp$/ {print $1}' "$src/core_sources.cmake")
ar rcs core.a objects/*.o
g++ -std=c++17 -O3 -I"$src" "$DEV/tests/real/play.cpp" core.a -o play
short="$DEV/tests/motion9/recorded"
long="$DEV/tests/release18/motion"
python3 "$short/run.py" --play "$PWD/play" --out rec --corpus "$AUDIO"
python3 "$short/response.py" rec
python3 "$long/panel.py" --app "$APP" --core "$PWD/core.a" --out long --audio "$AUDIO" --scratch traces --workers "${WORKERS:-3}"
python3 "$long/settle.py" --out long --scratch traces --baseline "$DEV/validation/v018/motion/v017"
python3 "$here/compare.py" "$PWD" results
