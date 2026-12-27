#!/bin/bash
# publish.sh "TEXT" : referee the merged file, note it in the changelog, test the whole notebook here, then publish and submit it from the main notebook
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
V=$(python3 -I $S/tools/verify.py $S/live/best.csv | tail -1); echo "merged file: $V"; case "$V" in VALID*) T=${V#VALID };; *) echo "not valid, stopping"; exit 1;; esac
[ -n "$1" ] && T=$T M="$1" python3 - <<'P'
import json,os
f='notebook/changelog.json'; c=json.load(open(f)); t=int(os.environ['T'])
if c['scores'][-1][1]!=t: c['scores'].append(['2026-12-22' if __import__('time').strftime('%d')=='22' else '2026-12-23',t,os.environ['M']]); json.dump(c,open(f,'w'),indent=1)
P
(cd $S && python3 -I tools/gaps.py | grep "gap puzzles"); cp $S/live/gaps.json notebook/gaps.json
python3 notebook/make_notebook.py --minutes 0.3; cp notebook/upload/notebook.ipynb $S/nb_test.ipynb; rm -rf $S/nbtest6; mkdir -p $S/nbtest6
PATH=$S/ktest/sh:$PATH JOBS=2 INPUT=$S/ktest/in2 nice -n 15 python3.12 $S/tools/runnb.py $S/nb_test.ipynb $S/nbtest6 2>&1 | grep -v " ok " | tail -3; N=$(python3 -I $S/tools/verify.py $S/nbtest6/submission.csv | tail -1); echo "local notebook run: $N"
[ "$N" = "$V" ] || { echo "notebook output differs from the merged file, stopping"; exit 1; }
[ "$2" = "test" ] && exit 0; ./auto_main.sh
