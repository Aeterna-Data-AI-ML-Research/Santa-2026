"""coinc.py : coincidences between targets (shared large factor, tiny difference) beyond chance, and whether the record program explains them"""
import math,collections,json,sys
from run_vsa import rd,P,replay
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B=rd(S+'live/best.csv')
tot=collections.Counter(); per={}
for k,p in P.items():
    if len(B[k])<75: continue
    V=set(replay(p,B[k]))|set(p.starts); T=sorted(x for x in p.targets if x>1e5); n=len(T); m=n*(n-1)/2
    if m<20: continue
    G=100*m      # expected false alarms per puzzle: about 0.6*m/G < 0.01
    un=[]
    for i in range(n):
        for j in range(i):
            a,b=T[i],T[j]; g=math.gcd(a,b)
            if g>G:
                # explained when some multiple/divisor chain is in V: g itself, or a value v with g|v that divides a or b
                ex=g in V or any(v%g==0 and v not in (a,b) and v<=a for v in V)
                tot['gcd',ex]+=1
                if not ex: un.append(('gcd',b,a,g))
            d=a-b
            if d*G<b:      # chance that two random numbers of this size are this close
                ex=d in V or any((a-v) in V and (b-v in V or v-b in V) for v in V if v<a) or any((v-a) in V and (v-b) in V for v in V if v>a)
                tot['close',ex]+=1
                if not ex: un.append(('close',b,a,d))
    per[k]=un
print(tot); c=collections.Counter(len(v) for v in per.values()); print('puzzles by number of unexplained coincidences',sorted(c.items()))
json.dump(per,open('coinc.json','w'))
for k in sorted(per,key=lambda k:-len(per[k]))[:4]: print(k,len(B[k]),per[k][:6])
