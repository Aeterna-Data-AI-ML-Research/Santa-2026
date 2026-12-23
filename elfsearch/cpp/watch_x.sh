#!/bin/bash
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; R=moranzavdi/santa-2026-own-value-set-annealer; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle
for i in $(seq 1 100); do T=$($K kernels status $R 2>&1); echo "$T" | grep -qE "COMPLETE|ERROR|CANCEL" && break; sleep 120; done
echo "$T" | grep status; D=$S/kout_x_$(date +%m%d_%H%M); mkdir -p $D; $K kernels output $R -p $D -o >/dev/null 2>&1
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; python3 collect_x.py $D; python3 merge_wins.py kaggle_wins.jsonl; [ -s wins_exp.jsonl ] && python3 merge_wins.py wins_exp.jsonl; date
