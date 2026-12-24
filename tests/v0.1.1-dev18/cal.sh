set -e
source ./env
export OUT="$PWD/calproduct/score" CACHE="$PWD/calproduct/cache" SCRATCH="$PWD/calproduct/temp"
export CANDIDATE_HOME="$PWD/scratch/dev22" JOBS=3
export APP16="$PWD/app17" APP17="$PWD/app18" CORE16="$PWD/base/core.a" CORE17="$PWD/product/core.a"
mkdir -p "$OUT" "$CACHE" "$SCRATCH/dev16"
cp scratch/dev17/{composite.cpp,probe} "$SCRATCH/dev16"
cp "$DEV/validation/v0.1.1-dev17/confirmation/calibration-inputs.csv" "$OUT/"
here="$DEV/tests/v0.1.1-dev17/confirmation"
python3 "$here/calibration.py" dd5534a69e3f70db3e772904657a5bf75d78028f1359497513f015b86c69b06b
python3 "$here/calibration_summary.py"
