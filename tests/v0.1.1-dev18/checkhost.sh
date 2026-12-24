set -e
source ./env
python3 kit/tests/verify.py --app-root app18 --out product/host --core-lib product/core.a --jobs 3 >product/host.log 2>&1
tail -4 product/host.log
