#!/bin/bash
# wait_k.sh OUTDIR : wait for the private search notebook, download its output
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; R=moranzavdi/santa-2026-own-value-set-annealer; K=$(ls -d ~/Library/Python/*/bin | head -1)/kaggle; sleep 60
for i in $(seq 1 400); do T=$($K kernels status $R 2>&1); echo "$T" | grep -qE "COMPLETE|ERROR|CANCEL" && break; sleep 90; done
echo "$T" | grep status; mkdir -p $S/$1; $K kernels output $R -p $S/$1 -o >/dev/null 2>&1; ls $S/$1; python3 -I - $S/$1 <<'P'
import sys,glob,json
for f in glob.glob(sys.argv[1]+'/[!.]*.log'):
    t=open(f).read()
    try: t=''.join(x['data'] for x in json.loads(t))
    except Exception: pass
    print(t[:6000])
P
