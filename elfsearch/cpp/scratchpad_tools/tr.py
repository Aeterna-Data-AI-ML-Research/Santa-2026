import re,glob,json
D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
B=json.load(open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/live/bound.json'))
for f in ('sc_base.log','sc_2560.log','sc_planted.log','slowmac.log'):
    print('==',f)
    for l in open(D+f):
        t=re.findall(r'(\d+\.\d+):(\d+\.\d+)',l); k=re.search(r'scored_\d+',l)
        if len(t)<4 or not k: continue
        t=[(float(a),float(b)) for a,b in t]; e=t[-1][1]; b=B.get(k[0])
        print(l.split()[1][:6],k[0][7:],'bits %.0f sd %.1f'%(b[3],b[4]) if b else '',' '.join('%.2f:%+.0f'%(a,x-e) for a,x in t))
