"""Parallel search notebooks: python3 build_s.py HOURS  ->  kaggle/search1..3/{run.py,kernel-metadata.json}, each with its own third of the gap puzzles."""
import base64,gzip,json,os,sys
H=os.path.dirname(os.path.abspath(__file__)); CPP=os.path.dirname(H); E=os.path.join(os.path.dirname(CPP),'elfsearch'); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
sys.path.insert(0,CPP); os.chdir(CPP); A=json.load(open(S+'pool.json')); G0={g[0]:g[1]-g[2] for g in json.load(open(S+'gaps.json'))}
from run_vsa import rd,replay,P
B=rd(S+'best.csv'); KB=json.load(open(H+'/upload/kernel-metadata.json'))
OLD=rd(S+'best_124111_ours.csv')   # programs that just got shorter are worth more: published logs show about 9 times the savings per hour
G=sorted(((k,len(B[k]),len(B[k])-G0.get(k,0)-(1 if len(B[k])<len(OLD[k]) else 0)) for k in B if k in G0 or (len(B[k])<len(OLD[k]) and len(B[k])<=235)),key=lambda g:(g[1],g[0]))
files={'elfsearch/__init__.py':'','engine.cpp':open(CPP+'/vsa.cpp').read(),'sched.cpp':open(CPP+'/sched.cpp').read(),**{f'elfsearch/{m}.py':open(f'{E}/{m}.py').read() for m in ('core','valueset','schedule')}}
for q in range(3):
    enc={}
    for k,b,new in G[q::3]:
        cur=[x for x in dict.fromkeys(replay(P[k],B[k])) if x not in P[k].start_set]; v=[cur]+[z for z in A[k] if set(z)!=set(cur) and len(z)<=len(B[k])*1.05+3][:4]
        u=list(dict.fromkeys(x for z in v for x in z)); ix={x:i for i,x in enumerate(u)}; enc[k]=[len(B[k]),len(B[k])-new,u,[[ix[x] for x in z] for z in v]]
    blob=base64.b64encode(gzip.compress(json.dumps(enc,separators=(',',':')).encode(),9,mtime=0)).decode()
    src=f'"""Santa 2026: our value-set annealer, parallel search {q+1} of 3. Rebuild idea with near-miss products credited to fleongg; the code is our own."""\nFILES={files!r}\nPOOL={blob!r}\nHOURS={float(sys.argv[1])}\n'+open(H+'/search_body.py').read()
    D=f'{H}/search{q+1}'; os.makedirs(D,exist_ok=True); open(D+'/run.py','w').write(src)
    json.dump({**KB,'id':f'moranzavdi/santa-2026-engine-search-{q+1}','title':f'Santa 2026 Engine Search {q+1}','dataset_sources':[]},open(D+'/kernel-metadata.json','w'),indent=1)
    print(D[-7:],'bytes',len(src),'puzzles',len(enc),'known gap',sum(e[1] for e in enc.values()),'programs',sum(len(e[3]) for e in enc.values()))
