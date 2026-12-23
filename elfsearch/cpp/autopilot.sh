#!/bin/bash
# autopilot.sh HHMM : until that time, merge refereed gains from the live Kaggle logs and the Mac search, record them, and publish + submit from the main notebook
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp; R=0
tot() { python3 -I $S/tools/verify.py $S/live/best.csv | sed -n 's/^VALID \([0-9]*\).*/\1/p'; }
echo "$(date +%H:%M) autopilot start, submitted $(cat $S/live/last_total), ready $(tot)"
public() { false; }   # the user decided on 23 December to keep the main notebook public, so uploads are never held back
H=0
while [ $(date +%H%M) -lt $1 ]; do
  ./livelog.sh > live_last.txt 2>/dev/null; T=$(tot); L=$(cat $S/live/last_total)
  if [ -n "$T" ] && [ "$T" -lt "$L" ] && [ "$T" != "$R" ]; then
    sleep 120; ./gain.sh; R=$(tot)
    if public; then echo "$(date +%H:%M) HOLDING $R: the main notebook is public"; continue; fi
    if ! pgrep -f "bash ./publish.sh" >/dev/null; then (./publish.sh "" AUTO > live_publish.txt 2>&1; echo "$(date +%H:%M) publish: $(grep -E 'submitted|not |no gain|stopp|differs' live_publish.txt | tail -1)") & fi
  elif [ -n "$T" ] && [ "$T" -lt "$L" ] && ! public && ! pgrep -f "bash ./publish.sh" >/dev/null; then (./publish.sh "" AUTO > live_publish.txt 2>&1; echo "$(date +%H:%M) publish again: $(grep -E 'submitted|not |no gain|stopp|differs' live_publish.txt | tail -1)") & fi
  sleep 300
done
wait; cat live_last.txt; echo "$(date +%H:%M) autopilot end, submitted $(cat $S/live/last_total), ready $(tot)"
