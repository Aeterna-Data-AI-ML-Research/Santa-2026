#!/bin/bash
# submit_nb.sh VERSION : wait for our Kaggle notebook version, referee its own output, submit that version if it improves
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd $S; R=moranzavdi/santa-2026-o-engine-log; V=$1; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle
for i in $(seq 1 ${2:-80}); do T=$($K kernels status $R 2>&1); echo "$T" | grep -qE "COMPLETE|ERROR|CANCEL" && break; sleep 45; done
echo "$T" | grep status; echo "$T" | grep -q COMPLETE || exit 1
D=$S/nb_v$V; mkdir -p $D; $K kernels output $R -p $D -o >/dev/null 2>&1; X=$(python3 -I tools/verify.py $D/submission.csv | tail -1); echo "notebook output: $X"
T=$(echo "$X" | sed -n 's/^VALID \([0-9]*\).*/\1/p'); L=$(cat live/last_total); C=live/sub_count; [ $(date +%s) -ge $(date -j -f '%Y-%m-%d %H:%M' '2026-12-24 02:00' +%s) ] && C=live/sub_count_d2; N=$(cat $C 2>/dev/null || echo 0)   # the user allows 60 more after 02:00 on 24 Dec (new Kaggle day)
[ -z "$T" ] && { echo "not valid, not submitting"; exit 1; }; [ "$T" -ge "$L" ] && { echo "no gain ($T vs $L)"; exit 0; }; [ "$N" -ge 60 ] && { echo "60 submissions used"; exit 1; }
Q=$($K competitions submit santa-2026 -k $R -v $V -f submission.csv -m "Notebook v$V, refereed $T" 2>&1); echo "$Q" | grep -v outdated | tail -2
sleep 25; if $K competitions submissions santa-2026 -v 2>/dev/null | sed -n 2,4p | grep -q "Notebook v$V, refereed $T"; then echo $T > live/last_total; echo $((N+1)) > $C; echo "submitted $T from notebook v$V (submission $((N+1)) of 60 in $C)"; sleep 45; $K competitions submissions santa-2026 -v 2>/dev/null | sed -n 2,3p | cut -c1-150; else echo "NOT IN SUBMISSION LIST: check before retrying"; exit 1; fi
