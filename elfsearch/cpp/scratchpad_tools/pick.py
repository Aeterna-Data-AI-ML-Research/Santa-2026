import json,re,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad'
b=json.load(open(S+'/live/bound.json'))
def key(k): return re.sub(r'\D','',str(k)).zfill(4)
B={key(k):v for k,v in b.items()}
plan=set(re.findall(r'(?<!\d)(\d{4})(?!\d)',open(S+'/plan_r9.json').read()))
done=set()
for f in glob.glob(S+'/r8logs/*.txt'):
    done|=set(re.findall(r'run scored_(\d{4})',open(f).read()))
mac={}
for m in re.finditer(r'run scored_(\d{4}) (\d+) (.*)',open('slowmac.log').read()):
    if not re.search(r'end \+[4-9]\d\d',m[3]): mac[m[1]]=(m[2],m[3][:22])
print('mac done',mac)
print('in plan9',sorted(plan))
c=[(k,v) for k,v in B.items() if 38.5<v[3]<39.6 and v[1]<=164]
print(len(c),'candidates')
for k,v in sorted(c,key=lambda t:t[1][1]):
    if k not in plan and k not in done and k not in mac: print(k,v[:5])
