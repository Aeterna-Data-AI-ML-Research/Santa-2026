"""Run timed and fixed-count searches. One isolated puzzle per process."""
import argparse, csv, json, hashlib, time, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from setup_cases import here, root, read_csv, read_puzzles, ElfVM, encode
from compare import decode, DEMO, HW_SHA, load_puzzle, replay
from elfsearch.core import load_puzzles
os.chdir(here)
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('suite',choices=['train','val','study','focus','live',' pilot'.strip()])
    cli.add_argument('label')
    cli.add_argument('--modes',nargs='+',default=['random'])
    cli.add_argument('--time',type=float,default=1)
    cli.add_argument('--seeds',type=int,nargs='+',default=[612])
    cli.add_argument('--count',type=int,default=0)
    cli.add_argument('--workers',type=int,default=5)
    cli.add_argument('--cases',nargs='+',default=['greedy','nov20','live'])
    cli.add_argument('--build',type=Path,default=Path('/private/tmp/s6'))
    a=cli.parse_args()
    dest=Path(a.label);dest.mkdir(exist_ok=True,parents=True)
    fix=json.load(open('fixtures.json'))
    current=read_csv(root.parent/'submission_124472.csv')
    p=read_puzzles(root/'puzzles.csv',current)
    ref=load_puzzles(root/'puzzles.csv')
    if a.suite=='focus':
        inputs={c:('scored_0345',json.load(open(root/f'runs/0345_{c}-bench.json'))['cases'][c]['program']) for c in a.cases}
    elif a.suite=='live':inputs={k:(k,v) for k,v in current.items()}
    else:
        keys=fix['splits']['train'][:5] if a.suite=='pilot' else fix['splits'][a.suite]
        inputs={k:(k,fix['programs'][k]) for k in keys}
    modes=a.modes
    jobs=[]
    for i,(c,(k,v)) in enumerate(inputs.items()):
        ElfVM.verify(p[k],v)
        for j,seed in enumerate(a.seeds):
            offset=(i+j)%len(modes)
            for m in modes[offset:]+modes[:offset]:jobs.append((c,k,v,seed,m))
    build=a.build.resolve()
    if 'hw' in modes:assert hashlib.sha256((build/'hyperwalk.cpp').read_bytes()).hexdigest()==HW_SHA
    def one(job):
        c,k,prog,seed,m=job
        name={'hw':'hyperwalk','base':'residual'}.get(m,'learn')
        flags=DEMO if m=='hw' else [] if m=='base' else ['--mode',m,'--n',str(a.count)]
        args=[str(build/name),'--time',str(a.time),'--seed',str(seed),*flags]
        orig=set(replay(ref[k],prog))
        start=time.perf_counter()
        r=subprocess.run(args,text=True,input=encode(p[k],prog),capture_output=True,timeout=max(75,3*a.time))
        wall=time.perf_counter()-start
        if r.returncode or any(x in r.stderr for x in ('invalid input','too big','closure fail')):raise ValueError((k,m,r.returncode,r.stderr[-600:]))
        if a.count:
            (dest/f'{k}-{seed}.tsv').write_text(r.stdout)
            return {'id':k,'seed':seed,'rows':r.stdout.count('\n'),'seconds':wall,'log':r.stderr}
        result=decode(p[k],prog,r.stdout)
        peak=ElfVM.verify(p[k],result)
        post=set(replay(ref[k],result))
        d=dict(id=k,case=c,seed=seed,engine=m,start=len(prog),steps=len(result),gain=len(prog)-len(result),peak=peak,added=len(post-orig),removed=len(orig-post),wall=round(wall,5),budget=a.time,log=r.stderr.strip())
        if len(result)<len(prog):d['program']=result
        return d
    with ThreadPoolExecutor(max_workers=a.workers) as pool,open(dest/'results.jsonl','w') as f:
        for i,row in enumerate(pool.map(one,jobs)):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            if a.suite=='focus' or row.get('gain') or i%25==0:
                print(i,row['id'],row.get('case'),row.get('engine'),row.get('gain'),row.get('steps'),row.get('wall'),row.get('log','')[-120:],flush=True)
if __name__=='__main__':main()
