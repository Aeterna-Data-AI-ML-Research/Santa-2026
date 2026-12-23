"""Recompute all tables from the raw evidence and replay all reported improvements."""
from setup_cases import here,root, read_csv,read_puzzles,ElfVM
from compare import DEMO,HW_SHA
from elfsearch.core import load_puzzles,replay
import os,sys,json,statistics,re,hashlib
os.chdir(here)
def read(name):return json.load(open(name))
def dump(name,x):open(name,'w').write(json.dumps(x,ensure_ascii=False,indent=1)+'\n')
def runs(*labels):
    return [json.loads(l) for label in labels for l in open(label+'/results.jsonl')]
def stat(r,key):
    m=re.search(r'(?:^| )'+key+r'=(\d+)',r['log'])
    return int(m[1]) if m else 0
p=load_puzzles(root/'puzzles.csv')
live=read_csv(root.parent/'submission_124472.csv')
vm=read_puzzles(root/'puzzles.csv',live)
hist=read('fixtures.json')
assert len(set(sum(hist['splits'].values(),[])))==170
fixtures={c:read(root/f'runs/0345_{c}-bench.json')['cases'][c]['program'] for c in ('greedy','nov20','live')}
def check(rows,typ):
    assert len({(r['engine'],r['case'],r['seed']) for r in rows})==len(rows)
    for r in rows:
        k=r['id']
        start=(fixtures[r['case']] if typ=='focus' else hist['programs'][k] if typ=='archive' else live[k])
        prog=r.get('program',start)
        assert len(start)==r['start'] and len(prog)==r['steps']
        assert ElfVM.verify(vm[k],prog)==r['peak']
        a,b=set(replay(p[k],start)),set(replay(p[k],prog))
        assert (len(b-a),len(a-b))==(r['added'],r['removed'])
        if r['gain'] and r['engine'] not in ('hw','base'):assert len(a-b)>=5 and len(b-a)>=2
def metrics(rows):
    return dict(n=len(rows),steps=[r['steps'] for r in rows],wins=sum(r['gain']>0 for r in rows),
        median=statistics.median(r['steps'] for r in rows),best=min(r['steps'] for r in rows),total=sum(r['gain'] for r in rows),
        wall=round(sum(r['wall'] for r in rows),3),peak_population=max(stat(r,'peak_pop') for r in rows),
        **{k:sum(stat(r,k) for r in rows) for k in ['tried','cross','kept','factor','replacements','walks','screened','cycles','better']})
engines=['hw','base','random','heuristic','tree','pop','neural','graph','rl','hybrid','refined']
focus=runs('baseline','experiment','mixed','revised')
check(focus,'focus')
scores={}
for m in engines:
    row={}
    for c in fixtures:
        sub=sorted([r for r in focus if r['case']==c and r['engine']==m],key=lambda r:r['seed'])
        assert [r['seed'] for r in sub]==[811,812,813]
        row[c]=metrics(sub)
    print(m,[v['steps'] for v in row.values()])
    scores[m]=row
archive=runs('history','comparison','crossbench')
check(archive,'archive')
study={}
for m in ['hw','base','tree','pop','neural','graph','rl','hybrid']:
    subset=[r for r in archive if r['engine']==m]
    assert sorted(r['id'] for r in subset)==sorted(hist['splits']['study'])
    study[m]=metrics(subset)
    study[m]['wins_ids']=[(r['id'],r['start'],r['steps'],r['added'],r['removed']) for r in subset if r['gain']]
    print(m,study[m]['wins_ids'])
if '--pilot' in sys.argv:
    dump('preview.json',dict(scores=scores,archive=study))
    sys.exit()
longer=runs('longer')
assert len(longer)==12
check(longer,'focus')
scale={}
for name in ('scale','scale_hybrid'):
    rows=runs(name);check(rows,'live')
    assert sorted(r['id'] for r in rows)==sorted(live)
    sub=metrics(rows);del sub['steps']
    sub['active']=sum(stat(r,'cycles')>0 for r in rows)
    sub['mutated']=sum(stat(r,'tried')>0 for r in rows)
    sub['walked']=sum(stat(r,'walks')>0 for r in rows)
    sub['wins_ids']=[r['id'] for r in rows if r['gain']]
    print(name,sub)
    scale[name]=sub
sources={f:(root/f if f=='residual.cpp' else here/f).read_text() for f in ['residual.cpp','learn.cpp','policy.hpp','hybrid.hpp','models.txt','short.txt']}
evidence=dict(strategy='six_phase',sources=sources,hashes={k:hashlib.sha256(v.encode()).hexdigest() for k,v in sources.items()},
    fixtures=fixtures,engines=engines,hw_sha=HW_SHA,flags=DEMO,focus=focus+longer,scores=scores,
    archive=study,scale=scale,training=read('training.json'),refit=read('refit.json'),notes=read('notes.json'))
dump(root.parent/'santa_dev20/strategies/six_phase.json',evidence)
