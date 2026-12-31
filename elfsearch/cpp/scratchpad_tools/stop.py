import re,glob,statistics as st,random,itertools,json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
T={};E={};W={}
for f in glob.glob(S+'live/logs/s[1-4].txt'):
    for l in open(f):
        a=l.split()
        if l[:6]=='trace ': T.setdefault(a[1],{})[a[4]]=float(a[7])
        elif l[:4]=='run ': E[a[1]]=int(re.search(r'min (\d+)',l)[1])-int(a[2])
        elif l[:4]=='WIN ': W[a[1]]=W.get(a[1],0)+1
K=[k for k in E if len(T[k])==4]; e=[min(E[k],-W[k]) if k in W else E[k] for k in K]
def cor(x,y):
    a,b=st.mean(x),st.mean(y); return sum((u-a)*(v-b) for u,v in zip(x,y))/(sum((u-a)**2 for u in x)*sum((v-b)**2 for v in y))**.5
print(len(K),'runs, end mean %.1f sd %.1f wins %d'%(st.mean(e),st.stdev(e),sum(x<0 for x in e)))
for s in ('2.57','1.32','0.68','0.35'):
    x=[T[k][s] for k in K]; print('s',s,'mean %.1f sd %.1f r with end %.2f'%(st.mean(x),st.stdev(x),cor(x,e)))
# actual saving on these runs for simple limits
for a,b in ((99,99),(15,99),(14.2,99),(15,7),(14.2,6.5)):
    c=w=0
    for k,z in zip(K,e):
        if T[k]['1.32']>a: c+=.42; continue
        if T[k]['0.68']>b: c+=.62; continue
        c+=1; w+=max(0,-z)
    print('stop above +%g at 42%%, +%g at 62%%: cost %.1f of %d, steps %d, steps per run-time %.2f'%(a,b,c,len(K),w,w/c))
# model: normal end, midpoints correlated .68 (42%) and .88 (62%); a doubling of the time shortens by 2 steps
random.seed(1); mu,sd=st.mean(e),st.stdev(e); r1,r2=.68,.88; N=40000
D=[]
for _ in range(N):
    z=random.gauss(0,1); a=r2*z+(1-r2*r2)**.5*random.gauss(0,1); b=r1/r2*a+(1-(r1/r2)**2)**.5*random.gauss(0,1); D.append((b,a,z))
for m,sh in ((.5,2),(1,0),(2,-2),(4,-4)):
    best=[]
    for q1 in (9,1,.5,0,-.3,-.6):
        for q2 in (9,.5,0,-.4,-.8):
            c=w=0
            for b,a,z in D[:15000]:
                if b>q1: c+=.42; continue
                if a>q2: c+=.62; continue
                c+=1; w+=max(0,round(-(mu+sh+sd*z)))
            best.append((w/c/m,q1,q2,w/15000))
    p=[x for x in best if x[1]==9 and x[2]==9][0]; g=max(best); print('time x%g: steps per unit, no stopping %.3f; best %.3f at limits %.1f %.1f sd (steps per started run %.2f)'%(m,p[0],g[0],g[1],g[2],g[3]))
