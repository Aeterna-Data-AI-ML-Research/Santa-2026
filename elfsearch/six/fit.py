"""Fit the ranker, multiplier proposal policy and graph feasibility classifier.
Inputs are generated independently for each training and validation puzzle.
"""
import sys,json,gzip,os,random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import roc_auc_score,average_precision_score
torch.set_num_threads(2)
torch.manual_seed(717)
rng=np.random.default_rng(717)
here=Path(__file__).resolve().parent
folder=Path(sys.argv[1])
fix=json.loads((here/'fixtures.json').read_text())
stats={}
def messages(txt):
    v=np.fromstring(txt.strip(';').replace(';',','),sep=',',dtype=np.int32).reshape(-1,5)
    n=len(v)
    child=np.repeat(np.arange(n),2); parent=v[:,3:].reshape(-1)-1
    keep=parent>=0;child=child[keep];parent=parent[keep]
    d=np.bincount(parent,minlength=n)
    x=np.column_stack([v[:,0]/64,v[:,1:3],np.minimum(d,8)/8,np.arange(n)/n]).astype('f')
    up=np.zeros_like(x);down=np.zeros_like(x)
    np.add.at(up,child,x[parent]/2)
    np.add.at(down,parent,x[child]/d[parent,None])
    return np.concatenate([x,up,down],axis=1)
def dataset(split,n):
    rows=[]; factors=[]; graphs=[]; labels=[]; ids=fix['splits'][split]
    for key in ids:
        file=folder/split/(key+'-612.tsv')
        for l in file.open():
            it,weak,mask,ok,legal,gain,us,feat,mults,dag=l.rstrip('\n').split('\t')
            rows.append([int(weak),int(ok),int(legal),int(gain),int(us)]+list(map(float,feat[:-1].split(','))))
            if mults:
                a=np.fromstring(mults[:-1],sep=',',dtype=np.float32).reshape(-1,8)
                factors.append(a)
            # Only index-based sampling. Never sample by the outcome.
            if dag and int(it)%3==0:
                graphs.append(messages(dag));labels.append(float(legal))
    assert len(rows)==n*len(ids)
    rows=np.asarray(rows);factors=np.concatenate(factors)
    detail={}
    for w in [0,1]:
        d=rows[rows[:,0]==w]
        detail[['historical','restart'][w]]=dict(attempts=len(d),structural=int(d[:,1].sum()),scheduled=int(d[:,2].sum()),improved=int((d[:,3]>0).sum()),saved=int(d[:,3].clip(min=0).sum()))
    stats[split]=dict(detail=detail,puzzles=len(ids),rows=len(rows),graphs=len(labels),factor_examples=len(factors))
    print(split,stats[split],flush=True)
    return rows,factors,graphs,np.array(labels,dtype='f')
train=dataset('train',1000)
val=dataset('val',400)
# A low weight on near-neutral, feasible transitions keeps signal on mature programs.
def utility(a):
    return (a[:,3].clip(0,12)+0.12*a[:,2]*(a[:,3]>=-2))/np.maximum(1,a[:,4]/1000)
t,v=train[0],val[0]
tree=GradientBoostingRegressor(n_estimators=64,max_depth=4,min_samples_leaf=80,learning_rate=.1,random_state=117)
tree.fit(t[:,5:],utility(t),sample_weight=np.where(t[:,0],1.,4.))
scores=tree.predict(v[:,5:])
stats['selection']={}
for label,sel in [('historical',v[:,0]==0),('restart',v[:,0]==1)]:
    out={}
    for name,u in [('random',rng.random(len(v))),('heuristic',v[:,5+18]),('tree',scores)]:
        # Same random 10-attempt slates within each puzzle and source, select one.
        chosen=[]
        for data in np.arange(len(v)).reshape(-1,400):
            subset=data[sel[data]]
            for i in range(0,len(subset)-9,10):
                idx=subset[i:i+10];chosen.append(idx[np.argmax(u[idx])])
        sample=v[chosen]
        out[name]=dict(n=len(chosen),saved=int(sample[:,3].clip(min=0).sum()),
            wins=int((sample[:,3]>0).sum()),rate=float(sample[:,3].clip(min=0).sum()*1e6/sample[:,4].sum()),
            viable=int(((sample[:,3]>=-2)&(sample[:,2]>0)).sum()))
    stats['selection'][label]=out
