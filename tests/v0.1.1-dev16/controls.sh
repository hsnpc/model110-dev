#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
src="$HERE/../v0.1.1-dev15/controls"
out="$DEV/validation/v0.1.1-dev16/controls"
mkdir -p "$out"
for name in bass swells; do
    flags=()
    if [[ $name == bass ]];then flags=(--blind);fi
    for v in 15 16;do
        a=APP$v; l=CORE$v
        python3 "$src/$name.py" --app "${!a}" --core "${!l}" "${flags[@]}" --out "$out/$name$v.csv" --jobs 1
    done
    python3 "$src/$name.py" --base "$out/${name}15.csv" --candidate "$out/${name}16.csv" --out "$out/$name.csv"
done
# Historical scorer uses versioned slots in its column names.
for csv in "$out"/{bass,swells}{,-extended,-frames}.csv; do
    if [[ -f $csv ]]; then sed -i '1s/dev15/dev16/g;1s/dev14/dev15/g' "$csv"; fi
done
