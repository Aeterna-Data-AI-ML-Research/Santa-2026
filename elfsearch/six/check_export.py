"""Verify the exact CSV and every fresh notebook candidate after download."""
from setup_cases import here,root,read_puzzles,ElfVM
from elfsearch.core import load_puzzle,replay
from portfolio import verify_portfolio
from pathlib import Path
import sys,json,hashlib
folder=Path(sys.argv[1])
puzzles=root/'puzzles.csv'
data=(folder/'submission.csv').read_bytes()
assert data==(root.parent/'submission_124472.csv').read_bytes()
print(verify_portfolio(puzzles,data,124472),hashlib.sha256(data).hexdigest())
study=json.load(open(root.parent/'santa_dev20/strategies/six_phase.json'))
audit=json.load(open(folder/'strategy_evaluation.json'))
assert audit['frozen_runs']==111 and audit['puzzle']=='scored_0345'
p=load_puzzle(puzzles,audit['puzzle']);v=read_puzzles(puzzles,[p.id])[p.id]
pairs={(m,c) for m in study['engines'] for c in study['fixtures']}
for row in audit['rows']:
    pairs.remove((row['engine'],row['case']))
    assert len(replay(p,row['program']))==row['steps']<=len(study['fixtures'][row['case']])
    assert ElfVM.verify(v,row['program'])==row['peak']
assert not pairs
for m in study['engines']:
    print(m,[r['steps'] for r in audit['rows'] if r['engine']==m])
