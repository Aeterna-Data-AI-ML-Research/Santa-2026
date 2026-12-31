"""planted.py ids.. : do a puzzle's targets share big parts? (small differences between big targets, common factors, small remainders, smooth factorizations)"""
import sys,math,itertools,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
def smallf(n,lim=10**5):
    f=[];d=2
    while d<=lim and d*d<=n:
        while n%d==0: f.append(d); n//=d
        d+=1 if d==2 else 2
    return f,n
for k in sys.argv[1:]:
    k='scored_'+k[-4:]; p=P[k]; t=sorted(p.targets); bl=[x.bit_length() for x in t]; big=[x for x in t if x.bit_length()>=max(bl)-10]
    close=[];gc=[];rem=[]
    for a,b in itertools.combinations(big,2):
        d=abs(a-b); m=min(a,b).bit_length()
        if d.bit_length()<=m-8: close.append((m,d.bit_length()))
    for a,b in itertools.combinations(t,2):
        g=math.gcd(a,b)
        if g.bit_length()>=10 and g not in (a,b): gc.append(g.bit_length())
        if b%a==0: gc.append(-a.bit_length())
        r=min(b%a,a-b%a)
        if a.bit_length()>=16 and 0<r and r.bit_length()<=a.bit_length()-10: rem.append((a.bit_length(),b.bit_length(),r.bit_length()))
    sm=0; cof=[]
    for x in t:
        f,r=smallf(x)
        if r==1: sm+=1
        else: cof.append(r.bit_length())
    print(k,'targets',len(t),'bits',min(bl),'-',max(bl),'starts',p.starts,'| big',len(big),'pairs with small difference',len(close),sorted(close)[:6],'| pairs with common factor >=10 bits',len([g for g in gc if g>0]),sorted([g for g in gc if g>0])[-6:],'| one divides other',len([g for g in gc if g<0]),'| small remainders',len(rem),rem[:4],'| fully smooth (factors < 1e5)',sm,'| unfactored part bits',sorted(cof)[:12])
