"""Refine proposal selection for short programs using only the old archive.
Fit a separate probability model to predict structurally valid bridge states.
"""
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from pathlib import Path
import sys, json
here=Path(__file__).resolve().parent
def load(split):
    data=[]
    for f in sorted((Path(sys.argv[1])/split).glob('*.tsv')):
        rows=[]
        for line in f.open():
            i,w,m,o,v,g,us,x,*_=line.split('\t')
            if w=='0':
                rows.append([int(v),int(g),int(us)]+list(map(float,x[:-1].split(','))))
        data.extend(rows)
    return np.array(data)
train=load('train');test=load('val')
y=(train[:,0]==1)&(train[:,1]>=-2)
tree=GradientBoostingClassifier(n_estimators=48,max_depth=3,learning_rate=.13,min_samples_leaf=48,random_state=11)
tree.fit(train[:,3:],y)
metrics={}
for name,u in [('targeted',tree.decision_function(test[:,3:])),('heuristic',test[:,3+18])]:
    group=test.reshape(-1,10,test.shape[1])
    chosen=group[np.arange(len(group)),u.reshape(-1,10).argmax(1)]
    ok=(chosen[:,0]>0)&(chosen[:,1]>=-2)
    metrics[name]=dict(n=len(chosen),viable=int(ok.sum()),seconds=chosen[:,2].sum()/1e6,rate=ok.sum()*1e6/float(chosen[:,2].sum()))
print(metrics,flush=True)
(here/'refit.json').write_text(json.dumps(metrics,indent=2))
with (here/'short.txt').open('w') as out:
    print(len(tree.estimators_),0,file=out)
    for est, in tree.estimators_:
        tr=est.tree_;print(tr.node_count,file=out)
        for j in range(tr.node_count):
            print(tr.feature[j],tr.threshold[j],tr.children_left[j],tr.children_right[j],tr.value[j,0,0]*tree.learning_rate,file=out)
    # Unchanged neural nets. Only the ordering of the cut scores is used.
    print('\n'.join((here/'models.txt').read_text().splitlines()[-9:]),file=out)
