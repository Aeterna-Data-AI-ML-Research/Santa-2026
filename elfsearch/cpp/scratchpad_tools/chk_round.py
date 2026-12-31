"""chk_round.py N : after Kaggle round N was built: does notebook 4 carry the descent plan, and how many runs and records do notebooks 1-3 hold."""
import json, re, ast, sys, os
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D = '/Volumes/pics/kaggle/santa/elfsearch/cpp/kaggle/'; N = sys.argv[1]
def order(q):
    s = open(D + 'slow%s_%d/run.py' % (N, q)).read(); return ast.literal_eval(re.search(r'^ORDER=(\[.*?\]); HIS', s, re.M).group(1))
pf = S + 'plan_r%s_4.json' % N
if os.path.exists(pf):
    p = json.load(open(pf)); o = order(4)
    print('notebook 4 of round', N, ': runs', len(o), '| same order as the descent plan:', o == p['order'][0], '| puzzles', len(set(o)), '| starts', len(p.get('starts', {})))
else: print('no descent plan file for round', N)
for q in (1, 2, 3):
    o = order(q); print('notebook', q, 'runs', len(o), 'records', len(set(o)))
