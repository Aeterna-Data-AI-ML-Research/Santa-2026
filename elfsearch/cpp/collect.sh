#!/bin/bash
# wait for my Kaggle notebook to finish, then fetch, referee, merge and submit its gains
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; R=moranzavdi/santa-2026-own-value-set-annealer; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle
for i in $(seq 1 ${1:-50}); do T=$($K kernels status $R 2>&1); echo "$T" | grep -qE "COMPLETE|ERROR|CANCEL" && break; sleep 300; done
echo "$T" | grep status; D=$S/kout_$(date +%m%d_%H%M); mkdir -p $D; $K kernels output $R -p $D >/dev/null 2>&1; ls $D
cd /Volumes/pics/kaggle/santa/elfsearch/cpp; python3 merge_wins.py $D/wins.jsonl; $S/tools/submit.sh
python3 - "$D" <<'P'
import sys,glob,json
for f in glob.glob(sys.argv[1]+'/*.log'):
    t=open(f).read()
    try: t=''.join(x['data'] for x in json.loads(t))
    except Exception: pass
    print(t[-6000:])
P
