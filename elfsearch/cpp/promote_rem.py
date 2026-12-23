"""promote_rem.py "TEST TEXT" : make vsr.cpp (value-set annealer + remainder search) the main engine; updates the notebook text and the changelog together"""
import json,shutil,subprocess,sys
t=sys.argv[1]; shutil.copy('vsa.cpp','vsa_v15old.cpp'); shutil.copy('notebook/make_notebook.py','notebook/make_notebook_v14.py'); shutil.copy('notebook/changelog.json','notebook/changelog_v14.json')
b=[subprocess.Popen(['clang++','-O3','-mcpu=native','-std=c++20','-w',f'-DWW={w}','vsr.cpp','-o',f'vsa{w}.new']) for w in range(2,7)]; assert all(x.wait()==0 for x in b)
import os
for w in range(2,7): os.replace(f'vsa{w}.new',f'vsa{w}')
shutil.copy('vsr.cpp','vsa.cpp')
m=open('notebook/make_notebook.py').read(); a='''   "* **Cool down:** the temperature'''; assert m.count(a)==1
m=m.replace(a,'''   "* **Remainder search:** to rebuild `x` as `y*d + e`, the remainder `x mod d` says directly which correction `e` makes the division exact, so no correction has to be tried blindly. `y` then only has to be one step away from a pair result, or the same step is repeated on `y`. This finds nested chains such as `((a*b+c)*d-e)*f`.\\n"\n'''+a); open('notebook/make_notebook.py','w').write(m)
c=json.load(open('notebook/changelog.json')); assert c['changes'][-1][0]=='v14'
c['changes'].append(['v15','2026-12-23','New remainder search for rebuilding a value. A test removed known private chains and asked the engine for a plan at least as short: 3-step chains 51% before, 83% now; 4-step chains 14% before, 68% now. '+t+' Nested (Horner-type) rebuilds were also described publicly by xinzex and goodpjw2008; the remainder method and code here are our own.'])
json.dump(c,open('notebook/changelog.json.tmp','w'),indent=1); os.replace('notebook/changelog.json.tmp','notebook/changelog.json'); print('promoted')
