set -eu
g++ -O3 -std=c++17 -I"$1/app/src/main/cpp" "$D/tests/v0.1.1-dev2/reversals/jobs.cpp" "$2" -pthread -o "$3"
