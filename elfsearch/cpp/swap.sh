#!/bin/bash
# swap.sh : when the six runs of the old Mac queue (seeds 6001-6006, parent 63632) are done and merged, start the queue with early stopping
cd /Volumes/pics/kaggle/santa/elfsearch/cpp
while kill -0 63632 2>/dev/null; do
  n=$(grep -cE 'seed 600[1-6] ' slowmac.log)
  [ "$n" -ge 6 ] && break
  sleep 15
done
sleep 200
K=$(pgrep -P 63632); kill 63632; [ -n "$K" ] && kill $K
END=$(date -j -f '%Y-%m-%d %H:%M' '2026-12-27 05:55' +%s)
nohup python3 slowmac.py 6 3600 $END 0083,0034,0422,0633,0507,0460,0576,0232,0968,0688,0224,0745,0040,0839,0829,0754,0114,0540,0215,0502,0023,0139,0990,0322,0242,0678,0847,0108,0520 HI=5 LO=.25 SEED=7000 >> slowmac.log 2>&1 &
sleep 5; date; grep -E 'run scored|program|win ' slowmac.log | tail -14 | cut -c1-170
