"""starts.py : weighted start programs for every puzzle with a known shorter length -> live/starts.json {id: [[length, share in common with the best, weight, values], ...]}
Three of the four gains of 23 December came from starts that share almost nothing with the record, so weight = exp(-extra length) * (1 - share)^3."""
import json,math,sys
ALL=sys.argv[1:]==['all'] and __name__=='__main__'   # every puzzle of 75..200 instructions -> live/starts_all.json
from run_vsa import *
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'; B=rd(S+'best.csv'); G=[g for g in json.load(open(S+'gaps.json')) if len(B[g[0]])>g[2]]; out={}
if ALL: G=[(k,0,len(v)) for k,v in B.items() if 75<=len(v)<=280 or (len(v)<75 and any(g[0]==k and len(v)>g[2] for g in json.load(open(S+'gaps.json'))))]
L=json.load(open(S+'lineage.json')); R=json.load(open(S+'rough.json')); A=json.load(open(S+'pool.json'))
import os
E={}
for f in ('ends_mac.jsonl','ends_kaggle.jsonl','scout.jsonl','public26.jsonl'):   # end points of our own runs, close to the record
    for l in open(S+f) if os.path.exists(S+f) else []:
        try: r=json.loads(l); E.setdefault(r['id'],[]).append(r['vals'])
        except ValueError: pass
# 51 long runs until 07:40 on 23 December: starts at the record never became shorter; corrected at 09:15: starts 1 above did in 2 of 9 later runs, with one gain
# round 4 (23 Dec 18:45), from rounds 1-3 on Kaggle (164 CPU-hours): gains per 10 h by start above record: 0: 2.3, 1: 1.1, 2: 0.25, 3-5: 0.35, 6+: 0.67
wt=lambda e,n: 1. if e<=1 else .4 if e==2 else .3*math.exp(-(e-3)/(1+.02*n))   # before: .02 if e<=0 else .6 if e==1 else exp(-(e-2)/(1+.02n))
for k,_,g in G:
    n=len(B[k]); cur=frozenset(replay(P[k],B[k]))-P[k].start_set; T=set(P[k].targets); jac=lambda v,w: len((v&w)-T)/max(1,len((v|w)-T)); C=set()
    for v in [x[2] for x in L.get(k,[])]+A.get(k,[])+R.get(k,[])+E.get(k,[]): C.add(frozenset(v)-P[k].start_set)
    X=sorted(((wt(len(v)-n,n)*(1-jac(v,cur))**3,len(v),jac(v,cur),v) for v in C if len(v)<=1.12*n+2 and jac(v,cur)<.75),key=lambda x:-x[0]); keep=[]
    for x in X:
        if all(jac(x[3],y[3])<.8 for y in keep): keep.append(x)
        if len(keep)>=8: break
    out[k]=[[l,round(j,2),round(w,4),sorted(v)] for w,l,j,v in keep]
F='starts_all' if ALL else 'starts'
json.dump(out,open(S+F+'.tmp','w')); os.replace(S+F+'.tmp',S+F+'.json')
if __name__=='__main__':
    print(len(out),'targets, without start',[k for k in out if not out[k]],'programs',sum(map(len,out.values())),'expected share in common %.2f'%(sum(sum(x[1]*x[2] for x in v)/sum(x[2] for x in v) for v in out.values() if v)/len(out)),'expected extra length %.1f'%(sum(sum((x[0]-len(B[k]))*x[2] for x in v)/sum(x[2] for x in v) for k,v in out.items() if v)/len(out)))
