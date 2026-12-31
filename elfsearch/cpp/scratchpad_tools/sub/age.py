"""age.py : reheat win rate by who last changed the record and how long before the run (record history from the notebook versions nb_v*/submission.csv)."""
import sys,json,re,os,glob,collections,time,pickle
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
R=json.load(open(S+'resid.json'))
def cls(k):
    p=P[k]; b=[t.bit_length() for t in p.targets]; m=sum(b)/len(b)
    if R[k][1]: return 'eq%d'%(10*round((m+1)/10)-1) if m>30 else 'tiny'
    return 'mix%d'%(10*int(m//10))
own=collections.defaultdict(set)
for l in open('/Volumes/pics/kaggle/santa/elfsearch/cpp/wins.jsonl'):
    try: w=json.loads(l); own[w['id']].add(w['new'])
    except Exception: pass
C=S+'sub/age_hist.pkl'
if os.path.exists(C): H=pickle.load(open(C,'rb'))
else:
    V=sorted((os.path.getmtime(f),f) for f in glob.glob(S+'nb_v*/submission.csv')); H=collections.defaultdict(list); prev={}
    for t,f in V:
        try: B=rd(f)
        except Exception: continue
        for k,pg in B.items():
            n=len(pg)
            if k in prev and n<prev[k]: H[k].append((t,n,'own' if n in own[k] else 'public'))
            prev[k]=n
    H=dict(H); pickle.dump(H,open(C,'wb'))
print('record changes seen in the notebook versions:',sum(len(v) for v in H.values()),'own',sum(1 for v in H.values() for x in v if x[2]=='own'),'public',sum(1 for v in H.values() for x in v if x[2]=='public'))
# farm.log times: HH:MM, day rolls when the clock goes back
day=time.mktime((2026,12,27,0,0,0,0,0,-1)); prev=0; T=collections.defaultdict(lambda:[0,0,0])
for l in open(S+'farm/farm.log'):
    m=re.match(r'(\d\d):(\d\d) ',l)
    if not m: continue
    tod=int(m.group(1))*3600+int(m.group(2))*60
    if tod<prev-3600: day+=86400
    prev=tod
    if ' run scored_' not in l or 'lns' in l or 'big=' in l or 'st1' in l or 'st2' in l or ('feed=' in l and 'rec_' not in l): continue
    a=l.split(); k=a[2]
    try: e=int(a[5]); wall=int(a[a.index('wall')+1])
    except Exception: continue
    pr=[x for x in a if re.fullmatch(r'\d\.\d+:\d+\.\d',x)]
    if not pr or float(pr[0].split(':')[0])>0.8: continue
    t0=day+tod-wall; ch=[x for x in H.get(k,[]) if x[0]<=t0+1800]
    if not ch: st='unchanged since 23 Dec'
    else:
        age=(t0-ch[-1][0])/3600; st='%s change, %s before'%(ch[-1][2],'under 6 h' if age<6 else '6-24 h' if age<24 else 'over 24 h')
    c=cls(k); g='eq39/mix30/mix40' if c in ('eq39','mix30','mix40') else 'other classes'
    for key in (('all',st),(g,st)):
        t=T[key]; t[0]+=1; t[1]+=e<0; t[2]+=-e if e<0 else 0
for key in sorted(T): t=T[key]; print('%-18s %-34s runs %4d  wins %3d (%4.1f%%)  steps %3d'%(*key,*t[:2],100*t[1]/t[0],t[2]))
