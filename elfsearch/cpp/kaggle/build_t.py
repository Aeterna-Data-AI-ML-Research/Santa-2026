"""Parallel search notebooks: python3 build_s.py HOURS  ->  kaggle/search1..3/{run.py,kernel-metadata.json}, each with its own third of the gap puzzles."""
import lzma,base64,gzip,json,os,sys
H=os.path.dirname(os.path.abspath(__file__)); CPP=os.path.dirname(H); E=os.path.join(os.path.dirname(CPP),'elfsearch'); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
sys.path.insert(0,CPP); os.chdir(CPP); A=json.load(open(S+'pool.json')); G0={g[0]:g[1]-g[2] for g in json.load(open(S+'gaps.json'))}
from run_vsa import rd,replay,P
B=rd(S+'best.csv'); KB=json.load(open(H+'/upload/kernel-metadata.json'))
OLD=rd(S+'best_124111_ours.csv')   # programs that just got shorter are worth more: published logs show about 9 times the savings per hour
LN={k:[x[2] for x in v if x[0]<=len(B[k])*1.04+2] for k,v in json.load(open(S+'lineage.json')).items()}; RG0=json.load(open(S+'rough.json')); RG={k:LN.get(k) or RG0.get(k,[])[:3] for k in B}; RG={k:v for k,v in RG.items() if v}   # unrelated programs 4..25% above best: all of fleongg's published wins started from such programs, 8..33 above the record
def base(n): return .1 if 50<=n<75 else .04 if 75<=n<100 else .02 if 100<=n<125 else .12 if 125<=n<=200 else 0   # share of puzzles shortened per day by anyone, 17-22 December: 6.6 / 2.3 / 1.2 / 8-12 %
ST={**json.load(open(S+'starts_all.json')),**json.load(open(S+'starts.json'))}; ST={k:v for k,v in ST.items() if v}; KN={g[0]:g[2] for g in json.load(open(S+'gaps.json')) if len(B[g[0]])>g[2]}; NP=int(os.environ.get('PARTS',4)); ST={k:v[:int(os.environ.get('MAXS','6'))] for k,v in ST.items()}; RG={k:[x[3] for x in v] for k,v in ST.items()}
use=lambda k:min(1,sum(x[2] for x in ST.get(k,[])))   # chance of a useful start
def weight(k): return 0 if k not in ST else ((min(3,G0[k]) if len(B[k])>60 else .4) if k in KN else .035 if 125<=len(B[k])<=200 else .01 if 95<=len(B[k])<125 else 0)*(.4 if len(B[k])<125 else .3 if len(B[k])>=150 else 1)*(5 if k in ('scored_0016','scored_0079') else 1)*(.05+use(k))   # round 4: 95-124 gave 0 gains in 34 h, 150+ gave 2 in 6 h
def weight_old(k): return min(3,G0.get(k,0))+(.7 if len(B[k])<len(OLD[k]) else 0)+(base(len(B[k])) if k in RG else 0)
G=sorted(((k,len(B[k]),weight(k)) for k in B if len(B[k])<=200 and weight(k)>0),key=lambda g:(g[1],g[0]))
files={'elfsearch/__init__.py':'','engine.cpp':open(CPP+'/'+os.environ.get('ENG','vsa')+'.cpp').read(),'sched.cpp':open(CPP+'/sched.cpp').read(),**{f'elfsearch/{m}.py':open(f'{E}/{m}.py').read() for m in ('core','valueset','schedule')}}
for q in range(NP):
    enc={}
    for k,b,wt in G[q::NP]:
        cur=[x for x in dict.fromkeys(replay(P[k],B[k])) if x not in P[k].start_set]; v=[cur]+[z for z in A[k] if set(z)!=set(cur) and len(z)<=len(B[k])*1.03+2][:1]; m=len(v); v+=RG.get(k,[])
        u=list(dict.fromkeys(x for z in v for x in z)); ix={x:i for i,x in enumerate(u)}; enc[k]=[len(B[k]),round(wt,3),u,['%x'%sum(1<<ix[x] for x in set(z)) for z in v],m,[x[2] for x in ST[k]],KN.get(k,0)]
    blob=base64.b85encode(lzma.compress(json.dumps(enc,separators=(',',':')).encode(),preset=9|lzma.PRESET_EXTREME)).decode()
    src=f'"""Santa 2026: our value-set annealer, parallel search {q+1} of {NP}. Rebuild idea with near-miss products credited to fleongg; the code is our own."""\nFILES={files!r}\nPOOL={blob!r}\nHOURS={float(sys.argv[1])}\nLAST={float(sys.argv[2])}\n'+open(H+'/'+os.environ.get('BODY','search_body')+'.py').read()
    D=f'{H}/'+os.environ.get('OUT','search')+f'{q+1}'; os.makedirs(D,exist_ok=True); open(D+'/run.py','w').write(src)
    json.dump({**KB,'id':'moranzavdi/santa-2026-engine-search-5','title':'Santa 2026 Engine Search 5','enable_tpu':True,'dataset_sources':[]},open(D+'/kernel-metadata.json','w'),indent=1)
    print(D[-7:],'bytes',len(src),'puzzles',len(enc),'known gap',sum(e[1] for e in enc.values()),'programs',sum(len(e[3]) for e in enc.values()))
