// sched2.cpp: fit a value set into 48 registers. As sched.cpp (anneal the evaluation order and the recipe of every value), plus an
// exact window search (30 Dec): every stretch of W consecutive instructions is re-ordered optimally by dynamic programming over the
// subsets of the stretch, everything outside held fixed; sweeps repeat until nothing changes, then recipes are re-chosen, then a short
// re-anneal ("kick") and the sweeps again. Idea of window re-ordering after the public "register pressure" notebooks; the code is our own.
// argv: secs_per_set seed [registers]; env SCHED_W = window width (default 16, at most 22), SCHED_V=1 prints progress to stderr.
// stdin lines: id limit ns starts.. nt targets.. nv vals.. [nk = the first nk values are in a known good order]
// output: "P id n peak secs | op a b d ..." when it fits, else "F id n bestpeak secs"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;typedef unsigned long long u64;typedef unsigned __int128 u128;
static u64 X;static inline u64 rn(){X^=X<<13;X^=X>>7;X^=X<<17;return X*0x2545F4914F6CDD1DULL;}
static inline int ri(int n){return (int)(((u128)rn()*(unsigned)n)>>64);}static inline double ru(){return (rn()>>11)*0x1p-53;}
static double now(){return (double)clock()/CLOCKS_PER_SEC;}
struct Rec{char op;short a,b;};
int main(int c,char**v){double secs=atof(v[1]);X=atoll(v[2])*0x9E3779B97F4A7C15ULL|1;int REG=c>3?atoi(v[3]):48;string line;
 const int WW=getenv("SCHED_W")?max(4,min(22,atoi(getenv("SCHED_W")))):16;const bool VB=getenv("SCHED_V")!=0;const bool NODP=getenv("SCHED_NODP")!=0;
 vector<u64> dpB(1u<<WW);vector<unsigned char> dpF(1u<<WW),dpL(1u<<WW);
 while(getline(cin,line)){istringstream in(line);string id;u64 L;int ns,nt,nv;if(!(in>>id>>L>>ns))continue;vector<u64> val;vector<u64> S(ns);for(auto&x:S)in>>x;in>>nt;vector<u64> G(nt);for(auto&x:G)in>>x;in>>nv;vector<u64> V(nv);for(auto&x:V)in>>x;int nk=0;if(!(in>>nk))nk=0;
  unordered_map<u64,int> ix;vector<int> reg0;for(int i=0;i<ns;i++)if(!ix.count(S[i])){ix[S[i]]=val.size();val.push_back(S[i]);reg0.push_back(i);}int s0=val.size();
  for(u64 x:V)if(!ix.count(x)){ix[x]=val.size();val.push_back(x);}int n=val.size(),m=n-s0;
  vector<vector<Rec>> R(n);auto put=[&](u64 z,char op,int a,int b){auto it=ix.find(z);if(it!=ix.end()&&it->second>=s0&&it->second!=a&&it->second!=b)R[it->second].push_back({op,(short)a,(short)b});};
  for(int i=0;i<n;i++)for(int j=i;j<n;j++){u64 a=val[i],b=val[j];if(a+b<=L)put(a+b,'+',i,j);if((u128)a*b<=L)put(a*b,'*',i,j);int p=i,q=j;if(a<b)swap(a,b),swap(p,q);if(a>b)put(a-b,'-',p,q);if(a%b==0)put(a/b,'/',p,q);}
  double t0=now();int bestpk=9999;bool ok=false;vector<int> ord(m),pos(n),rc(n),last(n),cur(m+2);vector<int> bo,br;
  // live registers at step t = values still needed after it, plus its own result
  auto prof=[&](int&pk){for(int i=0;i<n;i++)last[i]=-1;for(int t=0;t<m;t++){Rec&r=R[ord[t]][rc[ord[t]]];last[r.a]=t;last[r.b]=t;}
    static int df[4096];memset(df,0,sizeof(int)*(m+2));for(int i=0;i<s0;i++)if(last[i]>=0){df[0]++;df[last[i]]--;}
    for(int t=0;t<m;t++){int u=ord[t];df[t]++;df[max(last[u],t+1)]--;}
    int k=0;pk=0;for(int t=0;t<m;t++){k+=df[t];cur[t]=k;if(k>pk)pk=k;}};
  auto eval=[&](int&pk){prof(pk);long cost=0;for(int t=0;t<m;t++){int o=cur[t]-(REG-2);if(o>0)cost+=o*o;}return cost;}; // annealing cost: squared overflow
  // comparing two schedules: peak first, then the number of steps at the peak, then at peak-1, ... (six levels). Lowering only the steps
  // at the limit does not lower the peak; the levels just under it have to drain first (measured in the public register notebooks).
  struct Hk{int pk;int c[6];bool operator<(const Hk&o)const{if(pk!=o.pk)return pk<o.pk;for(int i=0;i<6;i++)if(c[i]!=o.c[i])return c[i]<o.c[i];return false;}};
  auto hkey=[&]()->Hk{Hk h;memset(&h,0,sizeof h);int pk;prof(pk);h.pk=pk;for(int t=0;t<m;t++){const int d=pk-cur[t];if(d<6)h.c[d]++;}return h;};
  // inside a window the same order as one number: a step at level e (top = current peak) costs 512^e, so one step outweighs all lower ones
  static u64 PW[8];PW[0]=0;PW[1]=1;for(int i=2;i<8;i++)PW[i]=PW[i-1]*512;int top=0;const u64 INF=~0ull;
  auto pc=[&](int k)->u64{const int e=k-(top-6);return e<=0?0:e>6?INF:PW[e];};
  vector<int> widx(n,-1),pidx(n,-1);long dpWin=0,dpHit=0,rcHit=0;
  auto windowDP=[&](int Lw,int w)->bool{ // positions Lw..Lw+w-1 re-ordered exactly; last[] must be current
    const int Rw=Lw+w;const unsigned N=1u<<w;int wu[24];unsigned depm[24],umw[24];bool aftw[24];vector<unsigned> pm;vector<int> pv;
    for(int i=0;i<w;i++){wu[i]=ord[Lw+i];widx[wu[i]]=i;umw[i]=0;}
    int Cth=0;for(int x=0;x<n;x++){const int bx=x<s0?-1:pos[x];if(bx<Lw&&last[x]>=Rw)Cth++;}
    for(int i=0;i<w;i++){Rec&r=R[wu[i]][rc[wu[i]]];depm[i]=0;aftw[i]=last[wu[i]]>=Rw;
      for(int o:{(int)r.a,(int)r.b}){if(widx[o]>=0){depm[i]|=1u<<widx[o];umw[widx[o]]|=1u<<i;}else if(last[o]<Rw){if(pidx[o]<0){pidx[o]=pm.size();pm.push_back(0);pv.push_back(o);}pm[pidx[o]]|=1u<<i;}}}
    const int np=pm.size();
    auto liveAfter=[&](unsigned Sx)->int{int k=Cth;for(int q=0;q<np;q++)k+=(pm[q]&~Sx)!=0;for(unsigned b=Sx;b;b&=b-1){int i=__builtin_ctz(b);k+=aftw[i]||(umw[i]&~Sx)!=0;}return k;};
    auto stepCost=[&](unsigned Sx,int j,int la)->u64{return pc(la+((aftw[j]||(umw[j]&~Sx)!=0)?0:1));}; // INF = above the current peak
    u64 old=0;{unsigned Sx=0;for(int i=0;i<w;i++){Sx|=1u<<i;old+=stepCost(Sx,i,liveAfter(Sx));}}
    bool better=false;
    if(old){dpWin++;for(unsigned q=0;q<N;q++){dpB[q]=INF;dpL[q]=255;}dpB[0]=0;
      for(unsigned Sx=0;Sx<N-1;Sx++){const u64 b0=dpB[Sx];if(b0==INF||b0>=old)continue;
        for(unsigned f=~Sx&(N-1);f;f&=f-1){const int j=__builtin_ctz(f);if(depm[j]&~Sx)continue;const unsigned S2=Sx|1u<<j;if(dpL[S2]==255)dpL[S2]=liveAfter(S2);
          const u64 sc=stepCost(S2,j,dpL[S2]);if(sc==INF)continue;const u64 cst=b0+sc;if(cst<dpB[S2]){dpB[S2]=cst;dpF[S2]=j;}}}
      if(dpB[N-1]<old){better=true;dpHit++;unsigned Sx=N-1;for(int k=w-1;k>=0;k--){const int j=dpF[Sx];ord[Lw+k]=wu[j];Sx^=1u<<j;}for(int k=0;k<w;k++)pos[ord[Lw+k]]=Lw+k;}}
    for(int i=0;i<w;i++)widx[wu[i]]=-1;for(int o:pv)pidx[o]=-1;return better;};
  auto sweeps=[&](int w,double tEnd){int pk;prof(pk);top=pk;bool any=true;for(int pass=0;any&&pass<40&&now()<tEnd;pass++){any=false;const int st=max(1,w/2),off=pass%2?st/2:0;
      if(pass%4<2){for(int Lw=off;Lw<m-2;Lw+=st){const int ww=min(w,m-Lw);if(ww>=3&&windowDP(Lw,ww)){any=true;prof(pk);top=pk;}}}
      else{for(int Lw=max(0,m-w-off);;Lw-=st){if(Lw<0)Lw=0;const int ww=min(w,m-Lw);if(ww>=3&&windowDP(Lw,ww)){any=true;prof(pk);top=pk;}if(Lw==0)break;}}}};
  auto recipes=[&](){Hk k0=hkey();bool any=false;for(int t=0;t<m;t++){const int u=ord[t];if(R[u].size()<2)continue;const int o=rc[u];int bj=o;
      for(int j=0;j<(int)R[u].size();j++){if(j==o)continue;Rec&r=R[u][j];if(pos[r.a]>=t||pos[r.b]>=t)continue;rc[u]=j;const Hk k1=hkey();if(k1<k0){any=true;rcHit++;k0=k1;bj=j;}else if(!(k0<k1)&&ri(8)==0){k0=k1;bj=j;}}
      rc[u]=bj;}return any;};
  auto improve=[&](double tEnd)->int{Hk k0=hkey();for(int g=0;g<30&&now()<tEnd&&k0.pk>REG;g++){sweeps(WW,tEnd);recipes();const Hk k1=hkey();if(!(k1<k0))break;k0=k1;}int pk;prof(pk);return pk;};
  auto anneal=[&](double dur,double Thi,double Tlo,bool stopFit)->int{int pk;long cost=eval(pk);double ts=now(),T=Thi;
    for(long it=0;!(stopFit&&pk<=REG);it++){if((it&255)==0){double f=(now()-ts)/dur;if(f>=1)break;T=Thi*pow(Tlo/Thi,f);}
      int u=ord[ri(m)],pu=pos[u];
      if(ri(4)==0){ // swap two neighbouring blocks that do not depend on each other
        int la=1+ri(8),lb=1+ri(12);if(pu+la+lb>m)continue;bool dep=false;for(int t=pu+la;t<pu+la+lb&&!dep;t++){Rec&q=R[ord[t]][rc[ord[t]]];int a=pos[q.a],b=pos[q.b];dep=(a>=pu&&a<pu+la)||(b>=pu&&b<pu+la);}if(dep)continue;
        auto B=ord.begin()+pu;rotate(B,B+la,B+la+lb);int np;long nc=eval(np);if(nc<=cost||ru()<exp((cost-nc)/T)){cost=nc;pk=np;for(int t=pu;t<pu+la+lb;t++)pos[ord[t]]=t;}else rotate(B,B+lb,B+la+lb);
      }else if(ri(3)){ // move u inside its window
        Rec&r=R[u][rc[u]];int lo=max(pos[r.a],pos[r.b])+1,hi=pu;for(int t=pu+1;t<m;t++){Rec&q=R[ord[t]][rc[ord[t]]];if(q.a==u||q.b==u)break;hi=t;}
        if(hi<=lo)continue;int to=ri(4)?lo+ri(hi-lo+1):(ri(2)?lo:hi);if(to==pu)continue;
        if(to<pu)rotate(ord.begin()+to,ord.begin()+pu,ord.begin()+pu+1);else rotate(ord.begin()+pu,ord.begin()+pu+1,ord.begin()+to+1);
        int np;long nc=eval(np);if(nc<=cost||ru()<exp((cost-nc)/T)){cost=nc;pk=np;for(int t=min(to,pu);t<=max(to,pu);t++)pos[ord[t]]=t;}
        else{if(to<pu)rotate(ord.begin()+to,ord.begin()+to+1,ord.begin()+pu+1);else rotate(ord.begin()+pu,ord.begin()+to,ord.begin()+to+1);}
      }else{ // other recipe for u
        if(R[u].size()<2)continue;int j=ri(R[u].size()),o=rc[u];if(j==o)continue;Rec&r=R[u][j];if(pos[r.a]>=pu||pos[r.b]>=pu)continue;
        rc[u]=j;int np;long nc=eval(np);if(nc<=cost||ru()<exp((cost-nc)/T)){cost=nc;pk=np;}else rc[u]=o;}
      if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}}
    eval(pk);return pk;};
  for(int rs=0;!ok&&(rs==0||now()-t0<secs);rs++){
    // start: depth-first flavoured closure, newest operands preferred
    vector<char> got(n,0);for(int i=0;i<s0;i++){got[i]=1;pos[i]=-1;}int k=0;bool bad=false;vector<double> pr(n);for(auto&x:pr)x=ru();bool hint=nk>0&&rs%3!=2;vector<double> hv(n,1e9);
    if(hint){double z=rs?ru()*6:0;for(int i=0;i<nk;i++)hv[ix[V[i]]]=i+z*ru();for(int g=0;g<6;g++)for(int u=s0;u<n;u++)if(hv[u]<1e9)for(Rec&r:R[u])for(int o:{(int)r.a,(int)r.b})if(o>=s0&&ix[val[o]]==o&&hv[o]>=1e8){double h=hv[u]-.5;if(hv[o]==1e9||-h<hv[o]-1e8)hv[o]=1e8-h;}
      for(auto&x:hv)if(x>=1e8-1e6&&x<1e9)x=1e8-x;}
    while(k<m){int bu=-1,bk=0;double bs=-1e9;for(int u=s0;u<n;u++)if(!got[u])for(int j=0;j<(int)R[u].size();j++){Rec&r=R[u][j];if(got[r.a]&&got[r.b]){double q=min(pos[r.a],pos[r.b])+0.5*max(pos[r.a],pos[r.b]),sc=hint?-hv[u]*1e4+q:q+8*pr[u];if(sc>bs){bs=sc;bu=u;bk=j;}}}
      if(bu<0){bad=true;break;}got[bu]=1;pos[bu]=k;ord[k++]=bu;rc[bu]=bk;}
    if(bad){bestpk=9998;break;}
    int pk;eval(pk);if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}
    const double tr=now(),share=min(secs/3+.01,max(.02,t0+secs-tr)),tEnd=tr+share;
    pk=anneal(NODP?share:share*.35,hint?6:20,hint?.36:.4,true);
    if(pk>REG&&!NODP){ // exact window sweeps, then kicks: a short cool re-anneal from the best state and the sweeps again
      pk=improve(tEnd);if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}
      vector<int> so=ord,sr=rc;Hk sk=hkey();int kicks=0;
      while(pk>REG&&now()<tEnd){kicks++;pk=anneal(min(share*.04,max(.01,tEnd-now())),1.5+2*ru(),.3,true);if(pk<=REG)break;pk=improve(tEnd);const Hk k1=hkey();
        if(!(sk<k1)){sk=k1;so=ord;sr=rc;}else{ord=so;rc=sr;for(int t=0;t<m;t++)pos[ord[t]]=t;prof(pk);}
        if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}}
      if(VB)fprintf(stderr,"%s restart %d peak %d best %d kicks %d | windows searched %ld improved %ld recipe gains %ld (%.1f s)\n",id.c_str(),rs,pk,bestpk,kicks,dpWin,dpHit,rcHit,now()-t0);}
    if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}
    if(bestpk<=REG)ok=true;}
  if(!ok){printf("F %s %d %d %.2f\n",id.c_str(),m,bestpk,now()-t0);fflush(stdout);continue;}
  ord=bo;rc=br;int pk;prof(pk);vector<int> reg(n,-1),fr;vector<char> used(REG,0);for(int i=0;i<s0;i++)if(last[i]>=0){reg[i]=reg0[i];used[reg0[i]]=1;}for(int i=REG-1;i>=0;i--)if(!used[i])fr.push_back(i);
  printf("P %s %d %d %.2f |",id.c_str(),m,pk,now()-t0);
  for(int t=0;t<m;t++){int u=ord[t];Rec r=R[u][rc[u]];int ra=reg[r.a],rb=reg[r.b];if(last[r.a]==t)fr.push_back(ra);if(r.b!=r.a&&last[r.b]==t)fr.push_back(rb);if(fr.empty()){printf(" BAD");break;}int d=fr.back();fr.pop_back();reg[u]=d;if(last[u]<=t)fr.push_back(d);printf(" %c %d %d %d",r.op,ra,rb,d);}
  printf("\n");fflush(stdout);}}
