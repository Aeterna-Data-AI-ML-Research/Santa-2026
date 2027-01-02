#!/bin/bash
# daychain9.sh : Kaggle rounds 46-50 (user, 2 Jan 10:15: "restart the kaggle rounds"); as daychain8.sh, plans from round_pre.sh; night/roundN.done = handed over, night/daychain9.stop = start no further round
D=/Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/santa/work
main() {
  for r in "46 159 25" "47 164 30" "48 169 35" "49 174 40" "50 179 45"; do set -- $r
    [ -e "$S/night/round$1.done" ] && continue
    [ -e "$S/night/daychain9.stop" ] && break
    cd "$D" || exit 1
    WAIT=20000 PRE="bash $S/round_pre.sh $1" ./nextr_c.sh $1 $2 $3 2>&1 | cut -c1-200 | tail -14
    touch "$S/night/round$1.done"
  done; echo "$(date +%H:%M) day chain 9 done"; touch "$S/night/daychain9.done"
}
main
