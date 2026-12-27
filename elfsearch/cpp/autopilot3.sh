#!/bin/bash
# autopilot3.sh END_EPOCH : merge refereed gains from the live Kaggle logs and the Mac search and record them, but HOLD own gains:
# the notebook is published and submitted only when pubhour.sh has merged a shorter public program (flag live/pub_pending), and then with all held own gains;
# before each submission tools/pubbest.py checks that no public file is shorter than ours (so the notebook is the best public one, alone or tied)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; R=0; F=$S/live/pub_pending; H=0
tot() { python3 -I $S/tools/verify.py $S/live/best.csv | sed -n 's/^VALID \([0-9]*\).*/\1/p'; }
echo "$(date +%H:%M) autopilot3 start, submitted $(cat $S/live/last_total), ready $(tot)"
while [ $(date +%s) -lt $1 ]; do
  ./livelog.sh > live_last.txt 2>/dev/null; T=$(tot); L=$(cat $S/live/last_total)
  if [ -n "$T" ] && [ "$T" -lt "$L" ] && ! pgrep -f "bash ./publish.sh" >/dev/null; then
    if [ "$T" != "$R" ]; then sleep 60; ./gain.sh > live_gain.txt 2>&1; grep -E 'recorded|NOT VALID|notebook:' live_gain.txt; R=$(tot); fi
    if [ -f $F ]; then
      C=$(cat $F); PB=$(cd $S && nice -n 10 python3 -I tools/pubbest.py $S/live/best.csv $S/poll 2>&1 | tail -1); B=$(python3 -c "import json;print(json.load(open('$S/live/pubbest.json'))['best_total'])"); echo "$(date +%H:%M) check: $PB"
      if [ -z "$B" ] || [ "$(tot)" -gt "$B" ]; then echo "$(date +%H:%M) not submitting: a public file is shorter than ours, waiting for the next merge"; sleep 200; continue; fi
      (./publish.sh "" AUTO > live_publish.txt 2>&1; echo "$(date +%H:%M) publish: $(grep -E 'submitted|not |no gain|stopp|differs' live_publish.txt | tail -1)"; grep -q submitted live_publish.txt && [ "$(cat $F 2>/dev/null)" = "$C" ] && rm -f $F) &
    elif [ "$H" != "$R" ]; then H=$R; echo "$(date +%H:%M) holding $R (submitted $L) until the next public merge"; fi
  fi
  sleep 200
done
wait; cat live_last.txt; echo "$(date +%H:%M) autopilot3 end, submitted $(cat $S/live/last_total), ready $(tot), public flag $([ -f $F ] && echo set || echo clear)"
