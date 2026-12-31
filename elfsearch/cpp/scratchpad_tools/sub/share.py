"""share.py ID [feedname] : for the tail:18 sub-problem, how many of the 18 targets NEED each non-target cone value (the value's removal makes the target underivable),
for the strong record's cone and for an engine end set (farm/feeds/NAME_ID.txt). Also the kinds of derivations in a derivation order."""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
a=sys.argv[1]; nm=sys.argv[2] if len(sys.argv)>2 else 'own'
line,m=lns.make('scored_'+a,18,'tail',1); t=line.split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; cone=[int(x) for x in t[5+ns+nt:]]
own=[int(x) for x in open(S+'farm/feeds/%s_%s.txt'%(nm,a)).read().split()[5+ns+nt:]]
def closure(vals,ban=None):
    have=set(st); pend=set(vals)-have
    if ban is not None: pend.discard(ban)
    ch=True; how={}
    while ch and pend:
        ch=False; hs=sorted(have)
        for z in list(pend):
            ok=None
            for x in hs:
                for y in (z-x, x-z, z+x):          # z = x + y, z = x - y, z = y - x
                    if y in have and y>0 and (y!=x or z in (2*x,0)): ok=(x,y); break
                if ok: break
                if x>1:
                    if z%x==0 and z//x in have: ok=(x,z//x); break
                    if z*x<=L*4 and z*x in have: ok=(z*x,x); break
            if ok: have.add(z); pend.discard(z); how[z]=ok; ch=True
    return have,how
def study(name,vals):
    V=set(vals); T=set(tg); have,how=closure(V); miss=[z for z in tg if z not in have]
    deg=collections.Counter(); 
    for v in sorted(V-T):
        h,_=closure(V,v); d=sum(1 for z in tg if z not in h); deg[min(d,6)]+=1
    tdeg=collections.Counter(); tot=0
    for v in tg:
        h,_=closure(V,v); d=sum(1 for z in tg if z not in h)-1; tdeg[min(d,6)]+=1; tot+=d
    print('     targets needed by other targets: %s (sum %d)'%(' '.join('%d:%d'%(k,tdeg[k]) for k in sorted(tdeg)),tot))
    big=lambda v:v.bit_length()
    kinds=collections.Counter()
    for z,(x,y) in how.items():
        if z in set(st): continue
        op='*/' if (x*y==z or (y and x%y==0 and x//y==z) or (x and y%x==0 and y//x==z)) and not (x+y==z or abs(x-y)==z) else '+-'
        lo=min(big(x),big(y)); kinds[op+(' two large' if lo>=big(z)-8 else ' large,mid' if lo>=big(z)//2 else ' large,small')]+=1
    print('%s %s: %d values (%d non-target), targets not derivable %d | targets needing a value: %s'%(a,name,len(V),len(V-T),len(miss),' '.join('%d:%d'%(k,deg[k]) for k in sorted(deg))))
    print('     derivations:',' | '.join('%s %d'%kv for kv in sorted(kinds.items())))
study('strong',cone); study('engine',own)
