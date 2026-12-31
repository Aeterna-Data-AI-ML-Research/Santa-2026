#!/bin/bash
# autopilot6.sh END_EPOCH : as autopilot5, but the seconds between submissions are read from scratchpad live/gap (default 600), so the pace can be changed while it runs
# autopilot5.sh END_EPOCH : (as autopilot4, plus MINGAP seconds between submissions, default 1500, so the submission budget lasts the night)
# autopilot4.sh END_EPOCH : every few minutes merge refereed own gains from the live Kaggle logs and the Mac search; when the file got shorter,
# fetch and merge newer public programs once (pubhour.sh, one pass), record, test the notebook, then publish and submit it at once (user rule of 27 Dec 07:53)
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; R=0
late() { [ $(date +%s) -ge 1798416000 ]; }   # after 02:00 on 28 Dec the user allows another 80 submissions
cap() { cat $S/live/cap 2>/dev/null || echo 160; };   # 31 Dec: the allowance is read from scratchpad live/cap (250 since the user added 90 on 31 Dec)
 gap() { cat $S/live/gap 2>/dev/null || echo 600; }   # seconds between submissions, so each budget lasts its part of the night
tot() { python3 -I $S/tools/verify.py $S/live/best.csv | sed -n 's/^VALID \([0-9]*\).*/\1/p'; }
echo "$(date +%H:%M) autopilot6 start, submitted $(cat $S/live/last_total), ready $(tot)"
while [ $(date +%s) -lt $1 ]; do
  ./livelog.sh > live_last.txt 2>/dev/null; T=$(tot); L=$(cat $S/live/last_total)
  if [ -n "$T" ] && [ "$T" -lt "$L" ] && ! pgrep -f "bash ./publish.sh" >/dev/null && [ $(( $(date +%s) - $(cat $S/live/last_pub_time 2>/dev/null || echo 0) )) -ge $(gap) ] && [ $(cat $S/live/sub_count_d26) -lt $(cap) ]; then
    if [ "$T" != "$R" ]; then
      echo "$(date +%H:%M) new gain: $T (submitted $L)"; ./gain.sh > live_gain.txt 2>&1; grep -E 'recorded|NOT VALID|notebook:' live_gain.txt
      echo "$(date +%H:%M) public merge: $(./pubhour.sh $(( $(date +%s) + 2 )) 1 2>&1 | grep -E 'merged public|no shorter' | tail -1 | cut -c1-160)"; R=$(tot)
    fi
    date +%s > $S/live/last_pub_time
    (./publish.sh "" AUTO > live_publish.txt 2>&1; echo "$(date +%H:%M) publish: $(grep -E 'submitted|not |no gain|stopp|differs' live_publish.txt | tail -1)") &
  fi
  sleep 200
done
wait; cat live_last.txt; echo "$(date +%H:%M) autopilot6 end, submitted $(cat $S/live/last_total), ready $(tot)"
