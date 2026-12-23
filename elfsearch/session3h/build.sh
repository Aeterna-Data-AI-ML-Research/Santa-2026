#!/bin/sh
set -eu
cd "$(dirname "$0")"
d=/private/tmp/elf-3h
mkdir -p "$d"
test "$(shasum -a 256 /private/tmp/s6/hyperwalk.cpp | cut -d ' ' -f 1)" = c305934dcd3b72ca25cbac22875a396039ca3aa223a3930c6b3124b9f48b02b5
sed '/^int main(/,$d' ../residual.cpp > "$d/v21_core.hpp"
sed '/^int main(/,$d' ../six/learn.cpp > "$d/learn_core.hpp"
clang++ -DWITH_HYPERWALK -std=c++20 -O3 -march=native -I"$d" -I../six -I/private/tmp/s6 evolve.cpp -o "$d/engine.new"
mv "$d/engine.new" "$d/engine"
