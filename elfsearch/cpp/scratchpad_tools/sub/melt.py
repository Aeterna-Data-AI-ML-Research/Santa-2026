"""melt.py : melting curve by puzzle class from farm.log: mean length above the start, by temperature s, for runs that started from the record."""
import sys,json,re,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
B=[2.2,1.6,1.25,1.0,.85,.72,.62,.5,.4,.3,.2]
def bk(s): return min(B,key=lambda b:abs(b-s))
T=collections.defaultdict(lambda:collections.defaultdict(list)); E=collections.defaultdict(lambda:collections.defaultdict(list))
for l in open(S+'farm/farm.log'):
    if ' run scored_' not in l or 'lns' in l or 'big=' in l or 'st1' in l or 'st2' in l or 'feed=' in l and 'rec_' not in l: continue
    a=l.split(); k=a[2]; n0=int(a[3]); pr=[x.split(':') for x in a if re.fullmatch(r'\d\.\d+:\d+\.\d',x)]
    if not pr or float(pr[0][0])>2.4: continue
    c=cls(k); hi=bk(float(pr[0][0]))
    for s,m in pr: T[c][bk(float(s))].append(float(m)-n0)
    try: E[c][hi].append(int(a[5]))
    except Exception: pass
print('mean length above the start while at temperature s (runs counted in brackets)')
print('class  '+' '.join('%9.2f'%b for b in B))
for c in ('eq39','eq49','eq59','mix30','mix40','mix50'):
    print('%-6s '%c+' '.join(('%5.1f(%3d)'%(sum(v)/len(v),len(v)) if (v:=T[c][b]) else '    -    ') for b in B))
print('end of run above the start, by first temperature: mean, share ending at or below +0, wins')
for c in ('eq39','eq49','eq59','mix30','mix40','mix50'):
    print('%-6s '%c+' | '.join('%.2f: %+.1f %2.0f%% %d/%d'%(b,sum(v)/len(v),100*sum(1 for x in v if x<=0)/len(v),sum(1 for x in v if x<0),len(v)) for b in B if (v:=E[c][b])))
