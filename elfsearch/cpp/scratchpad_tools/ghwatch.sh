#!/bin/bash
# ghwatch.sh END_EPOCH [HOURS] : every HOURS hours (default 12) run one check of the public repository PGKM16/2026santakaggle (ghpoll.py: new commits ->
# download the changed program tables, referee, merge shorter programs as public gains; the submit loop publishes them). User, 30 Dec 19:30:
# "add a timer to check every 12 hours if the git repo got updated and if there are merges we can do with the new updates".
# The clock is checked every 5 minutes, so a sleeping Mac only delays a check.
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; H=${2:-12}; NEXT=$(( $(date +%s) + H*3600 ))
echo "$(date '+%d %H:%M') timer started: a check every $H hours, first at $(date -r $NEXT '+%d %H:%M')" >> $S/night/ghwatch.log
while [ $(date +%s) -lt $1 ]; do
  if [ $(date +%s) -ge $NEXT ]; then
    (cd $S && perl -e 'alarm 3000; exec @ARGV' python3 -I ghpoll.py >> $S/night/ghwatch.log 2>&1)
    NEXT=$(( $(date +%s) + H*3600 ))
  fi
  sleep 300
done
