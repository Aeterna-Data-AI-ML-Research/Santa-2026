#!/bin/bash
# eqwatch.sh END_EPOCH [HOURS] [FIRST_DELAY_S] : every HOURS hours (default 6) look in ALL program tables we already hold (public poll tables of the last days,
# the PGKM16 branch tables) for NEW equal-length programs of another lineage (under 60 % of values shared with our record) and queue them on the test bench
# (mkeq1.py --go --new: bench eq1, arms n1-n3). Such starts win 24 % of standard runs; a worn record wins 0-3 %. Nothing is downloaded here.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; H=${2:-6}; NEXT=$(( $(date +%s) + ${3:-0} ))
while [ $(date +%s) -lt $1 ]; do
  if [ $(date +%s) -ge $NEXT ]; then
    O=$(cd $S && perl -e 'alarm 1800; exec @ARGV' python3 -I mkeq1.py --go --new 2>&1 | tail -1)
    echo "$(date '+%d %H:%M') $O" >> $S/night/eqwatch.log
    case "$O" in "queued 0 "*) ;; queued*) echo "$(date +%H:%M) bench: new equal-length starts of another lineage: $O" >> $S/night/chain.log;; esac
    NEXT=$(( $(date +%s) + H*3600 ))
  fi
  sleep 300
done
