"""mkbench.py NAME SECS REPS 'ARM:opts' 'ARM:opts' .. [ids=0335,0386,..] [mode=scratch|reheat] ; the token 'own' in an arm = start from the engine's own end set (farm/feeds/own_ID.txt, cone size in own_ID.b) : print queue lines for a paired bench batch (default: the five strong puzzles, from scratch).
Example: mkbench.py y1 1500 3 'base:eng=la1' 'la:eng=la1 env=VSA_LA:1' >> farm/queue.txt"""
import sys
a=sys.argv[1:]; name,secs,reps=a[0],int(a[1]),int(a[2]); arms=[x for x in a[3:] if ':' in x and not x.startswith(('ids=','mode='))]
ids=next((x[4:].split(',') for x in a if x.startswith('ids=')),['0335','0386','0571','0670','0849']); mode=next((x[5:] for x in a if x.startswith('mode=')),'scratch')
base='a40=99 a60=99'+(' hi=0.68 lo=0.25 up=.0375' if mode=='reheat' else '')
for r in range(reps):
    for k in ids:
        for arm in arms:
            n,o=arm.split(':',1); t=o.split(); sc=next((int(x[5:]) for x in t if x.startswith('secs=')),secs); own=''
            ow=next((x for x in t if x in ('own','own2','own3')),None)
            if ow:
                f=open('/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/farm/feeds/%s_%s.b'%(ow,k)).read().split(); own=' feed=%s_%s b=%s'%(ow,k,f[0])
            print('%s %d %s bench=%s arm=%s %s%s'%(k,sc,base,name,n,' '.join(x for x in t if not x.startswith('secs=') and x not in ('own','own2','own3')),own))
