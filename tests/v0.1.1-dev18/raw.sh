set -e
source ./env
python3 driver.py "$1" "$1"
cp "scratch/dev$1/probe" "$1"/probe
python3 native.py "$1" > "$1"/real.log
