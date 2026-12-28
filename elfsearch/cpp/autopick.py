"""autopick.py N [mac] : write the plan of Kaggle round N (scratchpad plan_rN.json, plan_rN_4.json) without supervision, from what the day's rounds showed.
Mixed-size puzzles only (sd of target bits > 3). Notebooks 1-2: 40-46 bits, 150+ steps (public work of 27 Dec showed 5-11 steps of slack there whatever the gap),
fewest tries first, then largest gap. Notebook 3: 32-37 bits with gap >= +2, fewest tries first. Notebook 4: 95-115 steps with gap >= 0, two runs per core.
Puzzles of the previous round's plan are left out. With "mac" it only prints ids for the Mac filler (the ranks the notebooks do not take)."""
import json,re,glob,subprocess,sys,os,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D=os.path.dirname(os.path.abspath(__file__))+'/'
N=int(sys.argv[1]); mac=len(sys.argv)>2
subprocess.run([sys.executable,'bound.py'],cwd=D,capture_output=True)
b=json.load(open(S+'live/bound.json')); txt=''
for f in glob.glob(S+'r*logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+[D+'slowmac.log',S+'slowmac_r9a.log']:
    try: txt+=open(f).read().replace('\\n','\n')+'\n'
    except Exception: pass
tries=collections.Counter(re.findall(r'run (scored_\d+)',txt))
prev=set()
for q in (N-1,):
    for f in glob.glob(S+'plan_r%d*.json'%q):
        try: prev|=set(sum(json.load(open(f))['order'],[])[:4*8])
        except Exception: pass
mix={k:v for k,v in b.items() if v[4]>3 and k not in prev}
rank=lambda c:[k for k in sorted(c,key=lambda k:(tries[k],-b[k][0],k))]
A=rank([k for k,v in mix.items() if 40<=v[3]<46.5 and v[1]>=150])
Bq=rank([k for k,v in mix.items() if 32<=v[3]<37.5 and 120<=v[1]<160 and v[0]>=2 and tries[k]<4])
C=rank([k for k,v in mix.items() if 95<=v[1]<=115 and v[0]>=0 and tries[k]<3])
if mac: print(' '.join(k[-4:] for k in A[14:26]+Bq[7:15])); sys.exit()
mk=lambda o,r:{'order':o,'his':5,'los':0.25,'runs':r,'opt':{'A40':'16','A60':'7'}}
o=[A[0:4]+A[8:11],A[4:8]+A[11:14],Bq[0:7] if len(Bq)>=4 else A[14:21],C[0:4] if len(C)>=4 else A[21:28]]
json.dump(mk(o,1),open(S+'plan_r%d.json'%N,'w'))
if len(C)>=6: json.dump(mk([C[:13]],2),open(S+'plan_r%d_4.json'%N,'w'))
print('round',N,'|',' / '.join(' '.join(k[-4:] for k in l) for l in o),'| short:',' '.join(k[-4:] for k in C[:13]))
