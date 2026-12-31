#!/bin/bash
# capshow.sh : progress of the cap test: temperature:size/smalls for every fourth trace line of each run
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; date +%H:%M
for f in 0670 0849 0335; do for m in cap free; do
  [ -f $S/sub/$f.$m.out ] || continue
  echo "$f $m: $(grep '^TR' $S/sub/$f.$m.out | awk 'NR%3==1{printf "%s:%s/sm%s ",$3,$5,$13}' | cut -c1-300)"
  grep '^E ' $S/sub/$f.$m.out | cut -c1-48
done; done
