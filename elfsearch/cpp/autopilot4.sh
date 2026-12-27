#!/bin/bash
# autopilot4.sh END_EPOCH : every few minutes merge refereed own gains from the live Kaggle logs and the Mac search; when the file got shorter,
# fetch and merge newer public programs once (pubhour.sh, one pass), record, test the notebook, then publish and submit it at once (user rule of 27 Dec 07:53)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; R=0
tot() { python3 -I $S/tools/verify.py $S/live/best.csv | sed -n 's/^VALID \([0-9]*\).*/\1/p'; }
echo "$(date +%H:%M) autopilot4 start, submitted $(cat $S/live/last_total), ready $(tot)"
while [ $(date +%s) -lt $1 ]; do
  ./livelog.sh > live_last.txt 2>/dev/null; T=$(tot); L=$(cat $S/live/last_total)
  if [ -n "$T" ] && [ "$T" -lt "$L" ] && ! pgrep -f "bash ./publish.sh" >/dev/null; then
    if [ "$T" != "$R" ]; then
      echo "$(date +%H:%M) new gain: $T (submitted $L)"; ./gain.sh > live_gain.txt 2>&1; grep -E 'recorded|NOT VALID|notebook:' live_gain.txt
      echo "$(date +%H:%M) public merge: $(./pubhour.sh $(( $(date +%s) + 2 )) 1 2>&1 | grep -E 'merged public|no shorter' | tail -1 | cut -c1-160)"; R=$(tot)
    fi
    (./publish.sh "" AUTO > live_publish.txt 2>&1; echo "$(date +%H:%M) publish: $(grep -E 'submitted|not |no gain|stopp|differs' live_publish.txt | tail -1)") &
  fi
  sleep 200
done
wait; cat live_last.txt; echo "$(date +%H:%M) autopilot4 end, submitted $(cat $S/live/last_total), ready $(tot)"
