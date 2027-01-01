#!/bin/bash
# daychain8.sh : Kaggle rounds 44-46 (as daychain7.sh); a finished hand-over leaves night/roundN.done, so the chain can be restarted at any time (lwkeep.sh does so after a drive failure)
D=/Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad
main() {
  for r in "44 147" "45 152" "46 157"; do set -- $r
    [ -e "$S/night/round$1.done" ] && continue
    cd "$D" || exit 1
    WAIT=19000 PRE="python3 $S/mkround.py $1" ./nextr_c.sh $1 $2 0 2>&1 | cut -c1-200 | tail -12
    touch "$S/night/round$1.done"
  done; echo "$(date +%H:%M) day chain 8 done"; touch "$S/night/daychain8.done"
}
main
