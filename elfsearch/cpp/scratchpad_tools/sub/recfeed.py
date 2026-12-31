"""recfeed.py ID OUT : the engine's input line for the live record of a puzzle (all its values as the start set)"""
import sys
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
from run_vsa import rd,P
from lns import derive
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
B=rd(S+'live/best.csv'); k='scored_'+sys.argv[1]; p=P[k]; order,par=derive(p,B[k]); t=sorted(set(p.targets))
open(sys.argv[2],'w').write(' '.join(map(str,[k,p.limit,len(p.starts),*p.starts,len(t),*t,len(order),*order]))+'\n'); print(k,'record',len(B[k]),'values',len(order),'width',3 if len(order)+len(p.starts)+60<=192 else 4 if len(order)+len(p.starts)+60<=256 else 5)
