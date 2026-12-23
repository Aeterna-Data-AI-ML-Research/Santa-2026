import sys
s=open(sys.argv[1]).read()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:70],s.count(a)); s=s.replace(a,b)
rep("static void reroute(){","static double tm_[10];static double nw(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e6+1e-3*t.tv_nsec;}\nstatic long ncall=0;\nstatic void reroute(){double t0_=nw(),t1_;ncall++;auto lapp=[&](int i){t1_=nw();tm_[i]+=t1_-t0_;t0_=t1_;};")
rep("  if(X<0)return;flushOld(1l<<60);u64 x=val[X];","  lapp(0);if(X<0)return;flushOld(1l<<60);u64 x=val[X];")
rep("  int k=rm.size();dK[min(k,15)]++;","  lapp(1);int k=rm.size();dK[min(k,15)]++;")
rep("auto in=[&](u64 v){return NM?","lapp(2);auto in=[&](u64 v){return NM?")
rep("    if(NM&&k>=2){static vector<Hit> nh;","    lapp(3);if(NM&&k>=2){static vector<Hit> nh;")
rep("    if(k>=3&&!NM)near(","    lapp(4);if(k>=3&&!NM)near(")
rep("    if(!hits.empty())nrbh++;","    lapp(5);if(!hits.empty())nrbh++;")
rep("nrba++;hk[min(m,7)]++;","nrba++;lapp(6);hk[min(m,7)]++;")
rep("    addV(x,false,tX);back();}\n  for(auto&r:rm)addV(r.first,false,r.second);removable();}","    addV(x,false,tX);back();}\n  for(auto&r:rm)addV(r.first,false,r.second);removable();lapp(7);}")
rep('  printf("E %s start','  printf("TM calls %ld us: pick %.0f drop %.0f deps %.0f two %.0f near %.0f scan2 %.0f apply %.0f restore %.0f\\n",ncall,tm_[0]/ncall,tm_[1]/ncall,tm_[2]/ncall,tm_[3]/ncall,tm_[4]/ncall,tm_[5]/ncall,tm_[6]/ncall,tm_[7]/ncall);printf("E %s start')
open('vst.cpp','w').write(s)
