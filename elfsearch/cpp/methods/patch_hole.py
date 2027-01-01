"""patch_hole.py : el1.cpp -> hl1.cpp. HOLES (1 Jan): a value may be in the set without a derivation, as a root that costs HK*bits extra values. Kill move: a shared value goes, the values that
break directly become holes, accepted with s^(cost). Holes are closed by the ordinary rebuild with that budget, or for nothing when a relation to them appears. VSA_HR=0 (default) = el1 unchanged."""
import sys
S='/Volumes/pics/kaggle/CASMI/tmp/claude-501/s/612400244982/scratchpad/'
s=open(S+'farm/eng/el1.cpp').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:90]); s=s.replace(a,b)
rep("static u64 val[MV];static bool alive_[MV],isS[MV],isT[MV];","""static bool isH[MV];static int nh=0;static vector<u64> HV; // holes: HV = their values, so that put-aside values come back as what they were
static int HR=getenv("VSA_HR")?atoi(getenv("VSA_HR")):0,HM=getenv("VSA_HM")?atoi(getenv("VSA_HM")):6,HP=getenv("VSA_HP")?atoi(getenv("VSA_HP")):40;static double HK=getenv("VSA_HK")?atof(getenv("VSA_HK")):.06,HE=getenv("VSA_HE")?atof(getenv("VSA_HE")):.72;
static long hTry=0,hOk=0,hNew=0,hFree=0,hReb=0,hRebT=0,hGone=0;static double hSum=0;static long hCnt=0;
static inline double hcost(u64 v){double b=64-__builtin_clzll(v);return max(.5,HK*b);}
static inline bool inHV(u64 w){for(u64 x:HV)if(x==w)return true;return false;}
static inline void hvDel(u64 w){for(size_t i=0;i<HV.size();i++)if(HV[i]==w){HV[i]=HV.back();HV.pop_back();return;}}
static u64 val[MV];static bool alive_[MV],isS[MV],isT[MV];""")
rep("alive_[s]=true;isS[s]=st;isT[s]=tg;","alive_[s]=true;isS[s]=st;isT[s]=tg;isH[s]=!HV.empty()&&inHV(w);nh+=isH[s];")
rep("if(oneS==s)oneS=-1;alive_[s]=false;","if(oneS==s)oneS=-1;alive_[s]=false;if(isH[s]){isH[s]=false;nh--;}")
rep("if(isS[act[i]]||act[i]==pseudo||act[i]==oneS)g(act[i]);","if(isS[act[i]]||act[i]==pseudo||act[i]==oneS||isH[act[i]])g(act[i]);")
rep("if(v==oneS&&!isS[v]&&v!=pseudo){","if((v==oneS||isH[v])&&!isS[v]&&v!=pseudo){")
rep("int v=ord[i];if(isS[v]||v==pseudo||v==oneS)continue;BS acc","int v=ord[i];if(isS[v]||v==pseudo||v==oneS||isH[v])continue;BS acc")
rep("if(m==oneS||(m==s&&one))return;","if(m==oneS||isH[m]||(m==s&&one))return;")
rep("static int virtualAdd(u64 w){ // updates N,R as if w was added; returns its slot. Undo with N0,R0\n  int s=freeS.back();","static int virtualAdd(u64 w){ // updates N,R as if w was added; returns its slot. Undo with N0,R0\n  int s=freeS.back();isH[s]=false;")
rep("static void check(){int c=na-nst;","static void check(){if(nh)return;int c=na-nst;")
# purge: no record with holes
rep("removable();}lastS=-1;if(na-nst<=bBest){","removable();}lastS=-1;if(!nh&&na-nst<=bBest){")
rep("if(bVals.empty())return;flushOld(1l<<60);","if(bVals.empty())return;HV.clear();flushOld(1l<<60);")
# rebuild move
rep("if(AB){}else if(FX)X=look(FX);","bool hx=false;if(AB){}else if(FX)X=look(FX);else if(nh&&(int)rng(100)<HP){int q=rng(nh);for(int i=0;i<na;i++)if(isH[act[i]]&&q--==0){X=act[i];hx=true;break;}}")
rep("else if((int)rng(100)<BIGP){BS o1,o2,tm;","if(hx||AB||FX){}else if((int)rng(100)<BIGP){BS o1,o2,tm;")
rep("int v=act[rng(na)];if(isS[v]||v==oneS)continue;int d=0;","int v=act[rng(na)];if(isS[v]||v==oneS||isH[v])continue;int d=0;")
rep("if(!AB&&k==1&&(int)rng(100)>=K1){","if(hx){hRebT++;double c=hcost(x)+(curF>=HE?8*(curF-HE)/max(.01,.8-HE):0);k+=(int)c;if(rng.u()<c-(int)c)k++;k=min(k,8);}else if(!AB&&k==1&&(int)rng(100)>=K1){")
rep("if(k>=1){if(!AB){remV(X);if(closure()!=na){","if(k>=1){if(!AB){remV(X);if(hx)hvDel(x);if(closure()!=na){")
rep("hk[min(m,7)]++;dRB[min(k0,15)]+=k0-m;back();removable();check();return;}\n        static vector<int> ad,tf;","hk[min(m,7)]++;dRB[min(k0,15)]+=k0-m;if(hx)hReb++;back();removable();check();return;}\n        static vector<int> ad,tf;")
rep("    addV(x,false,tX);back();}\n  if(FXP)printf(\"PA %d -1\\n\",(int)rm.size());","    if(hx)HV.push_back(x);addV(x,false,tX);back();}\n  if(FXP)printf(\"PA %d -1\\n\",(int)rm.size());")
# kill + free sweep
rep("static void purge(){while","""static void holeFree(){ // a hole that has a derivation not resting on itself is a normal value again (N must be current)
  for(bool ch=true;ch&&nh;){ch=false;for(int i=0;i<na&&!ch;i++){int h=act[i];if(!isH[h])continue;for(int t:inc_[h]){const Tri&r=T[t];int p,q;if(r.c==h){p=r.a;q=r.b;}else if(r.a==r.b)continue;else if(r.a==h){p=r.c;q=r.b;}else{p=r.c;q=r.a;}
      if(p==h||q==h)continue;if(!((N[p].w[h>>6]|N[q].w[h>>6])>>(h&63)&1)){isH[h]=false;nh--;hvDel(val[h]);hFree++;ch=true;break;}}}if(ch)removable();}
  if(HV.size()>(size_t)nh){size_t j=0;for(size_t i=0;i<HV.size();i++)if(look(HV[i])>=0)HV[j++]=HV[i];else hGone++;HV.resize(j);}}
static void kill(double s){
  if(nh>=HM)return;int v=-1;for(int t=0;t<20;t++){int u=act[rng(na)];if(isS[u]||isT[u]||isH[u]||u==oneS)continue;if(find(R.begin(),R.end(),u)!=R.end())continue;v=u;break;}if(v<0)return;
  hTry++;flushOld(1l<<60);static int od[MV];closure();const int n0=no;memcpy(od,ord,sizeof(int)*n0);static bool sp[MV];for(int i=0;i<na;i++)sp[act[i]]=false;for(int u:R)sp[u]=true;const u64 w=val[v];
  static vector<int> nw;nw.clear();double c=-1;remV(v);bool ok=true;while(closure()!=na){int u=-1;for(int i=0;i<n0;i++)if(od[i]!=v&&!got[od[i]]){u=od[i];break;}if(u<0)abort();isH[u]=true;nh++;HV.push_back(val[u]);nw.push_back(u);c+=hcost(val[u]);if(nh>HM||c>12){ok=false;break;}}
  if(ok){removable();for(int u:R)if(!sp[u])c-=1;ok=c<=0||rng.u()<pow(min(s,1.),c);}
  if(!ok){for(int u:nw){isH[u]=false;nh--;hvDel(val[u]);}addV(w);removable();return;}
  hOk++;hNew+=nw.size();}
static void purge(){while""")
rep("if((s<2||trc)&&R.size()&&((ev&511)==0","if(!nh&&(s<2||trc)&&R.size()&&((ev&511)==0")
rep("if(PG&&f>=.8)purge();for(int q=0;q<4;q++){","if(PG&&f>=.8)purge();if(HR){if(f<HE&&((int)(f*100)&3)!=3)for(int q=0;q<HR;q++){kill(s);flushOld(1l<<60);}if(nh)holeFree();hSum+=nh;hCnt++;lastS=-1;}for(int q=0;q<4;q++){")
rep("double f=(t-t0)/secs;if(f>=1)break;curS=s;curF=f;","double f=(t-t0)/secs;if(f>=1&&!nh)break;curS=s;curF=f;if(HR&&f>=.8&&nh){if(bVals.empty()){fprintf(stderr,\"holes left and no stored set\\n\");printf(\"LA holes: kills tried %ld taken %ld new %ld | free %ld rebuilt %ld of %ld dropped %ld left %d\\n\",hTry,hOk,hNew,hFree,hReb,hRebT,hGone,nh);printf(\"E %s start %d end %d best %d | holes left\\n\",id.c_str(),start,start,start);return 0;}loadBest();}")
rep("""printf("TR s %.3f n %d R %zu shr %.1f min %d sm %d\\n",s,na-nst,R.size(),trS/max(1l,trN),trM,nsm);""","""printf("TR s %.3f n %d R %zu shr %.1f min %d sm %d",s,na-nst,R.size(),trS/max(1l,trN),trM==1<<30?0:trM,nsm);if(HR)printf(" h %.2f",hSum/max(1l,hCnt));printf("\\n");hSum=0;hCnt=0;""")
rep("""  if(getenv("VSA_DG"))printf("DL loads""","""  if(HR)printf("LA holes: kills tried %ld taken %ld new holes %ld | closed free %ld rebuilt %ld of %ld dropped %ld\\n",hTry,hOk,hNew,hFree,hReb,hRebT,hGone);
  if(getenv("VSA_DG"))printf("DL loads""")
open('hl1.cpp','w').write(s); print('ok',len(s))
