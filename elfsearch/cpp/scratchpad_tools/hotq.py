"""hotq.py : queue HOT reheats of large-target records (48-60 bits, 199 puzzles, 41,900 steps, 1 ever improved by us).
28 Dec finding: at s 0.64 a 52-bit record sits only +0.5 above itself (mid band: +1.6 to +3), 18 of 31 reheats ended exactly level: the reheat is too cold there.
Starts 1.0 / 1.5 / 2.2 with the growth and the time a standard run has from that temperature on (up=.6*(1-f0/.8)^2, secs=(1-f0)*5500*len/160)."""
import sys,json,math,random
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); bd=json.load(open(S+'live/bound.json')); random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1); per=int(sys.argv[2]) if len(sys.argv)>2 else 8
G={'48-52 mixed':[k for k in B if 48<=bd[k][3]<52 and bd[k][4]>3],'48-52 same':[k for k in B if 48<=bd[k][3]<52 and bd[k][4]<=3],'56-60 same':[k for k in B if bd[k][3]>=56]}
out=[]
for g,ks in G.items():
    ks=[k for k in ks if len(B[k])<=280]; random.shuffle(ks); print(g,len(ks),'->',[ (k[-4:],len(B[k])) for k in ks[:per]])
    for k in ks[:per]:
        for hi in (1.0,1.5,2.2):
            f0=.9*math.log(5/hi)/math.log(20); out.append({'id':k,'vals':None,'from':0,'kind':'hot','a40':99,'a60':99,'hi':hi,'up':round(.6*(1-f0/.8)**2,3),'secs':int((1-f0)*5500*max(1,len(B[k])/160))})
random.shuffle(out); open(S+'farm/stage2.jsonl','a').write(''.join(json.dumps(d)+'\n' for d in out)); print('queued',len(out),'CPU h',round(sum(d['secs'] for d in out)/3600))
