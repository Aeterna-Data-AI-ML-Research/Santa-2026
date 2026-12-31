import re,collections
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
day=0; prev=0; B=collections.OrderedDict()
for l in open(S+'farm/farm.log'):
    m=re.match(r'(\d\d):(\d\d) ',l)
    if not m: continue
    hh=int(m.group(1))
    if hh<prev-12: day+=1
    prev=hh; key=(day,hh//3*3); b=B.setdefault(key,collections.Counter())
    if ' run ' in l:
        t=re.search(r'\[(.*?)\]',l); t=t.group(1) if t else ''
        if re.search(r'lns=|st1=|st2=|small=',t): b['research']+=1; continue
        kind='long' if 'long' in t else 'reheat'
        b[kind]+=1; w=re.search(r'wall (\d+)',l); b['cpu']+=int(w.group(1))/3600 if w else 0
        if re.search(r'end -\d',l): b['shorter set']+=1
    if 'kaggle win' in l:
        g=re.search(r'(\d+) -> (\d+)',l); b['wins']+=1; b['steps']+=int(g.group(1))-int(g.group(2))
print('block      reheat  long  research  CPU-h  wins steps   steps per 10 CPU-h')
for (d,h),b in B.items(): print('day%d %02d-%02d %6d %5d %8d %7.0f %5d %5d   %.2f'%(d,h,h+3,b['reheat'],b['long'],b['research'],b['cpu'],b['wins'],b['steps'],10*b['steps']/max(b['cpu'],1)))
