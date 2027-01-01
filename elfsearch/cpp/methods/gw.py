"""gw.py : me1 -> gw1. SHAKEN PRICES (1 Jan): every value has a random price factor g in {1, VSA_GW} (half of the values each, by hash and period); the walk samples s^n * prod g. The factors are drawn anew
every VSA_GP seconds and are all 1 in the last VSA_GE of every period and for f >= VSA_GF. VSA_GW=0 (default) = me1."""
s=open('me1.cpp').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
rep("static void reroute(){","""static double GW=getenv("VSA_GW")?atof(getenv("VSA_GW")):0,GP=getenv("VSA_GP")?atof(getenv("VSA_GP")):20,GE=getenv("VSA_GE")?atof(getenv("VSA_GE")):.3,GF=getenv("VSA_GF")?atof(getenv("VSA_GF")):.8;static u64 gwS=0;static long gwN=0,gwR=0,gwB=0; // gwS = salt of this period, 0 = all prices equal
static inline bool dear(u64 w){return gwS&&(hh(w^gwS)>>17&1);}
static void reroute(){""",1)
rep("      const bool cl=closure()==na;if(cl&&gSkip>0)","      bool cl=closure()==na;if(cl&&gwS&&!POL&&!AB){double p=1;for(int q=0;q<m;q++)if(dear(val[a[q]]))p*=GW;for(auto&r:rm)if(dear(r.first))p/=GW;if(rng.u()>=p){cl=false;gwB++;remV(sx);for(int q=0;q<m;q++)remV(a[q]);continue;}}if(cl&&gSkip>0)")
rep("if(w>L||look(w)>=0)continue;if(SCAP&&nsm>=SCAP&&sml(w))continue;","if(w>L||look(w)>=0)continue;if(gwS&&dear(w)&&rng.u()>=GW){gwR++;continue;}if(SCAP&&nsm>=SCAP&&sml(w))continue;")
rep("double f=(t-t0)/secs;if(f>=1)break;curS=s;curF=f;","double f=(t-t0)/secs;if(f>=1)break;curS=s;curF=f;if(GW>0){double q=(t-t0)/GP;long p=(long)q;gwS=f>=GF||q-p>=1-GE?0:hh(p*7919+rng0)|1;}")
rep("rng.s=hh(atoll(v[2])+1)|1;","rng.s=hh(atoll(v[2])+1)|1;rng0=rng.s;")
rep("static u64 gwS=0;","static u64 gwS=0,rng0=0;")
rep("""  if(getenv("VSA_DG"))printf("DL loads""","""  if(GW>0)printf("LA prices: adds refused %ld plans refused %ld\\n",gwR,gwB);
  if(getenv("VSA_DG"))printf("DL loads""")
open('gw1.cpp','w').write(s)
