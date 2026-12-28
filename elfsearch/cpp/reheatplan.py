"""reheatplan.py N [SKIP] : plan for a Kaggle REHEAT round N. Each run starts from the record's own value set and cools 0.68 (notebooks 1-2) or 0.5
(notebooks 3-4) -> 0.25 with the growth a standard run has at that temperature (28 Dec: 10 wins in 82 farm reheats). Puzzles: the ones our engine
improved, most recent win first (wins.jsonl), 16 per notebook, four runs after one another on each of the four cores."""
import json,sys,os
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; N=sys.argv[1]; sk=int(sys.argv[2]) if len(sys.argv)>2 else 0
ids=list(dict.fromkeys(json.loads(l)['id'] for l in reversed(open('wins.jsonl').read().splitlines()[35:]) if l.strip()))
if os.path.exists(S+'plan_explore'):      # 28 Dec 14:05: Kaggle round 22 reheated our young records about 60 times without a win, while exploring reheats won 6 of 59 on the farm:
    ids=['scored_'+l.split()[0][-4:] for l in open(S+('farm/explore_kaggle.txt' if os.path.exists(S+'farm/explore_kaggle.txt') else 'farm/explore.txt')) if l.strip()][::-1]      # so explore instead, from the END of the farm's list (the farm works from the front)
ids=(ids[sk:]+ids[:sk])[:64]; ids+=ids[:64-len(ids)]; o=[ids[q::4] for q in range(4)]      # recent winners spread over all four notebooks
hot={'order':o,'his':0.68,'los':0.25,'runs':4,'reheat':1,'opt':{'VSA_UP':'.0375','A40':'99','A60':'99'}}
json.dump(hot,open(S+f'plan_r{N}.json','w'))
for q in (3,4): json.dump({**hot,'order':[o[q-1]],'his':0.5,'opt':{'VSA_UP':'.011','A40':'99','A60':'99'}},open(S+f'plan_r{N}_{q}.json','w'))
print('reheat round',N,'|',' / '.join(' '.join(k[-4:] for k in x) for x in o))
