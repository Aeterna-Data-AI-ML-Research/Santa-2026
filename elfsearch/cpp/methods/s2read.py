"""s2read.py : batch s2, full (2,200 s) against short (880 s) restarts on the real records: runs, wins, level ends, wins per 100 CPU h"""
import re,collections
T=collections.defaultdict(lambda:[0,0,0,0.]); W=[]
for l in open('/Volumes/pics/kaggle/santa/work/farm/farm.log',errors='replace'):
    m=re.search(r' run (scored_\d+) (\d+) end ([+-]\d+) \[([^\]]*)\]',l)
    if not m or 'bench=s2 ' not in m[4]: continue
    a=re.search(r'arm=(\w+)',m[4])[1]; t=T[a]; d=int(m[3]); t[0]+=1; t[1]+=d<0; t[2]+=d<=0; t[3]+=2200/3600 if a=='full' else 880/3600
    if d<0: W.append('%s %s %s%d'%(l[:5],a,m[1][-4:]+' '+m[2]+' ',d))
for a,(n,w,v,h) in sorted(T.items()): print('s2 %-4s runs %3d, wins %d, level or better %2.0f %%, CPU h %.1f, wins per 100 CPU h %.1f'%(a,n,w,100*v/n,h,100*w/h))
print('s2 wins:',W)
