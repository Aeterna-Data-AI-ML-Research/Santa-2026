"""takewin.py FILE : send the shorter sets of FILE (V lines) through the bench's normal win path: live/farm_ID_kb.txt, then fit (48 registers, referee) and merge.
Only sets shorter than the live record are passed on. Prints what the fit and merge steps said."""
import sys,subprocess,os,collections,time
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; CPP='/Volumes/pics/kaggle/santa/elfsearch/cpp'
B=rd(S+'live/best.csv'); G=collections.defaultdict(list)
for l in open(sys.argv[1]):
    a=l.split()
    if a[:1]==['V'] and a[1] in B and int(a[2])<len(B[a[1]]): G[a[1]].append(l.strip())
for k,v in G.items():
    n=min(int(l.split()[2]) for l in v); v=[l for l in v if int(l.split()[2])==n][:25]
    f=S+'live/farm_%s_kb%d.txt'%(k,int(time.time())%100000); open(f,'w').write('\n'.join(v)+'\n')
    a=subprocess.run([sys.executable,CPP+'/fit.py',f,'60','1','2'],capture_output=True,text=True,cwd=CPP).stdout
    c=subprocess.run([sys.executable,CPP+'/merge_'+'wins.py',CPP+'/fit_wins.jsonl'],capture_output=True,text=True,cwd=CPP).stdout
    print(k,'record',len(B[k]),'sets of',n,':',len(v),'|',' | '.join(x.strip() for x in (a+c).split('\n') if 'kaggle win' in x or 'program' in x or 'record' in x)[:260])
if not G: print('no set shorter than the live record in',sys.argv[1])
