import sys; B=sys.argv[1]; sys.argv=['x','1','1','a']
from rough import *
import time
k='scored_0629'; v=[x for x in dict.fromkeys(replay(P[k],R0[k])) if x not in P[k].start_set]
q=launch_x(P[k],v,[],14,3,.6,.3,.9,1,10,0,B,{'VSA_NM':'150','VSA_DG':'1','VSA_PN':'1'}); time.sleep(4)
pid=subprocess.run(['pgrep','-n','-x',B+'4'],capture_output=True,text=True).stdout.strip(); o=subprocess.run(['sample',pid,'6','1'],capture_output=True,text=True).stdout
i=o.find('Sort by top of stack'); print(o[i:i+1500]); print(q.stdout.read().split('\n')[-2][:330])
