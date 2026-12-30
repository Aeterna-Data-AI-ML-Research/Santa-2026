#!/bin/bash
# nextr_c.sh N ENDH ENDM : as nextr.sh, for an account limit of FIVE batch sessions (one must stay free for the submission notebook). NBS = notebooks of round N-1 to wait for (default "1 2 3 4"), PUSH = notebooks that get round N (default = NBS), NOX=1 skips the per-notebook plans.
# nextr.sh N ENDH ENDM : when the four search notebooks end round N-1, save their logs, merge gains (refereed by merge_wins.py), build round N from $S/plan_rN.json and push it to end at ENDH:ENDM
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; N=$1; P=$((N-1)); L=$S/r${P}logs; mkdir -p $L; T0=$(date +%s)
slug() { [ $1 = 4 ] && echo moranzavdi/santa-2026-own-value-set-annealer || echo moranzavdi/santa-2026-engine-search-$1; }
for q in ${NBS:-1 2 3 4}; do R=$(slug $q)
  while true; do s=$($K kernels status $R 2>/dev/null | tail -1); case "$s" in *RUNNING*|*QUEUED*|"") ;; *) break;; esac; [ $(( $(date +%s) - T0 )) -gt ${WAIT:-1500} ] && echo "$q still running after ${WAIT:-1500} s" && exit 1; sleep 30; done
  perl -e 'alarm 40; exec @ARGV' $K kernels logs $R 2>/dev/null > $L/s$q.txt; echo "$(date +%H:%M) $q ended: $(python3 logprog.py PROGRAM $L/s$q.txt | wc -l | tr -d ' ') programs"
done
python3 logprog.py PROGRAM $L/s?.txt > $L/wins_all.jsonl
while pgrep -f 'livelog.sh|merge_wins.py' >/dev/null; do sleep 3; done
[ -s $L/wins_all.jsonl ] && python3 merge_wins.py $L/wins_all.jsonl | tail -3
[ -n "$PRE" ] && $PRE
H=$(python3 -c "import time;print(round((time.mktime((2026,12,27,$2,$3,0,0,0,-1))-time.time()-150)/3600,2))")
PLAN=$S/plan_r$N.json ENG=vslow OUT=slow${N}_ python3 kaggle/build_slow.py $H | tail -4
[ -z "$NOX" ] && for q in 1 2 3 4; do [ -s $S/plan_r${N}_$q.json ] && { PLAN=$S/plan_r${N}_$q.json ENG=vslow OUT=slow${N}x${q}_ python3 kaggle/build_slow.py $H | tail -1 | cut -c1-150; cp kaggle/slow${N}x${q}_1/run.py kaggle/slow${N}_$q/run.py; }; done   # optional own plan (other run count) per notebook
for q in ${PUSH:-${NBS:-1 2 3 4}}; do d=kaggle/slow${N}_$q
  n=$(grep -v '^POOL=' $d/run.py | grep -ciE 'moran[^z]|gmail|/Users/|/Volumes/'); p=$(grep -c '"is_private": true' $d/kernel-metadata.json)
  [ "$n" != 0 -o "$p" != 1 ] && echo "$q NOT pushed: privacy $n private $p" && continue
  echo "$(date +%H:%M) search $q: $(grep -E '^HOURS=[0-9]' $d/run.py) $(grep -o '"id": "[^"]*"' $d/kernel-metadata.json) $($K kernels push -p $d 2>&1 | grep -v outdated | tail -1 | cut -c1-60)"
done
