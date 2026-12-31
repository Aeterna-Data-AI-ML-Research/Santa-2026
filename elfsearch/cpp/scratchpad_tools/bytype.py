import re,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
L=[l for l in open(S+'farm/farm.log')]; last={}; C=collections.defaultdict(collections.Counter); half=len(L)//2
for i,l in enumerate(L):
    if ' run ' in l:
        m=re.match(r'\d\d:\d\d run (\S+) ',l); t=re.search(r'\[(.*?)\]',l); t=t.group(1) if t else ''
        if not m or re.search(r'lns=|st1=|st2=|small=',t): continue
        kind='long from scratch' if 'long' in t else 'reheat, exploring' if 'explore' in t else 'reheat, follow-up of a fresh record' if ('follow' in t or 'fresh' in t) else 'reheat, other' if 'reheat' in t else 'other: '+t[:24]
        w=re.search(r'wall (\d+)',l); per='older half' if i<half else 'newer half'
        C[(kind,per)]['runs']+=1; C[(kind,per)]['cpu']+=int(w.group(1))/3600 if w else 0; last[m.group(1)]=(kind,per)
    elif 'kaggle win' in l:
        g=re.search(r'kaggle win (\S+) (\d+) -> (\d+)',l)
        if g and g.group(1) in last: C[last[g.group(1)]]['wins']+=1; C[last[g.group(1)]]['steps']+=int(g.group(2))-int(g.group(3))
print('%-40s %-10s %5s %6s %5s %5s  steps per 10 CPU-h'%('type','period','runs','CPU-h','wins','steps'))
for (k,per),c in sorted(C.items()):
    if c['runs']>=8: print('%-40s %-10s %5d %6.0f %5d %5d  %.2f'%(k,per,c['runs'],c['cpu'],c['wins'],c['steps'],10*c['steps']/max(c['cpu'],1)))
