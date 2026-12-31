"""Tiny local notebook runner: %%writefile cells plus plain Python; stops at the first error."""
import json,sys,ast,os,time
nb=json.load(open(sys.argv[1])); os.chdir(sys.argv[2]); G={'__name__':'__main__'}
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; plt.show=lambda *a,**k:plt.savefig('chart.png',dpi=90)
for i,c in enumerate(nb['cells']):
    if c['cell_type']!='code': continue
    s=''.join(c['source']); t=time.time()
    if s.startswith('%%writefile '):
        h,b=s.split('\n',1); open(h.split()[1],'w').write(b+'\n'); continue
    m=ast.parse(s); last=m.body.pop() if m.body and isinstance(m.body[-1],ast.Expr) else None
    exec(compile(m,f'cell{i}','exec'),G)
    if last is not None:
        v=eval(compile(ast.Expression(last.value),f'cell{i}','eval'),G)
        if v is not None: print(v)
    print(f'[cell {i} ok {time.time()-t:.1f}s]',flush=True)
print('ALL CELLS OK')
