"""Run one isolated puzzle per child process. Both engines use the same pfmt input."""
import argparse
import csv
import hashlib
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'santa_dev20'))
from benchmark import ElfVM, read_puzzles
from elfsearch.core import load_puzzle, replay

# Sefa Çiçek's HYPERWALK v3 demo settings, without any external variant bank.
HW_SHA = 'c305934dcd3b72ca25cbac22875a396039ca3aa223a3930c6b3124b9f48b02b5'
DEMO = '--cap 3 --T 0.25 --pu0 0.02 --pu1 0.0005 --rb 0.70 --pair 0.20 --deep 0.50 --chk 400 --cross 800000 --verbose'.split()
FLAGS = {'hyperwalk': DEMO, 'hw_fast': DEMO + ['--sched-tries','3','--sched-iters','2000'], 'residual': []}

def encode(p, prog):
    head = ['P',p.id,len(p.starts),*p.starts,len(p.targets),*p.targets,p.limit,p.registers,len(prog)]
    return ''.join(' '.join(map(str,row))+'\n' for row in [head,*prog])

def decode(p, prog, txt):
    lines = txt.splitlines()
    if not lines or lines[0].startswith(('U ', 'S ')):
        return prog
    tag, pid, start, length = lines[0].split()
    if tag != 'R' or pid != p.id or int(start) != len(prog) or int(length) != len(lines)-1:
        raise ValueError('bad output header')
    result = [[op,int(a),int(b),int(d)] for op,a,b,d in (s.split() for s in lines[1:])]
    if len(result) > len(prog):
        raise ValueError('solver regressed')
    return result

def run_one(p, initial, binary, flags, seconds, seed):
    payload = encode(p, initial)
    args = ['--time',str(seconds),'--seed',str(seed),*flags]
    t0 = time.perf_counter()
    r = subprocess.run([str(binary),*args], text=True, input=payload, capture_output=True,
                       timeout=seconds+40, check=True)
    wall = time.perf_counter()-t0
    if any(s in r.stderr for s in ['invalid input','too big','closure fail']):
        raise RuntimeError(r.stderr)
    result = decode(p,initial,r.stdout)
    peak = ElfVM.verify(p,result)
    return dict(seed=seed, budget=seconds, wall=round(wall,4), steps=len(result), peak=peak,
                log=r.stderr.strip(), program=result)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,help='build directory containing hyperwalk.cpp')
    parser.add_argument('--seconds',type=float,default=10)
    parser.add_argument('--seeds',type=int,nargs='+',default=[101,102,103,104,105])
    parser.add_argument('--engines',nargs='+',choices=list(FLAGS),default=list(FLAGS))
    parser.add_argument('--cases',nargs='+',default=['greedy','live'])
    parser.add_argument('--id',default='scored_0345')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--compiler',default='clang++')
    a = parser.parse_args()
    a.folder.mkdir(parents=True,exist_ok=True)
    p = read_puzzles(ROOT/'puzzles.csv',[a.id])[a.id]
    check = load_puzzle(ROOT/'puzzles.csv',a.id)
    settings = ['-O3','-std=c++20','-march=native']
    evidence = dict(puzzle=a.id, compiler=subprocess.check_output([a.compiler,'--version'],text=True).splitlines()[0],
                    compile_flags=settings, engines={}, cases={}, runs=[])
    binaries = {}
    for engine in a.engines:
        name = 'residual' if engine=='residual' else 'hyperwalk'
        source = ROOT/'residual.cpp' if name=='residual' else a.folder/'hyperwalk.cpp'
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if name=='hyperwalk' and digest!=HW_SHA:
            raise ValueError('Hyperwalk has changed. Check the source and pin its hash before benchmarking.')
        if name not in binaries:
            binaries[name] = (a.folder/name).resolve()
            subprocess.run([a.compiler,*settings,str(source),'-o',str(binaries[name])],check=True)
        evidence['engines'][engine] = dict(sha256=digest,flags=FLAGS[engine])
    for case in a.cases:
        if case=='greedy':
            initial = min((r['program'] for r in json.loads((ROOT/'runs/step1_greedy.json').read_text())
                           if r['instance']=='real' and r['real_id']==p.id),key=len)
        elif case=='nov20':
            initial = json.loads((ROOT/'runs/0345_nov20.json').read_text())
        elif case=='live':
            with open(ROOT.parent/'submission_124472.csv') as f:
                initial = json.loads(next(r['program'] for r in csv.DictReader(f) if r['id']==p.id))
        else:
            initial = json.loads(Path(case).read_text())
        orig = set(replay(check,initial))
        evidence['cases'][case] = dict(steps=len(initial),peak=ElfVM.verify(p,initial),program=initial,
            sha256=hashlib.sha256(encode(p,initial).encode()).hexdigest())
        for i,seed in enumerate(a.seeds):
            j = i%len(a.engines)
            for engine in a.engines[j:]+a.engines[:j]:
                binary = binaries['residual' if engine=='residual' else 'hyperwalk']
                row = run_one(p, initial, binary, FLAGS[engine], a.seconds, seed)
                new = set(replay(check,row['program']))
                row.update(engine=engine,case=case,added=len(new-orig),removed=len(orig-new))
                evidence['runs'].append(row)
                a.out.write_text(json.dumps(evidence)+'\n')
                print(case,seed,engine,row['steps'],row['wall'],row['peak'],row['log'][-230:],flush=True)
        for e in a.engines:
            vals = [r['steps'] for r in evidence['runs'] if r['case']==case and r['engine']==e]
            print(case,e,vals,statistics.median(vals),flush=True)

if __name__ == '__main__':
    main()
