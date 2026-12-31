import json,re,glob,csv
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
b=json.load(open(S+'live/bound.json'))
out={}
def note(k,o):
    out.setdefault(k,[]).append(o)
txt=''
for f in glob.glob(S+'r1[01]logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+[D+'slowmac.log',S+'slowmac_r9a.log']:
    try: txt+=open(f).read().replace('\\n','\n')+'\n'
    except Exception as e: print('skip',f,e)
for m in re.finditer(r'WIN (scored_\d+) (\d+) (\d+)',txt): note(m.group(1),'W')
for m in re.finditer(r'run (scored_\d+) \d+ stopped at (\d+)%',txt): note(m.group(1),'s'+m.group(2))
for m in re.finditer(r'run (scored_\d+) \d+ end ([+-]\d+)',txt): note(m.group(1),'e'+m.group(2))
for m in re.finditer(r'run (scored_\d+) (\d+) slow.*?lengths \[(\d+)\]',txt): note(m.group(1),'e%+d'%(int(m.group(3))-int(m.group(2))))
started=set(re.findall(r'(?:run|WIN|trace|start) (scored_\d+)',txt))|set(re.findall(r'(scored_\d+)',open(D+'slowmac.log').read()))
rows=[]
for k in sorted(set(out)|started):
    v=b[k]
    if v[4]<=3: continue
    o=sorted(set(out.get(k,['?'])))
    win='W' in o or any(x.startswith('e-') for x in o)
    rows.append((v[3],v[1],k[-4:],round(v[4],1),win,' '.join(o)))
rows.sort()
for r in rows: print('%.1f %3d %s sd %.1f %s %s'%(r[0],r[1],r[2],r[3],'WIN' if r[4] else '   ',r[5]))
def tab(key,name):
    d={}
    for r in rows:
        if r[5]=='?': continue
        d.setdefault(key(r),[0,0]); d[key(r)][1]+=1; d[key(r)][0]+=r[4]
    print(name,{k:'%d/%d'%tuple(v) for k,v in sorted(d.items())})
tab(lambda r:int(r[0]//2*2),'by bits')
tab(lambda r:int(r[1]//10*10),'by steps')
tab(lambda r:int(r[3]//2*2),'by sd')
c11=json.load(open(S+'cand11.json')); c12=json.load(open(S+'cand12.json'))
left=[k for k in c11 if k not in started]
print('cand11 never started',len(left),' '.join(k[-4:] for k in left))
json.dump({'left11':left,'started':sorted(started)},open(S+'cand13.json','w'))
