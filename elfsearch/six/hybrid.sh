#!/bin/sh
set -eu
cd "$(dirname "$0")"
src="${1:-/private/tmp/s6}"
test "$(shasum -a 256 "$src/hyperwalk.cpp" | cut -d ' ' -f 1)" = c305934dcd3b72ca25cbac22875a396039ca3aa223a3930c6b3124b9f48b02b5
mkdir -p "$src/hybrid"
sed '/^int main(/,$d' ../residual.cpp > "$src/v21_core.hpp"
clang++ -I"$src" -std=c++20 -O3 -march=native -I.. -I"$src" -DWITH_HYPERWALK learn.cpp -o "$src/hybrid/learn"
