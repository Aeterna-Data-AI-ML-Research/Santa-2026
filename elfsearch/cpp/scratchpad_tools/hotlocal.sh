#!/bin/bash
# hotlocal.sh : ONE finite batch on this Mac (3 nice'd processes, about 2 hours): a plain 900 s run from the live record of each puzzle that has won before
# (bw/hot_ids.txt), in groups of six; after each group every shorter set is fitted and merged (bw/takewin.py). Ends by itself.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd $S; set -- $(cat $S/bw/hot_ids.txt); : > $S/bw/hotlocal.log
while [ $# -gt 0 ]; do
  g="$1 $2 $3 $4 $5 $6"; shift; shift 2>/dev/null; shift 2>/dev/null; shift 2>/dev/null; shift 2>/dev/null; shift 2>/dev/null
  python3 -I $S/bw/kickrun.py 900 std:0.68:0:0:0 $g par=3 >> $S/bw/hotlocal.log 2>&1
  python3 -I $S/bw/takewin.py $S/bw/kick_wins.txt >> $S/bw/hotlocal.log 2>&1
done
