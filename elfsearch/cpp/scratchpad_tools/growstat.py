"""growstat.py : how often does PGKM16's "growth" from-scratch method end at record length? All growth ends in their logs (gh_pgkm/extra, data only) against our records now."""
import json,glob,sys,os,re,csv,collections,statistics as st
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
csv.field_size_limit(10**9); S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; B={k:len(v) for k,v in rd(S+'live/best.csv').items()}; R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
for f in sorted(glob.glob(S+'gh_pgkm/extra/*')):
    n=os.path.basename(f)
    if 'grow' not in n or '/._' in f: continue
    rows=[]; keys=None
    if f.endswith('.jsonl'):
        for l in open(f):
            try: d=json.loads(l)
            except ValueError: continue
            k='scored_'+str(d.get('k',d.get('id','')))[-4:]; L=d.get('len') or d.get('set') or d.get('best')
            if isinstance(d.get('prog'),list): L=len(d['prog'])
            keys=keys or [x for x in d if x!='prog']; 
            if k in B and isinstance(L,int): rows.append((k,L,d.get('secs') or d.get('budget') or d.get('t')))
    elif f.endswith('.csv'):
        for d in csv.DictReader(open(f)):
            keys=keys or list(d); k='scored_'+str(d.get('k') or d.get('puzzle') or d.get('id') or '')[-4:]
            t=next((v for v in d.values() if v and v[:2]=='[['),None); L=t.count('[')-1 if t else int(float(d.get('len') or d.get('set') or 0))
            if k in B and L: rows.append((k,L,d.get('secs')))
    if not rows: print('%-62s no rows, keys %s'%(n[:62],keys)); continue
    g=[L-B[k] for k,L,_ in rows if B[k]>=120 and cls(k) in('eq39','mix30','mix40')]
    print('%-62s ends %3d | 120+ in our classes %3d'%(n[:62],len(rows),len(g)),'| gap to our record: median %s, at +0 %d, +1 %d, +2 %d'%(st.median(g),sum(x==0 for x in g),sum(x==1 for x in g),sum(x==2 for x in g)) if g else '','| secs',collections.Counter(str(s)[:7] for _,_,s in rows).most_common(2),'| keys',keys[:9])
