set -e
source ./env
export JOBS=${NWORK:-5}
python3 driver.py $1 $2
python3 kit/tests/v0.1.1-dev16/render.py $1:hist > $2/hist.log
python3 kit/tests/v0.1.1-dev16/regression/response.py reverse $1 >>$2/hist.log
