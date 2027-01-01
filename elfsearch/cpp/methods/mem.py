"""mem.py : el1 -> pm1. PLAN MEMORY (1 Jan): every plan the generators find for a value x is kept (ring of VSA_PMC per x). VSA_PM=p: in p % of the rebuild calls the plans come from memory only
(checked against the pair table first), which costs microseconds instead of the full search. VSA_PM=0 = el1."""
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
s=open(S+'farm/eng/el1.cpp').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
rep("#include <string>\n","#include <string>\n#include <unordered_map>\n")
rep("static void reroute(){","""struct PM_{vector<Hit> h;vector<u64> k;int p=0;};static std::unordered_map<u64,PM_> pmM;static int PMP=getenv("VSA_PM")?atoi(getenv("VSA_PM")):0,PMC=getenv("VSA_PMC")?atoi(getenv("VSA_PMC")):64;static long pmQ=0,pmF=0,pmA=0,pmS=0,pmG=0,pmGA=0;static double pmT=0,pmGT=0;
static u64 pmK(const Hit&h){u64 k=0;for(int q=0;q<h.n;q++)k+=hh(h.v[q]^0x5bd1e995)*7;return k;}
static void pmPut(u64 x,const Hit&h0){Hit h=h0;if(h.n<1||h.n>6)return;for(int q=0;q<h.n;q++)if(h.v[q]==x||!h.v[q]||h.v[q]>L)return;PM_&e=pmM[x];u64 k=pmK(h);for(u64 z:e.k)if(z==k)return;h.src=0;pmS++;if((int)e.h.size()<PMC){e.h.push_back(h);e.k.push_back(k);}else{e.h[e.p]=h;e.k[e.p]=k;e.p=(e.p+1)%PMC;}if(pmM.size()>400000)pmM.clear();}
static void reroute(){""")
rep("    if(k>=1)loadK();auto in=[&]","""    const bool mem=PMP&&!AB&&!FX&&!POL&&(int)rng(100)<PMP;const double pm0=PMP?now():0;
    if(mem){pmQ++;auto it=pmM.find(x);if(it!=pmM.end())for(auto&p:it->second.h){if(p.n>k+3)continue;Hit h=p;int m=0,g=0;for(int q=0;q<p.n;q++)if(look(p.v[q])<0){h.v[m++]=p.v[q];g+=pt.count(p.v[q])>0;}if(m>k||(m&&!g)||(!m&&pt.count(x)<1))continue;h.n=m;
        int old=0;for(int q=0;q<m;q++)for(auto&r:rm)if(r.first==h.v[q]){old++;break;}if(old==m&&m>=k0)continue;if(m)hits.push_back(h);}if(!hits.empty())pmF++;}
    else{
    if(k>=1)loadK();auto in=[&]""")
rep("    if(!hits.empty())nrbh++;","    if(PMP&&!AB&&!POL)for(auto&h:hits)pmPut(x,h);}if(PMP){(mem?pmT:pmGT)+=now()-pm0;if(!mem)pmG++;}\n    if(!hits.empty())nrbh++;")
rep("    if(FXP){printf(\"PR\");for(auto&r:rm)printf(\" %llu\",(unsigned long long)r.first);printf(\" | dep %zu | Y %zu | inP\",dep.size(),Y.size());","    if(FXP){printf(\"PR\");for(auto&r:rm)printf(\" %llu\",(unsigned long long)r.first);printf(\" | dep %zu | inP\",dep.size());")
rep("        if(!LAX){gAcc=1;","        if(!LAX){if(PMP)(mem?pmA:pmGA)++;gAcc=1;")
rep("""  if(getenv("VSA_DG"))printf("DL loads""","""  if(PMP)printf("LA memory: calls %ld with plan %ld accepted %ld time %.1f | search calls %ld accepted %ld time %.1f | stored %ld for %zu values\\n",pmQ,pmF,pmA,pmT,pmG,pmGA,pmGT,pmS,pmM.size());
  if(getenv("VSA_DG"))printf("DL loads""")
open('pm1.cpp','w').write(s)
