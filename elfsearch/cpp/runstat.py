"""runstat.py FILES : outcome of Kaggle runs by start distance, length, setting and seconds"""
import re,sys,collections,statistics as st
rx=re.compile(r'run (scored_\d+) (\d+) (rough|best|near|melt) (\S+) up (\S+) (\S+) (\S+) start (\d+) unit (\d+)(?: ms (\d+))?(?: hi (\S+))? lengths (\[[\d, ]*\]) min (\d+) wall (\d+)'); R=[]; seen=set()
for f in sys.argv[1:]:
    for l in open(f,errors='replace'):
        m=rx.search(l)
        if m and m[0] not in seen: seen.add(m[0]); R.append(dict(id=m[1],b=int(m[2]),kind=m[3],up=f'{m[5]}/{m[6]}/{m[7]}',start=int(m[8]),ms=m[10],hi=m[11],end=int(m[13]),t=int(m[14])))
print(len(R),'runs, hours %.1f, gains %d'%(sum(r['t'] for r in R)/3600,sum(r['end']<r['b'] for r in R)))
def show(name,key):
    G=collections.defaultdict(list); [G[key(r)].append(r) for r in R]; print(name)
    for g in sorted(G,key=str): x=G[g]; print('  %-10s runs %4d h %6.1f | beat own start %3.0f%% | at record or better %3.0f%% | gains %3d | end above record %.2f'%(g,len(x),sum(r['t'] for r in x)/3600,100*st.mean(r['end']<r['start'] for r in x),100*st.mean(r['end']<=r['b'] for r in x),sum(r['end']<r['b'] for r in x),st.mean(r['end']-r['b'] for r in x)))
show('start above record',lambda r:r['kind']+' %02d'%min(r['start']-r['b'],9) if r['kind']!='melt' else 'melt'); show('record length',lambda r:'%03d'%(r['b']//25*25)); show('growth',lambda r:r['up'])
if any(r['ms'] for r in R): show('remainder search',lambda r:r['ms']); show('temperature',lambda r:r['hi'])
