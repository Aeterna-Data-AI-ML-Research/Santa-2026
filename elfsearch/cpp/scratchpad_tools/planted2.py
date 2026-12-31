"""planted2.py : smoothness of targets, mixed-size puzzles against random-size ones (a planted product structure would show as far more smooth targets)"""
import sys,json,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
b=json.load(open(S+'live/bound.json'))
def cof(n,lim=30000):
    d=2
    while d<=lim and d*d<=n:
        while n%d==0: n//=d
        d+=1 if d==2 else 2
    return n
random.seed(1)
def stat(ids,name):
    tot=sm=half=0
    for k in ids:
        for x in P[k].targets:
            if x.bit_length()<30: continue
            c=cof(x); tot+=1; sm+=c==1 or c<30000**2 and c.bit_length()<=30 and c<=30000; half+=c.bit_length()<=x.bit_length()//2
    print(name,'puzzles',len(ids),'targets >=30 bits',tot,'| all prime factors < 30000: %.1f%%'%(100*sm/tot),'| largest part <= half the bits: %.1f%%'%(100*half/tot))
mixed=[k for k,v in b.items() if v[4]>3 and 40<=v[3]<=46.5]; rnd=[k for k,v in b.items() if v[4]<=3 and v[3]>=36]
stat(random.sample(mixed,min(40,len(mixed))),'mixed 40-46 bits'); stat(random.sample(rnd,min(40,len(rnd))),'random-size      ')
tot=half=0
for i in range(4000):
    x=random.getrandbits(random.randint(30,55))|1<<29; c=cof(x); tot+=1; half+=c.bit_length()<=x.bit_length()//2
print('truly random numbers: largest part <= half the bits: %.1f%%'%(100*half/tot))
