"""rel.py : are a puzzle's large targets related to each other? For each puzzle: the smallest |aTi - bTj| (a,b<=6) and |Ti +- Tj - Tk|,
in bits, against what independent random targets of the same sizes would give (median of 20 random draws)."""
import sys,json,random,math,statistics as st
sys.path.insert(0,'.')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def mins(T):
    T=sorted(T); m2=m3=10**30; n=len(T)
    for i in range(n):
        for j in range(i+1,n):
            for a in range(1,7):
                for b in range(1,7):
                    if a==b and a>1: continue
                    d=abs(a*T[i]-b*T[j])
                    if 0<d<m2: m2=d
            s=T[i]+T[j]; d0=T[j]-T[i]
            for k in range(n):
                if k==i or k==j: continue
                d=abs(s-T[k])
                if 0<d<m3: m3=d
                d=abs(d0-T[k])
                if 0<d<m3: m3=d
    return m2.bit_length(),m3.bit_length()
b=json.load(open(S+'live/bound.json')); random.seed(5); out={}
ids=sys.argv[1:] or sorted(b)
for k in ids:
    k='scored_'+k[-4:]; p=P[k]; T=[t for t in p.targets if t.bit_length()>=36]
    if len(T)<6: continue
    o=mins(T); R=[mins([random.randrange(1<<(t.bit_length()-1),1<<t.bit_length()) for t in T]) for _ in range(8)]
    out[k]=(len(T),o[0],st.median(r[0] for r in R),o[1],st.median(r[1] for r in R))
json.dump(out,open(S+'rel.json','w'))
for name,f in (('same-size',lambda v:v[4]<=1.1),('mixed 40+',lambda v:v[4]>1.1 and v[3]>=40),('mixed <40',lambda v:v[4]>1.1 and v[3]<40)):
    X=[out[k] for k in out if f(b[k])]
    if X: print('%-10s puzzles %3d  two-term: surprise>=6 bits in %3d (mean %.1f)   three-term: surprise>=6 bits in %3d (mean %.1f)'%(name,len(X),sum(1 for x in X if x[2]-x[1]>=6),st.mean(x[2]-x[1] for x in X),sum(1 for x in X if x[4]-x[3]>=6),st.mean(x[4]-x[3] for x in X)))
top=sorted(out.items(),key=lambda kv:-max(kv[1][2]-kv[1][1],kv[1][4]-kv[1][3]))[:12]
for k,x in top: print(k[-4:],'big targets',x[0],'two-term',x[1],'vs random',x[2],'| three-term',x[3],'vs random',x[4],'| record',b[k][1],'mean bits %.0f'%b[k][3])
