#!/bin/bash
# auto_main.sh : publish the verified main notebook as soon as Kaggle has a free slot, then referee its output and submit that version
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
for i in $(seq 1 300); do
  O=$(python3 notebook/make_notebook.py --minutes 2 --push --allow-public 2>&1); V=$(echo "$O" | sed -n 's/.*Kernel version \([0-9]*\) successfully pushed.*/\1/p')
  [ -n "$V" ] && break
  echo "$O" | grep -q "session count" || { echo "$O" | tail -4; echo "push stopped for another reason"; exit 1; }
  sleep 60
done
[ -z "$V" ] && { echo "no free slot"; exit 1; }
date; echo "$O" | grep -E "visibility|latest score|successfully"; sleep 75; $S/tools/submit_nb.sh $V 80; date
