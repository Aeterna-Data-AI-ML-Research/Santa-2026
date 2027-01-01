"""olds.py : soft start programs = our own file of an earlier day, for puzzles whose record has since become shorter by 1-4 -> olds.json"""
import sys,glob,os,json,time,random,statistics as st
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv'); R=json.load(open(S+'resid.json'))
V=sorted((os.path.getmtime(f),f) for f in glob.glob(S+'nb_v*/submission.csv')); print(len(V),[(time.strftime('%d %H:%M',time.localtime(t)),f.split('/')[-2],sum(map(len,rd(f).values()))) for t,f in V[::max(1,len(V)//9)]])
want=time.mktime((2026,12,int(sys.argv[1]),int(sys.argv[2]),0,0,0,0,-1)); t,f=min(V,key=lambda x:abs(x[0]-want)); O=rd(f); print('using',f,time.ctime(t))
o={};c={'eq':0,'mix':0}; K=sorted(B); random.seed(3); random.shuffle(K)
for k in K:
    p=P[k]; d=len(O[k])-len(B[k]); b=[x.bit_length() for x in p.targets]; m=st.mean(b)
    if not(1<=d<=4 and 120<=len(B[k])<=180 and 28<=m<=46): continue
    q='eq' if R[k][1] else 'mix'
    if c[q]>=20: continue
    c[q]+=1; v=[y for y in dict.fromkeys(replay(p,O[k])) if y not in p.start_set]; o[k[-4:]]=v; print(k[-4:],q,len(B[k]),'+%d'%d,end=' | ')
print(); print(c); json.dump(o,open(S+'hl/olds.json','w')); open(S+'hl/idsold','w').write(','.join(o))
