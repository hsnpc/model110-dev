set -e
source ./env
export JOBS=4
python3 kit/tests/v0.1.1-dev12/safety/unisons.py "$1/unisons.csv" "$PWD/app18" "$PWD/$1/core.a" > "$1/beats.log"
