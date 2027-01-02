"""ms6read.py [BENCH] [CTL] : equal-CPU comparison per start program. For each start with every arm's runs complete: did the arm shorten the start, and by how much (best of the arm's runs)"""
import re,sys,collections,statistics as st
S='/Volumes/pics/kaggle/santa/work/'; BN=sys.argv[1] if len(sys.argv)>1 else 'ms6'; C=sys.argv[2] if len(sys.argv)>2 else 'c25'; T=collections.defaultdict(lambda:collections.defaultdict(list)); need={'c25':1,'h5':2,'h10':4,'w60':1}
for l in open(S+'farm/farm.log',errors='replace'):
    if ' run scored_' not in l or 'bench=%s '%BN not in l: continue
    m=re.search(r'run scored_\d+ (\d+) end ([+-]\d+) ',l); T[re.search(r'feed=(\S+?)[ \]]',l)[1]][re.search(r'arm=(\w+)',l)[1]].append(int(m[2]))
arms=sorted({a for d in T.values() for a in d},key=lambda a:a!=C); print('runs',sum(len(v) for d in T.values() for v in d.values()),'starts seen',len(T))
for a in arms:
    n=need.get(a,1); X=[min(d[a]) for d in T.values() if len(d[a])>=n]; P=[(min(d[a]),min(d[C])) for d in T.values() if len(d[a])>=n and len(d[C])>=need.get(C,1)]
    if not X: continue
    df=[x-y for x,y in P]; e=st.stdev(df)/len(df)**.5 if len(df)>1 else 0
    print('%-4s starts %3d shortened %3d = %3.0f %% | pairs %3d: won alone %d, %s alone %d | best length against %s %+.2f +- %.2f'%(a,len(X),sum(x<0 for x in X),100*sum(x<0 for x in X)/len(X),len(P),sum(x<0<=y for x,y in P),C,sum(y<0<=x for x,y in P),C,st.mean(df) if df else 0,e))
