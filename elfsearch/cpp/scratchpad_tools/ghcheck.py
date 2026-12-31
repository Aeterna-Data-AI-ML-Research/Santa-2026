"""ghcheck.py : does 'public frontier + PGKM16 repository' give the score the jumping teams landed on (123,288)? Per-puzzle minimum of a public frontier table and the repository's branch tables."""
import csv,json,glob,os
csv.field_size_limit(10**9)
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
def rd(f):
    L={}
    for r in csv.reader(open(f,encoding='utf-8-sig',errors='replace')):
        if len(r)>=2 and r[0].startswith('scored_') and r[1][:1]=='[':
            try: L[r[0]]=len(json.loads(r[1]))
            except Exception: pass
    return L
pub=rd(S+'poll/k_ozertuu__santa-2026-public-frontier-lb-123-556/submission.csv'); print('public frontier table',sum(pub.values()))
allb=dict(pub); best1=None
for f in sorted(glob.glob(S+'gh_pgkm/files/*/best.csv')):
    if os.path.getsize(f)<100000: continue
    L=rd(f); m={k:min(pub[k],L.get(k,10**9)) for k in pub}; t=sum(m.values())
    print('  + %-32s alone %d -> merged with public %d'%(f.split('/')[-2],sum(L.values()),t))
    for k in pub: allb[k]=min(allb[k],L.get(k,10**9))
print('public + ALL branches:',sum(allb.values()),'| puzzles shorter than public:',sum(allb[k]<pub[k] for k in pub),'steps',sum(pub[k]-allb[k] for k in pub))
old=rd(S+'gh_pgkm/best_before_merge.csv'); new=rd(S+'live/best.csv')
print('ours before',sum(old.values()),'after',sum(new.values()),'| our file is shorter than public+repository on',sum(new[k]<allb[k] for k in pub),'puzzles by',sum(allb[k]-new[k] for k in pub if new[k]<allb[k]),'steps')
