"""Kaggle CPU rerun, embedded after the common referee and frozen measurements."""
import tempfile, hashlib, subprocess, time, statistics
from pathlib import Path

# Replay every saved focus outcome against the original scored puzzle.
focus = read_puzzles(data_path, ['scored_0345'])['scored_0345']
for fixture in study['fixtures'].values():
    ElfVM.verify(focus, fixture)
for r in study['focus']:
    candidate = r.get('program', study['fixtures'][r['case']])
    assert len(candidate) == r['steps'] and ElfVM.verify(focus, candidate) == r['peak']
print("5 seconds · median steps for greedy, November 20 and submitted starts")
for engine in study['engines']:
    print(engine, [statistics.median(r['steps'] for r in study['focus']
                   if r['engine'] == engine and r['case'] == label and r['budget']==5) for label in ('greedy','nov20','live')])

print("24 seconds · single run per case")
for r in study['focus']:
    if r['budget']==24:
        print(r['case'], r['engine'], r['steps'])

# Recompile the engines against the pinned public comparator. No donor program files are loaded.
trials=[]
def timed_trial(executable, root, mode, case, sec, seed):
    initial=study['fixtures'][case]
    flags=study['flags'] if mode=='hw' else [] if mode=='base' else ['--mode',mode]
    t=time.monotonic()
    run=subprocess.run([str(executable),'--time',str(sec),'--seed',str(seed),*flags],
                       cwd=root, input=encode(focus,initial),capture_output=True,text=True,
                       timeout=sec+50,check=True)
    wall=time.monotonic()-t
    if any(s in run.stderr for s in ['too big','closure fail','invalid input']):
        raise RuntimeError(run.stderr)
    candidate=decode(focus,initial,run.stdout)
    peak=ElfVM.verify(focus,candidate)
    record=dict(case=case,engine=mode,budget=sec,seed=seed,wall=wall,peak=peak,steps=len(candidate),
                log=run.stderr.strip(),program=candidate)
    print(mode,case,len(initial),'→',len(candidate),'peak',peak)
    trials.append(record)

hw_path=next(f for f in Path('/kaggle/input').rglob('hyperwalk.cpp')
             if hashlib.sha256(f.read_bytes()).hexdigest()==study['hw_sha'])
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for name,contents in study['sources'].items():
        assert hashlib.sha256(contents.encode()).hexdigest()==study['hashes'][name]
        (root/name).write_text(contents)
    (root/'v21_core.hpp').write_text(study['sources']['residual.cpp'].split('int main(',1)[0])
    (root/'hyperwalk.cpp').write_bytes(hw_path.read_bytes())
    for name,source,flags in [('hw','hyperwalk.cpp',[]),('base','residual.cpp',[]),
                              ('learn','learn.cpp',['-DWITH_HYPERWALK'])]:
        subprocess.run(['g++','-std=c++20','-march=native','-O3',*flags,source,'-o',name],cwd=root,check=True)
    for mode in study['engines']:
        exe=root/(mode if mode in ('hw','base') else 'learn')
        for case in ('greedy','nov20','live'):
            timed_trial(exe,root,mode,case,1.0,1811)

audit=dict(puzzle=focus.id,rows=trials,frozen_runs=len(study['focus']),scores=study['scores'])
(WORK/'strategy_evaluation.json').write_text(json.dumps(audit,indent=2))
