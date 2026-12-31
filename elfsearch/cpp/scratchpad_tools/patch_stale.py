import os,ast
f='/Volumes/pics/kaggle/santa/elfsearch/cpp/farm/farm_master.py'; t=open(f).read()
a="            lfeed=open(F+'feeds/'+''.join(c for c in opt['feed'] if c.isalnum() or c in '_-')+'.txt').read().strip(); t=lfeed.split();"
assert t.count(a)==1
new="            if 'b' in opt and int(opt['b'])>b: log('stale',k,'feed line for length',opt['b'],'dropped: the record is',b); return {'wait':1}      # 31 Dec: a prepared start that is now LONGER than the record never wins (1 of 90 at +1, 0 of 84 at +2/+3)\n"
t=t.replace(a,new+a); ast.parse(t)
open(f+'.new','w').write(t); os.replace(f+'.new',f); print('patched')
