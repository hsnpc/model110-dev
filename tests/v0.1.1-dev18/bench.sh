set -e
source ./env
dir="$DEV/tests/gemini/suites"
for tag in base product;do
  g++ -std=c++17 -O3 -Wall -Wextra -Werror -Iapp18/app/src/main/cpp -I"$dir" "$dir/test_v005_treble_sidecar_48k.cpp" "$tag/core.a" -o "$tag/bench" -lm -pthread
done
if [ "${1:-}" = build ];then exit;fi
export MODEL110_REQUIRE_FIXTURES=0 MODEL110_NO_FIXTURES=1
for tag in base product;do "$tag/bench" >"$tag/idle.log" 2>&1 || tail -4 "$tag/idle.log";done
