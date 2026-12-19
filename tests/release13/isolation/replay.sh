#!/usr/bin/env bash
# Run from the Dev root. Paths should be absolute.
set -euo pipefail
: "${OLD_APP:?v0.0.12 app}" "${APP:?v0.0.13 app}" "${WORK:?scratch}" "${PCM3:?2603 float32 audio}"
test ! -e "$WORK"
mkdir -p "$WORK"
suite=tests/release13/isolation
old="$OLD_APP/app/src/main/cpp"
new="$APP/app/src/main/cpp"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$WORK/base"
python3 tests/range/native.py --app-root "$APP" --out "$WORK/release"
python3 - "$PCM3" "$WORK/input.raw" <<'PY'
from pathlib import Path
import hashlib, json, sys
source = json.loads(Path("tests/release13/field/sources.json").read_text())["2603"]
pcm = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(pcm).hexdigest() != source["pcm_sha256"]:
    raise ValueError("Wrong 2603 PCM")
Path(sys.argv[2]).write_bytes(bytes(256 * 4) + pcm)
PY
probe() {
    local dir="$WORK/$1"
    local src="$2/app/src/main/cpp"
    python3 "$suite/observe.py" "$2" "$3" "$dir"
    "${CXX:-g++}" -std=c++17 -O3 -Wall -Wextra -Werror -I"$src" "$dir/band.cpp" \
        "$dir/selection.cpp" "$dir/mono_engine.cpp" "$dir/strobe.cpp" "$4" -pthread -o "$dir/band"
    "$dir/band" 48000 standard "$WORK/input.raw" mic > "$dir/band.csv" 2> "$dir/band.log"
}
probe old "$OLD_APP" "$old/mono/strobe.cpp" "$WORK/base/core.a"
probe isolated "$OLD_APP" "$new/mono/strobe.cpp" "$WORK/base/core.a"
probe final "$APP" "$new/mono/strobe.cpp" "$WORK/release/core.a"
python3 "$suite/score_isolation.py" "$WORK/old" "$WORK/isolated" "$WORK/final" "$WORK/out"
