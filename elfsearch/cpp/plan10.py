"""plan10.py : round 10 plan, half puzzles with a published shorter length (up to 185 steps, up to 44 bits), half untried 39-bit random puzzles; second tries fill the queue"""
import json
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
gap='0442 0016 0110 0090 0936 0915 0576 0965 0482 0876 0174'.split(); rnd='0114 0829 0839 0040 0322 0990 0139 0224 0411 0026 0745 0754'.split()
again='0703 0579 0507 0422 0670 0013 0344 0986 0673 0408 0083 0977 0412 0634 0037 0313 0875'.split()
q=[x for p in zip(gap[:8],rnd[:8]) for x in p]+[x for p in zip(gap[8:],rnd[8:]) for x in p]+rnd[11:]+again
json.dump({'order':[['scored_'+x for x in q[i::4]] for i in range(4)],'his':5,'los':.25,'runs':1.2,'opt':{'A40':'16','A60':'7'}},open(S+'plan_r10.json','w')); [print(q[i::4]) for i in range(4)]
