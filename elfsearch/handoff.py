"""Follow-up on the 60-second greedy case. Pass only the emitted register program."""
import json
import hashlib
from pathlib import Path
import argparse
import time
from compare import ROOT, FLAGS, read_puzzles, run_one, replay, load_puzzle, HW_SHA

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help="build directory from compare.py")
    parser.add_argument('--out', type=Path, help="default is handoff.json in the build directory")
    args = parser.parse_args()
    folder = args.folder.resolve()
    data = json.loads((ROOT/'runs/0345_greedy-bench.json').read_text())
    for name, src in [('hyperwalk',folder/'hyperwalk.cpp'),('residual',ROOT/'residual.cpp')]:
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        if digest != data['engines'][name]['sha256'] or (name == 'hyperwalk' and digest != HW_SHA):
            raise ValueError(f"Source changed for {name}")
        if not (folder/name).is_file():
            raise FileNotFoundError(f"Build {name} with compare.py first")
    p=read_puzzles(ROOT/'puzzles.csv',[data['puzzle']])[data['puzzle']]
    check=load_puzzle(ROOT/'puzzles.csv',p.id)
    initial=data['cases']['greedy']['program']
    rows=[]
    started=time.perf_counter()
    for name,seconds in [('residual',8),('hyperwalk',52)]:
        r=run_one(p,initial,folder/name,FLAGS[name],seconds,206)
        existing=set(replay(check,initial))
        fresh=set(replay(check,r['program']))
        r.update(engine=name,added=len(fresh-existing),removed=len(existing-fresh),start=len(initial))
        print(name,len(initial),r['steps'],r['peak'],r['wall'],flush=True)
        initial=r['program']
        rows.append(r)
    result=dict(puzzle=p.id,wall=round(time.perf_counter()-started,4),runs=rows)
    (args.out or folder/'handoff.json').write_text(json.dumps(result)+'\n')


if __name__ == "__main__":
    main()
