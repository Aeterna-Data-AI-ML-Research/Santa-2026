"""ms7kag.py N [STDNB SWAPNB] : the from-scratch pair of Kaggle round N (logs rNlogs or, while running, live/logs): best end against the record, swap against std, paired by puzzle; speed of each notebook"""
import sys,re,os,statistics as st
S='/Volumes/pics/kaggle/santa/work/'; N=sys.argv[1]; a,b=(sys.argv[2:4] if len(sys.argv)>3 else ('3','4')); T={}
for nm,q in (('std',a),('swap',b)):
    f=S+'r%slogs/s%s.txt'%(N,q); t=open(f,errors='replace').read() if os.path.exists(f) else ''; V={}; ev=[]
    for m in re.finditer(r'\brun (scored_\d+) (\d+) slow [^\n"]*?min (\d+) ev (\d+) wall (\d+)',t): V.setdefault(m[1],int(m[3])-int(m[2])); ev.append(int(m[4])/int(m[5])/1000)
    T[nm]=V
    if V: print('%-4s runs %d | best end against the record: mean %+.2f, list %s | thousand steps per second %.1f'%(nm,len(V),st.mean(V.values()),sorted(V.values()),st.median(ev)))
    else: print(nm,'no runs in',f)
P=[T['swap'][k]-T['std'][k] for k in T['std'] if k in T['swap']]
if len(P)>1: print('pairs %d: swap against std %+.2f +- %.2f steps, better %d worse %d'%(len(P),st.mean(P),st.stdev(P)/len(P)**.5,sum(x<0 for x in P),sum(x>0 for x in P)))
