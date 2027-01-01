"""nov.py : el1 -> nv1. NOVELTY (1 Jan): a rebuild plan (value + its new values) has a use count. VSA_NV=1: among plans of equal size the least used comes first. VSA_NVR=r: an equal-length plan used c times is skipped with probability 1-1/(1+r*c). Both 0 = el1."""
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
s=open(S+'farm/eng/el1.cpp').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
rep("#include <string>\n","#include <string>\n#include <unordered_map>\n")
rep("static void reroute(){","""static std::unordered_map<u64,int> nvM;static int NVP=getenv("VSA_NV")?atoi(getenv("VSA_NV")):0;static double NVR=getenv("VSA_NVR")?atof(getenv("VSA_NVR")):0;static long nvS=0,nvO=0,nvN=0;
static u64 nvK(u64 x,const Hit&h){u64 k=hh(x);for(int q=0;q<h.n&&q<7;q++)k+=hh(h.v[q]^0x5bd1e995)*7;return k;}
static int nvC(u64 k){auto i=nvM.find(k);return i==nvM.end()?0:i->second;}
static void reroute(){""")
rep("    if(AB){if(gOut){gOut->clear();","""    if(NVP&&!AB&&hits.size()>1){static vector<pair<int,Hit>> q;q.clear();for(auto&h:hits)q.push_back({h.n*1000+min(999,nvC(nvK(x,h))),h});stable_sort(q.begin(),q.end(),[](const pair<int,Hit>&a,const pair<int,Hit>&b){return a.first<b.first;});for(size_t i=0;i<q.size();i++)hits[i]=q[i].second;}
    if(AB){if(gOut){gOut->clear();""")
rep("Hit&H=hits[j];if(H.n>k)continue;if(SCAP)","Hit&H=hits[j];if(H.n>k)continue;const u64 nk=(NVP||NVR>0)?nvK(x,H):0;if(NVR>0&&!POL&&H.n>=k0&&rng.u()*(1+NVR*nvC(nk))>=1){nvS++;continue;}if(SCAP)")
rep("        if(!LAX){gAcc=1;","        if(!LAX){if(NVP||NVR>0){int&c=nvM[nk];if(c++)nvO++;else nvN++;if(nvM.size()>4000000)nvM.clear();}gAcc=1;")
rep("""  if(getenv("VSA_DG"))printf("DL loads""","""  if(NVP||NVR>0)printf("LA novelty: new plans %ld, used before %ld, skipped %ld\\n",nvN,nvO,nvS);
  if(getenv("VSA_DG"))printf("DL loads""")
open('nv1.cpp','w').write(s)
