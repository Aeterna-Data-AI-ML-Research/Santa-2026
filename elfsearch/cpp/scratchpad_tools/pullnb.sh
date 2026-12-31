#!/bin/bash
# pullnb.sh LISTFILE : pull the SOURCE of public notebooks (one ref per line) into study3/<owner>_<name>/ for reading as text. Nothing pulled is ever run.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
B=$(ls -d ~/Library/Python/*/bin | head -1)
K=$B/kaggle
mkdir -p $S/study3
while read r; do
  [ -z "$r" ] && continue
  n=$(echo "$r" | tr '/' '_')
  d=$S/study3/$n
  mkdir -p "$d"
  perl -e 'alarm 60; exec @ARGV' "$K" kernels pull "$r" -p "$d" >/dev/null 2>&1
  f=$(ls "$d" | grep -v '^\._' | head -1)
  z=$(du -k "$d/$f" 2>/dev/null | cut -f1)
  echo "$n $f ${z}K"
done < "$1"
