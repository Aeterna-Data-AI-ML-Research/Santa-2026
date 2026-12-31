import re,glob,statistics as st
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
T={};E={}
for f in glob.glob(S+'r8logs/s[1-4].txt'):
    for l in open(f):
        a=l.split()
        if l[:6]=='trace ': T.setdefault(a[1],{})[a[4]]=float(a[7])
        elif l[:4]=='run ': E[a[1]]=int(re.search(r'min (\d+)',l)[1])-int(a[2])
K=[k for k in E if len(T[k])==4]
x=[T[k]['1.32'] for k in K]; y=[T[k]['0.68'] for k in K]
print('round 8',len(K),'at 40%% mean %.1f sd %.1f'%(st.mean(x),st.stdev(x)),'at 60%% mean %.1f'%st.mean(y))
s=sum(a>14.5 for a in x); u=sum(a<=14.5 and b>6 for a,b in zip(x,y)); print('stopped at 40%',s,'at 60%',u,'full',len(K)-s-u)
print('sorted 40%:',sorted(x)); print('winners:',[(k,T[k]['1.32'],T[k]['0.68'],E[k]) for k in K if E[k]<0])
r=[];
for f in glob.glob(S+'live/logs/s[1-4].txt'):
    r+=[(int(m[2]),m[1],float(m[3]),int(m[4])) for m in re.finditer(r'run scored_(\d+) \d+ stopped at (\d+)% \+([\d.]+) wall (\d+)',open(f).read())]
print('round 9',len(r),sorted(r)); 
for l in open(glob.glob(S+'live/logs/s1.txt')[0]):
    if 'trace' in l or 'TR ' in l: print(l[:150].rstrip())
