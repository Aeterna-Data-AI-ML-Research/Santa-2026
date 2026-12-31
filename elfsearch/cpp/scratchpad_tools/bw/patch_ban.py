"""patch_ban.py : bw/vkick.cpp -> bw/vkb.cpp : with VSA_KB=1 the kicked values stay banned for the whole run (no random add, no rebuild plan, no cluster plan
may bring them back), so the cooling has to settle on another base."""
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
t=open(S+'bw/vkick.cpp').read()
def rep(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:70]); t=t.replace(a,b)
rep("struct Hit{u64 v[7];int n;int src=0;};","static vector<u64> gBan;static inline bool isBan(u64 w){return !gBan.empty()&&binary_search(gBan.begin(),gBan.end(),w);} /* base kick: values banned for the run */\nstruct Hit{u64 v[7];int n;int src=0;};")
rep("bool self=false;for(int q=0;q<H.n;q++)self|=H.v[q]==x||H.v[q]>L||!H.v[q];if(self)continue;","bool self=false;for(int q=0;q<H.n;q++)self|=H.v[q]==x||H.v[q]>L||!H.v[q]||isBan(H.v[q]);if(self)continue;")
rep("if(w==ban||w==x||!w||w>L){bad=true;break;}","if(w==ban||w==x||!w||w>L||isBan(w)){bad=true;break;}")
rep("else w=pt.cand[rng(pt.cand.size())];if(w>L||look(w)>=0)continue;","else w=pt.cand[rng(pt.cand.size())];if(w>L||look(w)>=0||isBan(w))continue;")
rep("eTabu.clear();removable();printf(\"KE %s kicks","if(getenv(\"VSA_KB\")){gBan=kq;sort(gBan.begin(),gBan.end());}eTabu.clear();removable();printf(\"KE %s kicks")
open(S+'bw/vkb.cpp','w').write(t); print('ok')
