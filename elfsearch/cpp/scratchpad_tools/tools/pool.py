"""Collect distinct valid value sets per puzzle within +SLACK of best from every downloaded program file -> live/pool.json"""
import sys,json,csv,glob,os,hashlib
from multiprocessing import Pool
sys.path.insert(0,'tools'); sys.argv=['x','/dev/null','live/best.csv']
csv.field_size_limit(10**9)
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch')
from elfsearch.core import load_puzzles,replay,is_valid
P=load_puzzles('/Users/mz/Downloads/puzzles.csv'); best={r[0]:len(json.loads(r[1])) for r in list(csv.reader(open('live/best.csv')))[1:]}; SL=8
def one(f):
    out={}
    try:
        with open(f,encoding='utf-8-sig',newline='') as h:
            r=csv.reader(h); hd=next(r,None)
            if not hd or 'id' not in hd or 'program' not in hd: return out
            a,b=hd.index('id'),hd.index('program')
            for x in r:
                k=x[a]
                if k not in P or x[b].count('[')-1>best[k]+SL: continue
                try: p=json.loads(x[b]); 
                except Exception: continue
                if len(p)>best[k]+SL or not is_valid(P[k],p): continue
                v=[z for z in dict.fromkeys(replay(P[k],p)) if z not in P[k].start_set]; out.setdefault(k,{})[hashlib.md5(repr(sorted(v)).encode()).hexdigest()]=v
    except Exception as e: pass
    return out
if __name__=='__main__':
    fs=[f for f in glob.glob('**/*.csv',recursive=True) if not os.path.basename(f).startswith('._') and os.path.getsize(f)>2e4]+glob.glob('/Volumes/pics/kaggle/santa/submission_*.csv')
    seen=set(); u=[]
    for f in fs:
        h=hashlib.md5(open(f,'rb').read()).hexdigest()
        if h not in seen: seen.add(h); u.append(f)
    print('files',len(fs),'unique',len(u)); A={}
    with Pool(3) as p:
        for o in p.imap_unordered(one,u):
            for k,d in o.items(): A.setdefault(k,{}).update(d)
    json.dump({k:sorted(d.values(),key=len) for k,d in A.items()},open('live/pool.json','w'))
    import statistics as st
    g=json.load(open('live/gaps.json')); n=[len(A.get(k,{})) for k in P]; print('distinct per puzzle median',st.median(n),'max',max(n),'sum',sum(n)); print('gap puzzles',[(k[-4:],b,len(A[k]),round(st.mean(len(set(v)^set(min(A[k].values(),key=len)))/2 for v in A[k].values()))) for k,b,c in g[:40]])
