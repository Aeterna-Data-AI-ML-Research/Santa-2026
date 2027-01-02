"""mkold.py N : bench=ms6, run length and temperature at equal CPU time (880 s per arm and start). Starts: our own earlier programs of 23-27 Dec that were shortened since by 2-5 steps,
classes eq39 / mix30 / mix40, 120-230 steps. Arms: c25 = today's short run (.68 -> .44); h5 = 2 runs of 440 s (.68 -> .56); h10 = 4 runs of 220 s (.68 -> .62); w60 = .60 -> .42"""
import sys,os,json,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P,replay,feed_x
S='/Volumes/pics/kaggle/santa/work/'; B=rd(S+'live/best.csv'); G=json.load(open(S+'oldprogs.json')); R=json.load(open(S+'resid.json')); random.seed(6)
def cls(k):
    b=[t.bit_length() for t in P[k].targets]; m=sum(b)/len(b); return ('eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny') if R[k][1] else 'mix%d'%(10*int(m//10))
C=[]
for k,v in G.items():
    L=[int(x) for x in v if 2<=int(x)-len(B[k])<=5]
    if L and cls(k) in ('eq39','mix30','mix40') and 120<=max(L)<=230: C.append((k,max(L)))
random.shuffle(C); C=C[:int(sys.argv[1])]; new=[]; import collections
print('starts',len(C),collections.Counter(cls(k) for k,_ in C),'gaps',collections.Counter(L-len(B[k]) for k,L in C)); os.makedirs(S+'farm/feeds',exist_ok=True)
for k,L in C:
    p=G[k][str(L)]; v=[x for x in dict.fromkeys(replay(P[k],p)) if x not in P[k].start_set]; assert len(v)==L,(k,L,len(v)); n='old_%s_%d'%(k[-4:],L); open(S+'farm/feeds/%s.txt'%n,'w').write(feed_x(P[k],v,[]))
    g=[]
    for a,sec,hi,st,c in (('c25',880,.68,2.5,1),('h5',440,.68,5,2),('h10',220,.68,10,4),('w60',880,.60,2.5,1)):
        g+=['%s %d a40=99 a60=99 bench=ms6 arm=%s feed=%s b=%d raw=1 hi=%s lo=0.25 up=%s eng=el3 env=VSA_STRETCH:%s'%(k[-4:],sec,a,n,L,hi,.0375,st)]*c
    random.shuffle(g); new+=g
q=S+'farm/queue.txt'; o=[l for l in open(q).read().split('\n') if l.strip()]; open(q+'.tmp','w').write('\n'.join(new+o)+'\n'); os.replace(q+'.tmp',q); print('test lines',len(new),'CPU h %.0f'%(sum(int(l.split()[1]) for l in new)/3600),'queue',len(new+o)); print(new[0])
