#!/bin/bash
# ghwatch2.sh END_EPOCH FIRST_EPOCH [HOURS] : every HOURS hours (default 12, first at FIRST_EPOCH) check three public repositories for new program tables:
# PGKM16/2026santakaggle (ghpoll.py; user, 30 Dec) and ppx16/santa2026-engines + codzze/santa-2026-elf-calculator (ghmore.py; user, 1 Jan: "Yes, add both").
# Data files only; shorter programs are refereed and merged as public gains, the submit loop publishes them. A failed check is tried again after 30 minutes, once.
# The clock is checked every 5 minutes, so a sleeping Mac only delays a check.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; H=${3:-12}; NEXT=$2; L=$S/night/ghwatch.log
echo "$(date '+%d %H:%M') timer for three repositories started: every $H hours, next at $(date -r $NEXT '+%d %H:%M')" >> $L
one(){ (cd $S && perl -e 'alarm 3000; exec @ARGV' python3 -I "$@" >> $L 2>&1); }
while [ $(date +%s) -lt $1 ]; do
  if [ $(date +%s) -ge $NEXT ]; then
    one ghpoll.py
    one ghmore.py --go || { sleep 1800; one ghmore.py --go; }
    NEXT=$(( $(date +%s) + H*3600 ))
  fi
  sleep 300
done
