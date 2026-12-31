"""Parallel search notebooks: python3 build_s.py HOURS  ->  kaggle/search1..3/{run.py,kernel-metadata.json}, each with its own third of the gap puzzles."""
import base64,gzip,json,os,sys
H=os.path.dirname(os.path.abspath(__file__)); CPP=os.path.dirname(H); E=os.path.join(os.path.dirname(CPP),'elfsearch'); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/'
sys.path.insert(0,CPP); os.chdir(CPP); A=json.load(open(S+'pool.json')); G0={g[0]:g[1]-g[2] for g in json.load(open(S+'gaps.json'))}
from run_vsa import rd,replay,P
B=rd(S+'best.csv'); KB=json.load(open(H+'/upload/kernel-metadata.json'))
OLD=rd(S+'best_124111_ours.csv')   # programs that just got shorter are worth more: published logs show about 9 times the savings per hour
LN={k:[x[2] for x in v if x[0]<=len(B[k])*1.04+2] for k,v in json.load(open(S+'lineage.json')).items()}; RG0=json.load(open(S+'rough.json')); RG={k:LN.get(k) or RG0.get(k,[])[:3] for k in B}; RG={k:v for k,v in RG.items() if v}   # unrelated programs 4..25% above best: all of fleongg's published wins started from such programs, 8..33 above the record
def base(n): return .1 if 50<=n<75 else .04 if 75<=n<100 else .02 if 100<=n<125 else .12 if 125<=n<=200 else 0   # share of puzzles shortened per day by anyone, 17-22 December: 6.6 / 2.3 / 1.2 / 8-12 %
ST={**json.load(open(S+'starts_all.json')),**json.load(open(S+'starts.json'))}; ST={k:v for k,v in ST.items() if v}; KN={g[0]:g[2] for g in json.load(open(S+'gaps.json')) if len(B[g[0]])>g[2]}; NP=int(os.environ.get('PARTS',4)); RG={k:[x[3] for x in v] for k,v in ST.items()}
use=lambda k:min(1,sum(x[2] for x in ST.get(k,[])))   # chance of a useful start
def weight(k): return 0 if k not in ST else ((min(3,G0[k]) if len(B[k])>60 else .4) if k in KN else .035 if 125<=len(B[k])<=200 else .03 if 200<len(B[k])<=280 else .012 if 75<=len(B[k])<125 else 0)*(.4 if len(B[k])<125 else .5 if len(B[k])>=150 else 1)*(5 if k in ('scored_0016','scored_0079') else 1)*(.05+use(k))   # round 4: 95-124 gave 0 gains in 34 h, 150+ gave 2 in 6 h
def weight_old(k): return min(3,G0.get(k,0))+(.7 if len(B[k])<len(OLD[k]) else 0)+(base(len(B[k])) if k in RG else 0)
CFG=json.loads(open(os.environ['PLAN']).read())   # {"order":[[ids of notebook 1],..], "his":..,"los":..,"runs":..,"opt":{..}}
files={'elfsearch/__init__.py':'','engine.cpp':open(CPP+'/'+CFG.get('eng',os.environ.get('ENG','vsa'))+'.cpp').read(),'sched.cpp':open(CPP+'/sched.cpp').read(),**{f'elfsearch/{m}.py':open(f'{E}/{m}.py').read() for m in ('core','valueset','schedule')}}
NB0=int(os.environ.get('NB0',0))   # 30 Dec: notebooks 5..8 (user: "Create them"): NB0=4 numbers the plan's lists 5,6,7,8; number 4 stays the value-set annealer notebook
for q0,ids in enumerate(CFG['order']):
    q=q0+NB0; enc={}
    for k in dict.fromkeys(ids):
        cur=[x for x in dict.fromkeys(replay(P[k],B[k])) if x not in P[k].start_set]; v=[cur] if CFG.get('reheat') else [cur]+RG.get(k,[])[:4]; bl=len(B[k])
        if k in CFG.get('starts',{}): bl,cur=CFG['starts'][k]; v=[cur]      # 31 Dec: descent start = another lineage's LONGER program, judged against its own length (scratchpad mkround_dz.py)
        u=list(dict.fromkeys(x for z in v for x in z)); ix={x:i for i,x in enumerate(u)}
        enc[k]=[bl,1,u,[[ix[x] for x in z] for z in v],1,[1]*len(v),0]
    blob=base64.b64encode(gzip.compress(json.dumps(enc,separators=(',',':')).encode(),9,mtime=0)).decode()
    src=f'"""Santa 2026: our value-set annealer, slow cooling from scratch, part {q+1}. Rebuild idea with near-miss products credited to fleongg; the code is our own."""\nFILES={files!r}\nPOOL={blob!r}\nHOURS={float(sys.argv[1])}\nORDER={ids!r}; HIS={CFG["his"]}; LOS={CFG["los"]}; RUNS={CFG["runs"]}; XOPT={CFG["opt"]!r}\n'+open(H+'/search_body_slow.py').read()
    D=f'{H}/'+os.environ.get('OUT','slow')+f'{q+1}'; os.makedirs(D,exist_ok=True); open(D+'/run.py','w').write(src)
    json.dump({**KB,'is_private':True,'id':f'moranzavdi/santa-2026-engine-search-{q+1}' if q!=3 else KB['id'],'title':f'Santa 2026 Engine Search {q+1}' if q!=3 else KB['title'],'dataset_sources':[]},open(D+'/kernel-metadata.json','w'),indent=1)
    print(D[-7:],'bytes',len(src),'runs',ids)
