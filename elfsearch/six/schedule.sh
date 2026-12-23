#!/bin/sh
# Repeat the focus comparison in a separate directory. Keep frozen trials intact.
set -eu
cd "$(dirname "$0")"
dir="${1:-/private/tmp/s6}"
out="${2:-$dir/repeat}"
sh hybrid.sh "$dir"
cp "$dir/hyperwalk.cpp" "$dir/hybrid/"
clang++ -std=c++20 -march=native -O3 "$dir/hyperwalk.cpp" -o "$dir/hybrid/hyperwalk"
clang++ -std=c++20 -march=native -O3 ../residual.cpp -o "$dir/hybrid/residual"
python3 -B run.py focus "$out" --modes hw base random heuristic tree pop neural graph rl hybrid refined --build "$dir/hybrid" --time 5 --seeds 811 812 813 --workers 4
