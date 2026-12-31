import re,collections,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
c=collections.Counter(); cpu=collections.Counter(); wins=[]; byh=collections.defaultdict(collections.Counter)
for l in open(S+'farm/farm.log'):
    m=re.match(r'(\d\d):(\d\d) run (\S+) (\d+) (.*?)\[(.*?)\].*?wall (\d+).*@(\S+)',l)
    if not m: continue
    hh=int(m.group(1)); t=m.group(6); res=m.group(5); w=int(m.group(7)); host=m.group(8)[:3]
    kind='research: leaf re-solve' if 'lns=' in t else 'research: staged' if ('st1=' in t or 'st2=' in t) else 'research: small class' if 'small=' in t else 'long run' if 'long' in t else 'reheat' if ('reheat' in t or 'explore' in t) else 'other'
    byh[hh][(kind,'aws' if host=='aws' else 'home')]+=w/3600
    if 'WIN' in res or 'win' in res.lower(): wins.append(l[:90])
print('CPU hours finished per hour of the day (home machines | AWS):')
kinds=['reheat','long run','research: leaf re-solve','research: staged','research: small class','other']
for hh in sorted(byh):
    if hh<6: continue
    print('%02d:00'%hh,' '.join('%s %.1f|%.1f'%(k.split(': ')[-1],byh[hh][(k,'home')],byh[hh][(k,'aws')]) for k in kinds if byh[hh][(k,'home')]+byh[hh][(k,'aws')]>0))
