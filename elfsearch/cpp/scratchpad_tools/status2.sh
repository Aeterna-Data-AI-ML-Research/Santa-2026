#!/bin/bash
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; T=/Volumes/pics/kaggle/CASMI/tmp/claude-501/-Volumes-pics-kaggle-santa/ace1fa66-8dd6-433f-b3e8-7b9a49f1283f/tasks; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
date; echo "ready $(python3 -I $S/tools/verify.py $S/live/best.csv | tail -1) submitted $(cat $S/live/last_total) count $(cat $S/live/sub_count_d26)"
echo AUTO; grep -E 'publish|new gain|public merge|recorded' $T/b68d88gf7.output $T/bhvxmo12m.output | cut -d: -f2- | tail -8 | cut -c1-230
echo MAC; grep -E 'seed 19[0-9]{3}' slowmac.log | cut -c1-135; grep -B1 -A4 'end -' slowmac.log | grep 'kaggle win' | tail -5
for q in 1 2 3 4; do echo "s$q"; grep -E '^run|^WIN' $S/live/logs/s$q.txt | cut -c1-105; python3 - $S/live/logs/s$q.txt <<'P'
import sys,re
d={}
for m in re.finditer(r'trace (scored_\d+) (\d+) s ([\d.]+) above record ([+-][\d.]+)',open(sys.argv[1]).read()): d[m[1]]=(m[2],m[3],m[4])
print('  latest:',' | '.join(f'{k[-4:]} {v[0]} s{v[1]} {v[2]}' for k,v in d.items()))
P
done; uptime
