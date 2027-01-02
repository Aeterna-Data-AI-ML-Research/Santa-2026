"""seed.py : small data files the helpers read, rebuilt on 2 Jan. seen.json marks every public source up to the full check of 2 Jan 04:58 as read (nothing there is shorter than ours)"""
import json,os,re,subprocess,glob,shutil
S='/Volumes/pics/kaggle/santa/work/'; K=glob.glob(os.path.expanduser('~/Library/Python/*/bin/kaggle'))[0]
for n in ('pool','lineage','rough','starts','starts_all'):
    if not os.path.exists(S+'live/%s.json'%n): open(S+'live/%s.json'%n,'w').write('{}')
if not os.path.exists(S+'live/best_124111_ours.csv'): shutil.copyfile(S+'live/best.csv',S+'live/best_124111_ours.csv')
if not os.path.exists(S+'live/gaps.json'): shutil.copyfile('/Volumes/pics/kaggle/santa/elfsearch/cpp/notebook/gaps.json',S+'live/gaps.json')
src=open(S+'tools/poll.py').read(); i=src.index('new=[i for i in items'); os.chdir(S); G={}; exec(src[:i],G); items=G['items']
seen={a+b:c for a,b,c in items if c<'2027-01-02 02:58'}; json.dump(seen,open(S+'live/seen.json','w')); print('sources listed',len(items),'| marked as read',len(seen),'| newer, to fetch',[x[1] for x in items if x[2]>='2027-01-02 02:58'])
