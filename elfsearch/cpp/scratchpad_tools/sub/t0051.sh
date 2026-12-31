#!/bin/bash
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
J=$(pgrep -P 85146 | head -1); [ -n "$J" ] && kill -STOP $J
cd /Volumes/pics/kaggle/santa/elfsearch/cpp
python3 $S/sub/slack2.py 150 $S/sub/sched2 48 0051
SCHED_W=20 python3 $S/sub/slack2.py 150 $S/sub/sched2 48 0051
python3 $S/sub/slack2.py 150 ./sched 48 0051
[ -n "$J" ] && kill -CONT $J
echo done
