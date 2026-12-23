set -euo pipefail
L=$R/dev8/panel
python3 "$N/audit.py" --base "$L" --audio "$AUDIO" --out "$O/baseline"
python3 "$N/persistence.py" "$O/baseline"
mkdir -p "$R/baseline"
(cd "$R/baseline"; python3 "$N/survey.py")
python3 "$N/trace.py" --base "$L" --app "$APP8" --core "$CORE8" --audio "$AUDIO" --out "$O/baseline" --jobs 2
