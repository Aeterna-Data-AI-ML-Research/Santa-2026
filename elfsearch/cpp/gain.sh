#!/bin/bash
# gain.sh : referee live/best.csv, record new own gains, refresh gaps, jobs, notebook and queued search bundles; test the notebook locally
S=/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad; cd /Volumes/pics/kaggle/santa/elfsearch/cpp
V=$(python3 -I $S/tools/verify.py $S/live/best.csv | tail -1); echo "$V"; N=$(echo "$V" | sed -n 's/^VALID \([0-9]*\).*/\1/p'); [ -z "$N" ] && { echo "NOT VALID, stopping"; exit 1; }
python3 - $N <<'PY'
import json,sys,os
n=int(sys.argv[1]); f='notebook/changelog.json'; c=json.load(open(f)); last=c['scores'][-1][1]
if n<last:
    W=[json.loads(l) for l in open('wins.jsonl') if l.strip()]; t=[]; d=last-n
    for w in reversed(W):
        if d<=0: break
        t.append(f"{w['id']} {w['old']} -> {w['new']}"); d-=w['old']-w['new']
    c['scores'].append([__import__('time').strftime('%Y-%m-%d'),n,'our engine: '+', '.join(reversed(t))]); json.dump(c,open(f+'.tmp','w'),indent=1); os.replace(f+'.tmp',f); print('recorded',c['scores'][-1])
PY
(cd $S && python3 -I tools/gaps.py | grep "gap puzzles"); cp $S/live/gaps.json notebook/gaps.json; python3 starts.py | cut -c1-120; python3 starts.py all | cut -c1-120; python3 mkjobs.py
python3 notebook/make_notebook.py --minutes 0.3 | tail -1; cp notebook/upload/notebook.ipynb $S/nb_test.ipynb; rm -rf $S/nbtest8; mkdir -p $S/nbtest8
PATH=$S/ktest/sh:$PATH JOBS=2 INPUT=$S/ktest/in2 nice -n 15 python3.12 $S/tools/runnb.py $S/nb_test.ipynb $S/nbtest8 2>&1 | grep -v " ok " | tail -1; echo "notebook: $(python3 -I $S/tools/verify.py $S/nbtest8/submission.csv | tail -1)"
echo "private words in notebook: $(grep -v 'PORTFOLIO = ' notebook/upload/notebook.ipynb | grep -ciE 'moran[^z]|gmail|/Users/|/Volumes/')"
[ -s pending.txt ] && { ENG=vsa BODY=search_body_v4 OUT=lsearch python3 kaggle/build_s.py 2.4 | tail -1; grep -ciE 'moran[^z]|gmail|/Users/|/Volumes/' kaggle/lsearch?/run.py; }
date
