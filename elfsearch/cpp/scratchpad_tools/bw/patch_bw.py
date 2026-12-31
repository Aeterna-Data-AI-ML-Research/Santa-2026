"""patch_bw.py : vslow.cpp -> bw/vbw.cpp with a BASE WALK (VSA_BW=max steps, inside the shared-value elimination of polish mode):
an equal-cost replacement of a shared value is KEPT instead of undone, the replaced value joins a ban list that no plan may bring back, and the walk goes on
from the new state. Every kept step prints a BW line and the value set (BS line); a shorter set is printed as usual (P4 and V lines)."""
D='/Volumes/pics/kaggle/santa/elfsearch/cpp/'; S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
t=open(D+'vslow.cpp').read()
def rep(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:60]); t=t.replace(a,b)
rep("static u64 eBan=0;","static u64 eBan=0;static vector<u64> eTabu; /* base walk: values no plan may bring back */")
rep("if(eBan){bool ban=false;for(int q=0;q<h.n;q++)ban|=h.v[q]==eBan;if(ban)continue;}","if(eBan){bool ban=false;for(int q=0;q<h.n;q++)ban|=h.v[q]==eBan;if(ban)continue;}if(!eTabu.empty()){bool ban=false;for(int q=0;q<h.n;q++)ban|=binary_search(eTabu.begin(),eTabu.end(),h.v[q]);if(ban)continue;}")
rep("long nv=0,ntry=0,nw=0,kSum=0,neq=0,nw5=0;const int EQ=getenv(\"VSA_EQ\")?1:0;","long nv=0,ntry=0,nw=0,kSum=0,neq=0,nw5=0,nacc=0;const int EQ=getenv(\"VSA_EQ\")?1:0,BW=getenv(\"VSA_BW\")?atoi(getenv(\"VSA_BW\")):0,BT=getenv(\"VSA_BT\")?atoi(getenv(\"VSA_BT\")):1<<30;vector<u64> bwq; /* BT: length of the ban list (oldest leaves first) */")
rep("if(ok){nw++;printf(\"P4 %s %d -> %d (value of %d bits, %d targets on it, %d values freed)\\n\",id.c_str(),size0,na-nst,64-__builtin_clzll(vq),d,K);fflush(stdout);removable();check();snap();size0=na-nst;}else sync();}}",
    "if(ok){nw++;printf(\"P4 %s %d -> %d (value of %d bits, %d targets on it, %d values freed)\\n\",id.c_str(),size0,na-nst,64-__builtin_clzll(vq),d,K);fflush(stdout);removable();check();snap();size0=na-nst;}"
    "else if(eq&&BW&&na-nst==size0&&closure()==na){nacc++;bwq.push_back(vq);if((int)bwq.size()>BT)bwq.erase(bwq.begin());eTabu=bwq;sort(eTabu.begin(),eTabu.end());removable();snap();"
    "printf(\"BW %s step %ld size %d out %d-bit value with %d targets on it, %d values freed, time %.0f s\\n\",id.c_str(),nacc,na-nst,64-__builtin_clzll(vq),d,K,now()-tp);printf(\"BS %s %d\",id.c_str(),na-nst);for(int i=0;i<na;i++)if(!isS[act[i]])printf(\" %llu\",(unsigned long long)val[act[i]]);printf(\"\\n\");fflush(stdout);if(nacc>=BW)out=true;}"
    "else sync();if(out)break;}}")
open(S+'bw/vbw.cpp','w').write(t); print('patched',len(t))
