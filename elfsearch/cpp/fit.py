"""fit.py SETS_FILE SECS SEEDS WORKERS : V lines (V id n values..) shorter than the live best -> 48-register programs; wins as {"id","old","new","p"} lines in fit_wins.jsonl"""
import sys,json,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from run_vsa import *
sys.path.insert(0,'/Volumes/pics/kaggle/santa')
from elfsearch.core import load_puzzles,is_valid
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv')
L={}; REC={}
for l in open(sys.argv[1]):
    a=l.split()
    if a and a[0]=='V' and int(a[2])<len(B[a[1]]): L.setdefault(a[1],{}).setdefault(int(a[2]),set()).add(tuple(map(int,a[3:])))
def go(j):
    k,n,v,s=j; p=P[k]; t=sorted(p.targets)
    if k not in REC: REC[k]=[y for y in dict.fromkeys(replay(p,B[k])) if y not in p.start_set]      # 28 Dec: the record's own evaluation order as a hint for the fitter.
    vs=set(v); head=[y for y in REC[k] if y in vs]; hs=set(head); v=[*head,*[y for y in v if y not in hs]]      # Without it 0 of 150 sets of puzzle 0004 (196 values) fitted 48 registers in up to 20 minutes; with it 32 of 250 fitted, most within 7 s.
    o=subprocess.run(['nice','-n','10',HERE+'/sched',sys.argv[2],str(s)],input=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v,len(head)]))+'\n',capture_output=True,text=True).stdout
    if o[:1]!='P': return j,None,o[:80]
    x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]; return j,(q if is_valid(p,q) else None),'valid' if is_valid(p,q) else 'INVALID'
def direct(k,v):
    """28 Dec: the order the set arrived in, written as a program by pse (a few ms). The ordered engine pse.cpp prints its sets in an order that fits, so no search is needed for them."""
    p=P[k]; t=sorted(p.targets)
    try: o=subprocess.run([HERE+'/pse','0','1','0','0','0'],input=' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(v),*v]))+'\n',capture_output=True,text=True,env={**os.environ,'PSE_EMIT':'1'},timeout=30).stdout
    except Exception: return None
    if o[:1]!='P': return None
    x=o.split('|')[1].split(); q=[[x[i],*map(int,x[i+1:i+4])] for i in range(0,len(x),4)]; return q if len(q)==len(v) and is_valid(p,q) else None
W=int(sys.argv[4]); out=open(HERE+'/fit_wins.jsonl','a')
for k,D in L.items():
    for n in sorted(D):
        dq=next((q for q in (direct(k,v) for v in list(D[n])[:200]) if q),None) if os.path.exists(HERE+'/pse') else None
        if dq: out.write(json.dumps({'id':k,'old':len(B[k]),'new':len(dq),'p':dq})+'\n'); out.flush(); print(k,'record',len(B[k]),'set',n,'sets',len(D[n]),'fit directly in the given order'); print('  program',len(dq)); break
        J=[(k,n,v,s) for s in range(int(sys.argv[3])) for v in list(D[n])[:8]]
        with ThreadPoolExecutor(W) as ex: R=list(ex.map(go,J))
        ok=[r for r in R if r[1]]; print(k,'record',len(B[k]),'set',n,'sets',len(D[n]),'fit',len(ok),'of',len(J),set(r[2] for r in R if not r[1]),flush=True)
        if ok: q=min((r[1] for r in ok),key=len); out.write(json.dumps({'id':k,'old':len(B[k]),'new':len(q),'p':q})+'\n'); out.flush(); print('  program',len(q)); break
