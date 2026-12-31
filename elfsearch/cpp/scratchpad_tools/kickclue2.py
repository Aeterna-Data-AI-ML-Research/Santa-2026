"""kickclue2.py : the IN side of the 13 exact wins. W = start - O + I. How many new values have no new parent (in-roots), does one new value sit above all the
others, and how do the new values chain (longest chain of new values, new values that are used by 2+ values / serve 2+ targets)?"""
import sys,json,statistics,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
sys.path.insert(0,S); sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from region import derive
E=json.load(open(S+'essence3.json')); R=[]
print('puzzle | out in | in-roots, cover | longest new chain | new values serving 2+ targets | largest group of new values under one in-root | out-roots whose BOTH parents stay')
for e in E:
    k,fd=e[0],e[1]; X=e[-1]; O=set(X['O']); I=set(X['I']); t=open(S+'farm/feeds/'+fd+'.txt').read().split(); L=int(t[1]); ns=int(t[2]); st=set(int(x) for x in t[3:3+ns]); nt=int(t[3+ns]); tg=set(int(x) for x in t[4+ns:4+ns+nt]); nv=int(t[4+ns+nt]); A=set(int(x) for x in t[5+ns+nt:5+ns+nt+nv])
    W=(A-O)|I; PR=derive(W,st,L)[0]
    if PR is None: print(k,'win set not derivable'); continue
    anc={}
    def an(v):
        if v in st: return frozenset()
        if v not in anc: a,b=PR[v]; anc[v]=frozenset({v})|an(a)|an(b)
        return anc[v]
    dep=collections.Counter()
    for g in tg:
        for v in an(g): dep[v]+=1
    roots=[v for v in I if PR[v][0] not in I and PR[v][1] not in I]
    need=set(I); cover=[]; big=0
    while need:
        r=max(roots,key=lambda r:len({v for v in need if r in an(v)})); c={v for v in need if r in an(v)}
        if not c: break
        big=max(big,len(c)); cover.append(r); need-=c
    ch={}
    def cl(v):
        if v not in I: return 0
        if v not in ch: ch[v]=1+max(cl(PR[v][0]),cl(PR[v][1]))
        return ch[v]
    lc=max(cl(v) for v in I); sh=sum(1 for v in I if dep[v]>=2 and v not in tg)
    R.append((len(O),len(I),len(roots),len(cover),lc,sh,big))
    print('%s | %3d %3d | %3d %3d | %3d | %3d | %3d'%(k[-4:],len(O),len(I),len(roots),len(cover),lc,sh,big))
print('medians: in-roots %s, cover %s, longest new chain %s, new shared %s, largest group %s'%tuple(statistics.median(r[i] for r in R) for i in (2,3,4,5,6)))
