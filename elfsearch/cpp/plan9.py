"""plan9.py [extra ids for reruns] : round 9 plan = the puzzles round 8 has not started (last 4 of each notebook) plus reruns"""
import json,sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
o=json.load(open(S+'plan_r8.json'))['order']; x=['scored_'+i for i in sys.argv[1].split(',')]
json.dump({'order':[l[8:]+x[q::4] for q,l in enumerate(o)],'his':5,'los':.25,'runs':1.2,'opt':{}},open(S+'plan_r9.json','w')); print(open(S+'plan_r9.json').read())
