import os,ast
f='/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py'; t=open(f).read()
a="    if r.get('x'): log('x',k,'job',r.get('job')"
assert t.count(a)==1
new="    if RESEARCH and len(s)>3 and s[2].isdigit() and int(s[2])==b and not r.get('stop') and all(x.isdigit() for x in s[3:]): open(F+'ends0.jsonl','a').write(json.dumps({'id':k,'b':b,'tag':r.get('tag'),'seed':r.get('seed'),'vals':list(map(int,s[3:]))})+'\\n')      # 31 Dec, test bench: the run's first equal-length state of its cooled half is kept, to test own end states as fresh starting points (scratchpad mkown0.py)\n"
t=t.replace(a,new+a); ast.parse(t)
open(f+'.new','w').write(t); os.replace(f+'.new',f); print('patched')
