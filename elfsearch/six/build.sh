#!/bin/sh
set -eu
cd "$(dirname "$0")"
dir="${1:-/private/tmp/s6}"
mkdir -p "$dir"
sed '/^int main(/,$d' ../residual.cpp > "$dir/v21_core.hpp"
clang++ -I"$dir" -std=c++20 -O3 -march=native -I.. learn.cpp -o "$dir/learn"
