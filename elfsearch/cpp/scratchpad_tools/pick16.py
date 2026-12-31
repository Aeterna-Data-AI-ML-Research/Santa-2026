import json,re,glob
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'
b=json.load(open(S+'live/bound.json'))
txt=''
for f in glob.glob(S+'r*logs/s*.txt')+glob.glob(S+'live/logs/s[1-4].txt')+[D+'slowmac.log',S+'slowmac_r9a.log']:
    try: txt+=open(f).read().replace('\\n','\n')+'\n'
    except Exception: pass
tried=set(re.findall(r'(?:run|WIN|trace) (scored_\d+)',txt))|set('scored_'+x for x in re.findall(r'start (\d{4}) for',open(D+'slowmac.log').read()))
for f in glob.glob('/Volumes/pics/kaggle/CASMI/tmp/claude-501/-Volumes-pics-kaggle-santa/ace1fa66-8dd6-433f-b3e8-7b9a49f1283f/tasks/*.output'):
    try: tried|=set('scored_'+x for x in re.findall(r'start (\d{4}) for',open(f).read()))
    except Exception: pass
for p in glob.glob(S+'plan_r1[0-9]*.json'): tried|=set(sum(json.load(open(p))['order'],[]))
mix=sorted(((v[0],v[1],round(v[3]),k[-4:]) for k,v in b.items() if v[4]>3 and k not in tried and v[1]>=95 and v[0]>=-5 and v[0]<=-2 and v[1]>=120),reverse=True)
print('mixed untried gap -5..-2, 120+ steps:',len(mix)); print(' '.join('%s:%+d/%d/%d'%(x[3],x[0],x[1],x[2]) for x in mix))
rnd=sorted(((v[0]/v[1]*100,v[0],v[1],round(v[3]),k[-4:]) for k,v in b.items() if v[4]<=3 and k not in tried and v[1]>=120),reverse=True)
print('random untried by gap%:',len(rnd)); print(' '.join('%s:%.1f%%/%+d/%d/%d'%(x[4],x[0],x[1],x[2],x[3]) for x in rnd[:30]))
print('tried',len(tried))
