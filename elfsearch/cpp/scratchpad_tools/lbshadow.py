"""lbshadow.py [HOURS] : teams whose leaderboard score takes the SAME values as ours (and when), from the saved leaderboard snapshots of the last HOURS."""
import csv, glob, re, sys, calendar, time, collections
S = '/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'; H = float(sys.argv[1]) if len(sys.argv) > 1 else 14
P = []
for f in glob.glob(S + 'lb_*/*.csv'):
    m = re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)', f)
    if not m: continue
    t = calendar.timegm(time.strptime(m[1], '%Y-%m-%dT%H:%M:%S'))
    if t < time.time() - 3600 * H: continue
    try: R = list(csv.DictReader(open(f, encoding='utf-8-sig')))
    except Exception: continue
    P.append((t, R))
P.sort(key=lambda x: x[0])
ours = {}; hist = collections.defaultdict(dict); meid = None; subs = {}
for t, R in P:
    for x in R:
        s = int(float(x['Score'])); tid = x['TeamId']
        if 'moranzavdi' in x['TeamMemberUserNames']: meid = tid
        if s not in hist[tid]: hist[tid][s] = t
        subs[tid] = (int(x['SubmissionCount']), x['LastSubmissionDate'][5:16], int(x['Rank']), s)
ours = hist[meid]; f = lambda t: time.strftime('%d %H:%M', time.localtime(t))
print('our scores and first seen:', ' '.join('%d@%s' % (s, f(t)[3:]) for s, t in sorted(ours.items(), key=lambda x: x[1])))
out = []
for tid, h in hist.items():
    if tid == meid: continue
    com = [(s, t, ours[s]) for s, t in h.items() if s in ours]
    if len(com) >= 2 or any(s == subs[meid][3] for s, _, _ in com): out.append((len(com), tid, com))
print('teams that showed 2+ of our exact scores (or our current one):', len(out))
for n, tid, com in sorted(out, reverse=True)[:25]:
    print('  team', tid[-3:].rjust(3, '*'), 'rank', subs[tid][2], 'now', subs[tid][3], 'subs', subs[tid][0], '|', ' '.join('%d: we %s, they %s (%+d min)' % (s, f(o)[3:], f(t)[3:], (t - o) / 60) for s, t, o in sorted(com, key=lambda x: x[2])))
