"""softplan.py N [SKIP] : plan for a Kaggle FROM-SCRATCH round N on puzzles whose record fell recently (the last 100 lines of wins.jsonl, most recent
first). 28 Dec: long from-scratch runs on such puzzles were the best arm of the day (8 wins, 18 steps in 32 farm runs), while two Kaggle reheat rounds
won nothing in 6 hours. One run per core for the whole session; a run far above the record at 40 % / 60 % stops and frees its core for the next puzzle."""
import json,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N=sys.argv[1]; sk=int(sys.argv[2]) if len(sys.argv)>2 else 0
ids=list(dict.fromkeys(json.loads(l)['id'] for l in reversed(open('wins.jsonl').read().splitlines()[-100:]) if l.strip()))
ids=(ids[sk%len(ids):]+ids[:sk%len(ids)])[:25]; o=[ids[0:25:4],ids[1:25:4],ids[2:25:4],ids[3:25:4]]
json.dump({'order':o,'his':5,'los':0.25,'runs':1,'opt':{'A40':'16','A60':'7'}},open(S+f'plan_r{N}.json','w'))
print('soft round',N,'|',' / '.join(' '.join(k[-4:] for k in x) for x in o))