print(stats['selection'],flush=True)
# Policy proposes the width of the left factor. Prefer short witnesses.
def factor_split(dataset):
    a=dataset[1]
    return torch.tensor(a[:,:6]/np.array([64,40,1,2,4,128],dtype='f')),torch.tensor(a[:,7],dtype=torch.long),torch.tensor(a[:,6])
x,y,c=factor_split(train);vx,vy,_=factor_split(val)
factor=nn.Sequential(nn.Linear(6,24),nn.ReLU(),nn.Linear(24,8))
opt=torch.optim.Adam(factor.parameters(),lr=.012)
for epoch in range(12):
    for i in torch.randperm(len(y)).split(1024):
        loss=(nn.functional.cross_entropy(factor(x[i]),y[i],reduction='none')/c[i]).mean()
        opt.zero_grad();loss.backward();opt.step()
with torch.no_grad():
    logits=factor(vx)
    stats['multiplier']=dict(top1=float((logits.argmax(1)==vy).float().mean()),majority=float((vy==y.mode().values).float().mean()),
          top2=float((logits.topk(2,dim=1).indices==vy[:,None]).any(1).float().mean()))
# One GraphSAGE-style layer. Combine node and directed neighborhood means.
# Max and mean pooling form the graph embedding.
gnn=nn.Linear(15,16);out=nn.Linear(32,1)
def batch(data,ix):
    graphs=[data[2][j] for j in ix]
    z=torch.relu(gnn(torch.from_numpy(np.concatenate(graphs))))
    sizes=torch.tensor([len(g) for g in graphs])
    h=torch.cat([torch.segment_reduce(z,op,lengths=sizes) for op in ('mean','max')],dim=1)
    return out(h).view(-1)
opt=torch.optim.Adam([*gnn.parameters(),*out.parameters()],lr=.012)
labels=torch.from_numpy(train[3])
for epoch in range(12):
    idx=rng.permutation(len(labels))
    for offset in range(0,len(labels),96):
        i=idx[offset:offset+96]
        loss=nn.functional.binary_cross_entropy_with_logits(batch(train,i),labels[i],pos_weight=(1-labels.mean())/labels.mean())
        opt.zero_grad();loss.backward();opt.step()
with torch.no_grad():
    s=torch.sigmoid(batch(val,np.arange(len(val[3])))).numpy()
stats['schedule']=dict(auc=float(roc_auc_score(val[3],s)),size_only_auc=float(roc_auc_score(val[3],[-len(g) for g in val[2]])),valid=int(val[3].sum()),n=len(s),threshold=float(np.quantile(s,.2)),kept_valid=float(np.mean(s[val[3]>0]>=np.quantile(s,.2))))
print(stats['schedule'],stats['multiplier'])
with (here/'models.txt').open('w') as f:
    print(len(tree.estimators_),tree.init_.constant_[0,0],file=f)
    for est, in tree.estimators_:
        tr=est.tree_;print(tr.node_count,file=f)
        for j in range(tr.node_count):
            print(tr.feature[j],tr.threshold[j],tr.children_left[j],tr.children_right[j],tr.value[j,0,0]*tree.learning_rate,file=f)
    for layer in (factor[0],factor[2],gnn,out):
        for a in (layer.weight,layer.bias):print(*a.detach().numpy().reshape(-1).tolist(),file=f)
    print(stats['schedule']['threshold'],file=f)
(here/'training.json').write_text(json.dumps(stats,indent=2)+'\n')
