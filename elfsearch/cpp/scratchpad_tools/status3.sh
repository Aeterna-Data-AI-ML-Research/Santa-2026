#!/bin/bash
# night status: submit loop, Mac runs, farm, crossover, live Kaggle logs, leaderboard
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
date; echo "ready $(python3 -I $S/tools/verify.py $S/live/best.csv | tail -1) submitted $(cat $S/live/last_total) count $(cat $S/live/sub_count_d26)"
echo LOOPS; pgrep -fl 'autopilot5|pubwatch.sh|nightchain|fillgap3.sh 17984298|farmkeep|farm_master' | cut -c1-52 | sort -k3 -u
echo AUTO; grep -E 'publish|new gain|recorded|shorter public' $S/night/autopilot.log $S/night/pubwatch.log | cut -d: -f2- | tail -6 | cut -c1-200
echo CHAIN; tail -3 $S/night/chain.log | cut -c1-200
echo MAC; grep -E 'seed 2[2-9][0-9]{3}' slowmac.log | tail -${MACN:-12} | cut -c1-150; grep -h 'kaggle win\|mac win' slowmac.log $S/night/macfill.log 2>/dev/null | tail -4 | cut -c1-120
echo XOVER; tail -6 $S/night/xover5.log 2>/dev/null | cut -c1-200
echo FARM; curl -s -m 5 "http://127.0.0.1:8766/status?t=$(cat $S/farm/token)"; grep -E ' run | fit ' $S/farm/farm.log | tail -5 | cut -c1-170
for q in 1 2 3 4; do echo "s$q"; grep -E '^WIN' $S/live/logs/s$q.txt | cut -c1-105; python3 -I - $S/live/logs/s$q.txt <<'P'
import sys,re
d={}
for m in re.finditer(r'trace (scored_\d+) (\d+) s ([\d.]+) above record ([+-][\d.]+)',open(sys.argv[1]).read()): d[m[1]]=(m[2],m[3],m[4])
print('  latest:',' | '.join(f'{k[-4:]} {v[0]} s{v[1]} {v[2]}' for k,v in d.items()))
P
done; uptime | sed 's/.*load/load/'
