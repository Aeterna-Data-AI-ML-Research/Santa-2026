"""Pinned Santa session, wall deadlines in Unix seconds. All changes remain local until reviewed."""
import sys, os, time, csv, io, json, re, math, random, hashlib, subprocess, tempfile
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo
S=Path(__file__).resolve().parent
ROOT=S.parents[1]
SIX=S.parent/'six'
sys.path.insert(0,str(SIX))
from setup_cases import read_csv, read_puzzles, ElfVM, encode
from compare import DEMO, HW_SHA, decode
from elfsearch.core import load_puzzles,replay
from portfolio import verify_portfolio
START=1797230265
END=START+10800
CUTOFF=END-1200
LOCAL=ZoneInfo('Asia/Jerusalem')
BASE=ROOT/'submission_124472.csv'
DATA=S.parent/'puzzles.csv'
base=read_csv(BASE)
puzzles=read_puzzles(DATA,base)
refs=load_puzzles(DATA)
def stamp(t=None):return datetime.fromtimestamp(t or time.time(),LOCAL).isoformat(timespec='seconds')
def atomic(path,content):
    path=Path(path);tmp=path.with_suffix('.'+str(os.getpid())+'.tmp')
    if isinstance(content,bytes):tmp.write_bytes(content)
    else:tmp.write_text(content if isinstance(content,str) else json.dumps(content,indent=1)+'\n')
    tmp.replace(path)
def rows(path):
    if path.exists():
        with path.open() as f:
            for l in f:
                try:yield json.loads(l)
                except json.JSONDecodeError:
                    if l.endswith('\n'):raise
def record(path,item):
    with path.open('a') as log:print(json.dumps(item,separators=(',',':')),file=log,flush=True)
def validate(k,program):
    peak=ElfVM.verify(puzzles[k],program)
    values=set(replay(refs[k],program));source=set(replay(refs[k],base[k]))
    return {'gain':len(base[k])-len(program),'steps':len(program),'added':len(values-source),'removed':len(source-values),'peak':peak}
def improving(info):return info['gain']>0 and info['added']>=2 and info['removed']>=5
def replay_all(programs):
    if not programs:payload=BASE.read_bytes()
    else:
        f=io.StringIO(newline='');w=csv.writer(f);w.writerow(['id','program'])
        for k,prog in base.items():w.writerow([k,json.dumps(programs.get(k,prog),separators=(',',':'))])
        payload=f.getvalue().encode()
    total=124472-sum(len(base[k])-len(prog) for k,prog in programs.items())
    verify_portfolio(DATA,payload,total)
    return total,payload
def rank():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='7e4b81978016a1e8e57c82660db35a972188b61c8d33b440d7506ea31946d984'
    replay_all({})
    prev={a:{r['id']:r for r in rows(SIX/a/'results.jsonl')} for a in ('scale','scale_hybrid')}
    metrics={}
    for k,v in base.items():
        p=puzzles[k]; n=len(v); peak=ElfVM.verify(p,v)
        if n<90 or len(p.targets)<25:continue
        def stat(arm,field):
            hit=re.search(r'\b'+field+r'=(\d+)',prev[arm][k]['log'])
            return int(hit[1]) if hit else 0
        h=stat('scale_hybrid','kept');z=stat('scale','kept')
        # Mix recent neutral mobility, free registers, moderate length and target density.
        score=1.7*math.exp(-((n-170)/39)**2)+.28*min(8,48-peak)+.4*math.log1p(min(7,h))+.24*math.log1p(min(7,z))+.05*min(10,n//22)
        metrics[k]=dict(score=round(score,4),n=n,peak=peak,hybrid=h,neural=z)
    order=sorted(metrics,key=lambda k:-metrics[k]['score'])
    focus=['scored_0345','scored_0664','scored_0159','scored_0826','scored_0319','scored_0139','scored_0268','scored_0415','scored_0638','scored_0774']
    cohort=list(dict.fromkeys(focus+order))[:80]
    extra=[k for k in order if k not in cohort and 140<=metrics[k]['n']<=235]
    cohort+=random.Random(13077).sample(extra,20)
    atomic(S/'rank.json',dict(start=stamp(START),end=stamp(END),verified=124472,ids=cohort,metrics=metrics))
    return cohort
if __name__=='__main__':print('Replay 124472. Top 100:',rank()[:15])
