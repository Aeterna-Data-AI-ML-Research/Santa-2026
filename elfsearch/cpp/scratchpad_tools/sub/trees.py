"""trees.py ID [n] : derivation of the last n targets of the tail:18 sub-problem, in the strong cone and in the engine's own end set, as expressions.
k = free kept value (bits), small numbers are printed as is, [..] = a cone value that more than one target needs (printed once, then by name)."""
import sys,collections
sys.path.insert(0,'/Volumes/pics/kaggle/santa/elfsearch/cpp')
import lns
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
a=sys.argv[1]; nshow=int(sys.argv[2]) if len(sys.argv)>2 else 6
line,m=lns.make('scored_'+a,18,'tail',1); t=line.split(); L=int(t[1]); ns=int(t[2]); st=[int(x) for x in t[3:3+ns]]; nt=int(t[3+ns]); tg=[int(x) for x in t[4+ns:4+ns+nt]]; cone=[int(x) for x in t[5+ns+nt:]]
own=[int(x) for x in open(S+'farm/feeds/own_%s.txt'%a).read().split()[5+ns+nt:]]
def closure(vals):
    have=set(st); pend=set(vals)-have; how={}; ch=True
    while ch and pend:
        ch=False; hs=sorted(have)
        for z in sorted(pend):
            ok=None
            for x in hs:
                for y,o in ((z-x,'+'),(x-z,'-'),(z+x,'~')):
                    if y in have and y>0: ok=(x,y,'+') if o=='+' else (x,y,'-') if o=='-' else (y,x,'-'); break
                if ok: break
                if x>1:
                    if z%x==0 and z//x in have: ok=(x,z//x,'*'); break
                    if z*x in have: ok=(z*x,x,'/'); break
            if ok: have.add(z); pend.discard(z); how[z]=ok; ch=True
    return how
def show(name,vals):
    how=closure(vals); V=set(vals); S0=set(st); use=collections.Counter()
    for z,(x,y,o) in how.items(): use[x]+=1; use[y]+=1
    names={}; out=[]
    def ex(v,top=False):
        if v in S0: return str(v) if v<100000 else 'k%d'%v.bit_length()
        if v in names: return names[v]
        if v in tg and not top: return 'T%d'%(tg.index(v))
        x,y,o=how[v]; e='(%s %s %s)'%(ex(x),o,ex(y))
        if use[v]>1 and not top: names[v]='s%d'%len(names); out.append('      %s = %s   [%d bits]'%(names[v],e,v.bit_length())); return names[v]
        return e
    print('==',name,len(vals),'values')
    for i in range(len(tg)-nshow,len(tg)):
        e=ex(tg[i],True)
        for l in out: print(l)
        out.clear(); print('   T%d [%d bits] = %s'%(i,tg[i].bit_length(),e))
show('strong',cone); show('engine',own)
