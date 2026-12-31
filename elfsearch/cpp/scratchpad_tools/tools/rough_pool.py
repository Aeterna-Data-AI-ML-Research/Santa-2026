"""Rough, unrelated starting programs per puzzle (6..25% above best, few shared values) from every downloaded program file -> live/rough.json"""
import sys,json,csv,glob,os,hashlib
from multiprocessing import Pool
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch'); csv.field_size_limit(10**9)
from elfsearch.core import load_puzzles,replay,is_valid
P=load_puzzles('/Users/mz/Downloads/puzzles.csv'); rd=lambda f:{r[0]:json.loads(r[1]) for r in list(csv.reader(open(f)))[1:]}
B=rd('live/best.csv'); O=rd('live/best_124111_ours.csv'); G={g[0] for g in json.load(open('live/gaps.json'))}
IDS={k for k in B if len(B[k])<=170 and (k in G or len(B[k])<len(O[k]) or len(B[k])<=125)}; vals=lambda k,p:[z for z in dict.fromkeys(replay(P[k],p)) if z not in P[k].start_set]
def one(f):
    out={}
    try:
        with open(f,encoding='utf-8-sig',newline='') as h:
            r=csv.reader(h); hd=next(r,None)
            if not hd or 'id' not in hd or 'program' not in hd: return out
            a,b=hd.index('id'),hd.index('program')
            for x in r:
                k=x[a]
                if k not in IDS: continue
                n=x[b].count('[')-1; m=len(B[k])
                if not m+4<=n<=m*1.25+4: continue
                try: p=json.loads(x[b])
                except Exception: continue
                if is_valid(P[k],p): v=vals(k,p); out.setdefault(k,{})[hashlib.md5(repr(sorted(v)).encode()).hexdigest()]=v
    except Exception: pass
    return out
if __name__=='__main__':
    seen=set(); u=[]
    for f in glob.glob('**/*.csv',recursive=True):
        if os.path.basename(f).startswith('._') or os.path.getsize(f)<2e4: continue
        h=hashlib.md5(open(f,'rb').read()).hexdigest()
        if h not in seen: seen.add(h); u.append(f)
    A={}
    with Pool(2) as p:
        for o in p.imap_unordered(one,u):
            for k,d in o.items(): A.setdefault(k,{}).update(d)
    out={}; n=[]
    for k,d in A.items():
        T=set(P[k].targets); base=[set(vals(k,B[k]))-T]; c=sorted(d.values(),key=len); pick=[]
        while c and len(pick)<6: # most different from everything kept so far, shorter first among similar ones
            s=[max(len((set(v)-T)&q)/max(1,len(set(v)-T)) for q in base)+.6*(len(v)/len(B[k])-1) for v in c]; i=min(range(len(c)),key=s.__getitem__)
            if s[i]>.75: break
            pick.append(c[i]); base.append(set(c[i])-T); c.pop(i)
        if pick: out[k]=pick; n.append(len(pick))
    json.dump(out,open('live/rough.json','w')); print('files',len(u),'puzzles',len(out),'of',len(IDS),'starts',sum(n)); 
    for k in ('scored_0292','scored_0541','scored_0797','scored_0299','scored_0174','scored_0426','scored_0148'): print(k,len(B[k]),[len(v) for v in out.get(k,[])],'candidates',len(A.get(k,{})))
