import sys,random,subprocess,os,collections,math
from covl import *
random.seed(3); ks=[k for k in B if 150<=len(B[k])<=235]; ks=random.sample(ks,6); n=0; W=collections.Counter()
for k in ks:
    p=P[k]; vs=[x for x in dict.fromkeys(replay(p,B[k])) if x not in p.start_set]; s=starts_of(p); t=list(p.targets); w=min(5,max(2,(len(vs)+len(s)+60+63)//64))
    inp=' '.join(map(str,[k,p.limit,len(s),*s,len(t),*t,len(vs),*vs,0]))+'\n'
    o=subprocess.run(['nice','-n','15',f'./vsm{w}','5','7','.3','.08','.8',str(len(vs)),'10','0'],input=inp,capture_output=True,text=True,env={**os.environ,'VSA_NM':'600','VSA_COV':'2','VSA_UP':'0','VSA_MS':'100'}).stdout
    allv=set(vs)|set(s); bad=0; tot=0
    for l in o.split('\n'):
        if l[:4]!='COV ': continue
        a,c,d=l.split('|'); a=a.split(); c=list(map(int,c.split())); d=set(map(int,d.split())); x=int(a[2]); K=allv-set(c)-{x}-d; sh=shape(p,K,c,x); tot+=1
        if sh=='?':
            bad+=1
            if n<4: n+=1; print(k,'limit bits %.1f'%math.log2(p.limit),'x',x,'chain',c,'dependents',len(d),'line',a, 'all in set:',all(z in allv for z in c), 'recipes of x over whole set', [(q,x-q) for q in allv if x-q in allv and x-q>=q][:3])
    print(k,len(vs),'cases',tot,'unexplained',bad)
