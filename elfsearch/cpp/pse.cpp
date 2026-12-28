// pse.cpp : second engine (28 Dec 2026). ORDERED value-set annealer: the state is a program order of values, so the
// 48-register limit is exact at every step. Built for the large-target puzzles (48-60 bits), where records sit at the
// register limit and the unordered annealer (vslow.cpp) finds shorter value sets that cannot be placed.
//
// State: starting values, then computed values in evaluation order. A triple {a,b,c} with a+b=c or a*b=c "supports"
// whichever member comes LAST in the order (c=a+b, a=c-b, a=c/b); a triple a+a=c or a*a=c supports c only.
// A value is legal while it has at least one support, so the order is always a real program. With a fixed order
// "which values can be dropped" needs no fixpoint: x is droppable unless it lies in every support of some later value.
// Moves: add a value (rate s) at a legal place, drop a droppable value (rate 1 each), move a value in the order.
// Registers: every evaluation walks the order backwards, picks a recipe for every value the program needs (targets and
// operands of chosen recipes; spares are skipped), then counts the values alive after each step exactly as the fitter
// sched.cpp does. Squared overflow above 48 is the energy: zero exactly when the program fits.
// stdin: id limit nstart starts.. ntarget targets.. nvals vals(in a good order if known)
// argv: secs seed shi slo best [rbfrac .8]      env: PSE_TR PSE_SOFT PSE_PM PSE_UP PSE_MAXD PSE_NM PSE_RP PSE_DG PSE_TEST PSE_CHECK
// PSE_EMIT=1: no search, the given order is written as a program if it fits (secs>0: a short order-only search first)
// output: "TR ..." progress, "P id n peak secs | op a b d ..." for every shorter program that fits, "E ..." summary
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <ctime>
#include <vector>
#include <array>
#include <algorithm>
#include <string>
using namespace std;
typedef uint64_t u64; typedef unsigned __int128 u128;
static double now(){timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
struct Rng{u64 s;u64 n(){s^=s<<13;s^=s>>7;s^=s<<17;return s;}uint32_t operator()(uint32_t k){return (uint32_t)(((u128)n()*k)>>64);}double u(){return (n()>>11)*0x1p-53;}}rng;
static const int MV=512;static int REG=48,SOFT=48;static u64 L;static string id;
static inline u64 hh(u64 v){return v*0x9E3779B97F4A7C15ULL;}

// ---- value -> number of pair relations with the current set (same table as vslow.cpp); cand = values with >= 2
struct Pairs{
  struct E{u64 k;int c,p;};int bits=16;vector<E> t;vector<u64> cand;size_t used=0;
  void init(){t.assign(1u<<bits,E{0,0,-1});cand.clear();used=0;}
  inline size_t find(u64 v)const{size_t i=hh(v)>>(64-bits),m=(1u<<bits)-1;while(t[i].k&&t[i].k!=v)i=(i+1)&m;return i;}
  inline int count(u64 v)const{return t[find(v)].c;}
  void inc(u64 v){if(used*2>t.size())grow();E&e=t[find(v)];if(!e.k){e.k=v;used++;}if(++e.c==2){e.p=cand.size();cand.push_back(v);}}
  void dec(u64 v){size_t i=find(v);E&e=t[i];if(--e.c==1){int p=e.p;u64 l=cand.back();cand.pop_back();if(l!=v){cand[p]=l;t[find(l)].p=p;}e.p=-1;}
    else if(e.c==0){used--;size_t m=(1u<<bits)-1,j=i;for(;;){j=(j+1)&m;if(!t[j].k)break;size_t h=hh(t[j].k)>>(64-bits);if(((j-h)&m)>=((j-i)&m)){t[i]=t[j];i=j;}}t[i]=E{0,0,-1};}}
  void grow(){vector<E> o;o.swap(t);bits++;t.assign(1u<<bits,E{0,0,-1});for(auto&e:o)if(e.k)t[find(e.k)]=e;}
}pt;
template<class F>static inline void rels(u64 w,u64 y,F f){ // all z with a relation {w,y,z}
  if(w+y<=L)f(w+y); if(w>y)f(w-y); else if(y>w)f(y-w);
  if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L)f((u64)p); if(w>y){if(w%y==0)f(w/y);}else if(y>w){if(y%w==0)f(y/w);}}
}

// ---- values, order, triples, supports
static u64 val[MV];static bool pres[MV],isS[MV],isT[MV];static int pos[MV],sreg[MV];static vector<int> freeS,ord,stv;
static u64 vk[8192];static short vv[8192];
static inline int look(u64 v){size_t i=hh(v)>>51;while(vk[i]){if(vk[i]==v)return vv[i];i=(i+1)&8191;}return -1;}
static void vput(u64 v,int s){size_t i=hh(v)>>51;while(vk[i])i=(i+1)&8191;vk[i]=v;vv[i]=s;}
static void vdel(u64 v){size_t i=hh(v)>>51;while(vk[i]!=v)i=(i+1)&8191;size_t j=i;for(;;){j=(j+1)&8191;if(!vk[j])break;size_t h=hh(vk[j])>>51;if(((j-h)&8191)>=((j-i)&8191)){vk[i]=vk[j];vv[i]=vv[j];i=j;}}vk[i]=0;}
struct Tri{int a,b,c;bool alive,rep;int sup;}; // rep: a==b (a+a=c or a*a=c); sup = the value this triple supports now, or -1
static vector<Tri> T;static vector<int> freeT;static vector<int> inc_[MV],S[MV];
static int nec[MV][2],needed[MV],pseudoX=-1;static double vd[MV],vi[MV];static vector<int> R;static int rpos[MV];static vector<int> dirty;static bool isDirty[MV];
static inline int supOf(const Tri&t){
  if(t.rep)return (!isS[t.c]&&pos[t.c]>pos[t.a])?t.c:-1;
  int b=t.a;if(pos[t.b]>pos[b])b=t.b;if(pos[t.c]>pos[b])b=t.c;return pos[b]>=0?b:-1;}
static inline void others(const Tri&t,int y,int&p,int&q){if(t.rep){p=q=t.a;return;}if(y==t.a){p=t.b;q=t.c;}else if(y==t.b){p=t.a;q=t.c;}else{p=t.a;q=t.b;}}
static void touchR(int x){bool want=pres[x]&&!isS[x]&&!isT[x]&&needed[x]==0;
  if(want&&rpos[x]<0){rpos[x]=R.size();R.push_back(x);}else if(!want&&rpos[x]>=0){int l=R.back();R[rpos[x]]=l;rpos[l]=rpos[x];R.pop_back();rpos[x]=-1;}}
static void setNec(int y,int n0,int n1){
  if(nec[y][0]==n0&&nec[y][1]==n1)return;
  for(int k=0;k<2;k++){int o=nec[y][k];if(o>=0){needed[o]--;touchR(o);}}
  nec[y][0]=n0;nec[y][1]=n1;for(int k=0;k<2;k++){int o=nec[y][k];if(o>=0){needed[o]++;touchR(o);}}}
static void recNec(int y){ // values that lie in every support of y
  if(!pres[y]||isS[y]||val[y]==1||y==pseudoX||S[y].empty()){setNec(y,-1,-1);return;}
  int c0,c1;others(T[S[y][0]],y,c0,c1);if(c1==c0)c1=-1;
  for(size_t i=1;i<S[y].size()&&(c0>=0||c1>=0);i++){int p,q;others(T[S[y][i]],y,p,q);if(c0>=0&&c0!=p&&c0!=q)c0=-1;if(c1>=0&&c1!=p&&c1!=q)c1=-1;}
  if(c0<0){c0=c1;c1=-1;}setNec(y,c0,c1);}
static inline void mark(int y){if(y>=0&&!isDirty[y]){isDirty[y]=true;dirty.push_back(y);}}
static void flushDirty(){for(int y:dirty){isDirty[y]=false;recNec(y);}dirty.clear();}
static inline void delFrom(vector<int>&v,int x){for(size_t i=0;i<v.size();i++)if(v[i]==x){v[i]=v.back();v.pop_back();return;}}
static void mkTri(int a,int b,int c,bool rep){
  int t;if(freeT.empty()){t=T.size();T.push_back({});}else{t=freeT.back();freeT.pop_back();}
  T[t]={a,b,c,true,rep,-1};inc_[a].push_back(t);if(!rep)inc_[b].push_back(t);inc_[c].push_back(t);
  int s=supOf(T[t]);T[t].sup=s;if(s>=0){S[s].push_back(t);mark(s);}}
static bool legal(int y){return isS[y]||val[y]==1||!S[y].empty();}
// add w at index idx of the order. The caller checks legal(slot) afterwards and removes the value if it has no support.
static int addValue(u64 w,int idx,bool target,bool pairs=true){
  int s=freeS.back();freeS.pop_back();val[s]=w;vd[s]=(double)(int64_t)w;vi[s]=1.0/vd[s];pres[s]=true;isS[s]=idx<0;isT[s]=target;S[s].clear();inc_[s].clear();nec[s][0]=nec[s][1]=-1;needed[s]=0;rpos[s]=-1;
  static vector<int> cur;cur.clear();for(int x:stv)cur.push_back(x);for(int x:ord)cur.push_back(x);
  if(idx<0){pos[s]=-1;stv.push_back(s);}else{ord.insert(ord.begin()+idx,s);for(size_t i=idx;i<ord.size();i++)pos[ord[i]]=i;}
  vput(w,s);
  for(int y:cur){bool rd=false;rels(w,val[y],[&](u64 z){if(pairs)pt.inc(z);int sz=look(z);if(sz<0||sz==s)return;
    if(sz==y){if(!rd){rd=true;mkTri(y,y,s,true);}}else if(y<sz)mkTri(s,y,sz,false);});}
  {u64 lz=0;rels(w,w,[&](u64 z){if(pairs)pt.inc(z);if(z==lz)return;lz=z;int sz=look(z);if(sz>=0&&sz!=s)mkTri(s,s,sz,true);});}
  flushDirty();touchR(s);return s;}
static void removeValue(int x,bool pairs=true){
  for(int t:inc_[x]){Tri&r=T[t];if(!r.alive)continue;r.alive=false;if(r.sup>=0&&r.sup!=x){delFrom(S[r.sup],t);mark(r.sup);}
    if(r.a!=x)delFrom(inc_[r.a],t);if(!r.rep&&r.b!=x)delFrom(inc_[r.b],t);if(r.c!=x)delFrom(inc_[r.c],t);freeT.push_back(t);}
  inc_[x].clear();S[x].clear();setNec(x,-1,-1);
  if(isS[x])delFrom(stv,x);else{int p=pos[x];ord.erase(ord.begin()+p);for(size_t i=p;i<ord.size();i++)pos[ord[i]]=i;}
  vdel(val[x]);pres[x]=false;touchR(x);
  if(pairs){u64 w=val[x];for(int y:stv)rels(w,val[y],[&](u64 z){pt.dec(z);});for(int y:ord)rels(w,val[y],[&](u64 z){pt.dec(z);});rels(w,w,[&](u64 z){pt.dec(z);});}
  flushDirty();freeS.push_back(x);}
static void pairAdj(u64 w,int self,int sg){ // the pair-table part of adding (sg>0) or removing w, for trial changes that were made without it
  auto f=[&](u64 z){if(sg>0)pt.inc(z);else pt.dec(z);};for(int y:stv)if(y!=self)rels(w,val[y],f);for(int y:ord)if(y!=self)rels(w,val[y],f);rels(w,w,f);}
// move x to index q; returns false (state unchanged in its legality sense: caller moves it back) if some value lost its last support
static bool moveValue(int x,int q){
  int p=pos[x];if(p==q)return true;ord.erase(ord.begin()+p);ord.insert(ord.begin()+q,x);for(int i=min(p,q);i<=max(p,q);i++)pos[ord[i]]=i;
  static vector<int> ch;ch.clear();
  for(int t:inc_[x]){Tri&r=T[t];int s=supOf(r);if(s==r.sup)continue;if(r.sup>=0){delFrom(S[r.sup],t);mark(r.sup);ch.push_back(r.sup);}r.sup=s;if(s>=0){S[s].push_back(t);mark(s);ch.push_back(s);}}
  flushDirty();bool ok=legal(x);for(int y:ch)ok&=legal(y);return ok;}

static void reindex(){ // the order was replaced as a whole: positions, supports and necessary values again
  for(size_t i=0;i<ord.size();i++)pos[ord[i]]=i;
  for(size_t t=0;t<T.size();t++){Tri&r=T[t];if(!r.alive)continue;int s=supOf(r);if(s==r.sup)continue;if(r.sup>=0){delFrom(S[r.sup],t);mark(r.sup);}r.sup=s;if(s>=0){S[s].push_back(t);mark(s);}}
  flushDirty();}
static bool resort(const vector<int>&h){ // new order that follows h as closely as a legal program can: a value that cannot be derived yet waits until it can
  static bool pl[MV];static vector<int> out,pend;out.clear();pend.clear();for(int s:stv)pl[s]=true;for(int s:h)pl[s]=false;
  auto can=[&](int y){if(val[y]==1)return true;for(int t:inc_[y]){const Tri&r=T[t];if(r.rep){if(r.c==y&&pl[r.a])return true;}else{int p,q;others(r,y,p,q);if(pl[p]&&pl[q])return true;}}return false;};
  for(int y:h){if(!can(y)){pend.push_back(y);continue;}pl[y]=true;out.push_back(y);
    for(bool g=!pend.empty();g;){g=false;for(size_t i=0;i<pend.size();i++)if(can(pend[i])){int z=pend[i];pl[z]=true;out.push_back(z);pend.erase(pend.begin()+i);g=true;break;}}}
  if(!pend.empty())return false;ord=out;reindex();return true;}

// ---- registers: recipes chosen from the last step backwards, then the exact count of values alive after every step
static int chT[MV],lastU[MV],dfb[MV+8],hotP[64],hotN=0; // hotP: steps above the soft limit at the last evaluation
static bool liveF[MV];static int nLive=0; // liveF: the value is part of the program (a target, or an operand of a chosen recipe); the others are spares and cost nothing
static long regE(int&pk){
  // 28 Dec, after the first trials: (1) only the program counts. A spare value is never computed, so it holds no register; counting it made 85 % of all additions
  // fail on tight puzzles. (2) The energy is zero exactly when the program fits (SOFT = 48): with 47 the search traded about 4 steps for emptier registers.
  int m=ord.size();for(int s:stv)lastU[s]=-1;for(int s:ord)lastU[s]=-1;nLive=0;
  for(int t=m-1;t>=0;t--){int y=ord[t];chT[y]=-1;liveF[y]=isT[y]||lastU[y]>=0;if(!liveF[y])continue;nLive++;if(val[y]==1)continue;int bt=-1,bc=1<<30;
    int bk=-1;u64 b1=0,b2=0;for(int ti:S[y]){int p,q;others(T[ti],y,p,q);
      auto oc=[&](int o){return lastU[o]>=0?0:t-pos[o]+(isS[o]||isT[o]?0:1000);}; // an operand that nothing later uses: its register stays taken longer, and if it is a spare it becomes one more instruction
      int c=oc(p);if(q!=p)c+=oc(q);int k=(max(pos[p],pos[q])+2)*1024+min(pos[p],pos[q])+2; // equal cost: the newest operands, so that the result depends on the order only
      const u64 v1=min(val[p],val[q]),v2=max(val[p],val[q]); // last: by value (two supports can differ in starting values only, which have no position)
      if(c<bc||(c==bc&&(k>bk||(k==bk&&(v1<b1||(v1==b1&&v2<b2)))))){bc=c;bt=ti;bk=k;b1=v1;b2=v2;}}
    chT[y]=bt;if(bt>=0){int p,q;others(T[bt],y,p,q);if(lastU[p]<0)lastU[p]=t;if(lastU[q]<0)lastU[q]=t;}}
  memset(dfb,0,sizeof(int)*(m+2));for(int s:stv)if(lastU[s]>=0){dfb[0]++;dfb[lastU[s]]--;}
  for(int t=0;t<m;t++){int u=ord[t];if(!liveF[u])continue;dfb[t]++;dfb[max(lastU[u],t+1)]--;}
  long cost=0;int cur=0;pk=0;hotN=0;for(int t=0;t<m;t++){cur+=dfb[t];if(!liveF[ord[t]])continue;if(cur>pk)pk=cur;int o=cur-SOFT;if(o>0){cost+=(long)o*o;if(hotN<64)hotP[hotN++]=t;}}return cost;}
typedef array<int,4> Ins; // op a b d
static bool opFor(u64 x,u64 vp,u64 vq,char&op,bool&sw){sw=false;
  if(vp+vq==x){op='+';return true;}if((u128)vp*vq==x){op='*';return true;}
  if(vp>vq&&vp-vq==x){op='-';return true;}if(vq>vp&&vq-vp==x){op='-';sw=true;return true;}
  if(vq&&vp%vq==0&&vp/vq==x){op='/';return true;}if(vp&&vq%vp==0&&vq/vp==x){op='/';sw=true;return true;}return false;}
static bool emit(vector<Ins>&prog){ // needs chT and lastU from regE; false if it does not fit REG registers
  prog.clear();static int reg[MV];vector<char> used(REG,0);vector<int> fr;
  for(int s:stv){reg[s]=sreg[s];if(lastU[s]>=0)used[sreg[s]]=1;}for(int i=REG-1;i>=0;i--)if(!used[i])fr.push_back(i);
  for(size_t t=0;t<ord.size();t++){int u=ord[t];if(!liveF[u])continue;int ra=0,rb=0;char op='/';
    if(chT[u]>=0){int p,q;others(T[chT[u]],u,p,q);bool sw;if(!opFor(val[u],val[p],val[q],op,sw))return false;if(sw)swap(p,q);ra=reg[p];rb=reg[q];
      if(lastU[p]==(int)t)fr.push_back(ra);if(q!=p&&lastU[q]==(int)t)fr.push_back(rb);}
    else if(val[u]!=1)return false; // value 1 = x/x from register 0, which always holds a defined value
    if(fr.empty())return false;int d=fr.back();fr.pop_back();reg[u]=d;if(lastU[u]<=(int)t)fr.push_back(d);prog.push_back({op,ra,rb,d});}
  return true;}
static vector<u64> S0,G0; // starting values as given (register i holds S0[i]), targets
static bool referee(const vector<Ins>&prog){ // the rules of elfsearch/core.py replay(), independent of the search structures
  vector<u64> r(REG,0);vector<char> def(REG,0);for(size_t i=0;i<S0.size();i++){r[i]=S0[i];def[i]=1;}
  vector<u64> seen(S0);
  for(auto&in:prog){int a=in[1],b=in[2],d=in[3];if(a<0||a>=REG||b<0||b>=REG||d<0||d>=REG||!def[a]||!def[b])return false;u64 x=r[a],y=r[b],v;
    if(in[0]=='+')v=x+y;else if(in[0]=='-'){if(x<=y)return false;v=x-y;}else if(in[0]=='*'){u128 p=(u128)x*y;if(p>L)return false;v=(u64)p;}
    else if(in[0]=='/'){if(y==0||x%y)return false;v=x/y;}else return false;
    if(v==0||v>L)return false;r[d]=v;def[d]=1;seen.push_back(v);}
  sort(seen.begin(),seen.end());for(u64 g:G0)if(!binary_search(seen.begin(),seen.end(),g))return false;return true;}

// ---- shrink: drop every droppable value, try to make the result fit, print it if it is a new shortest program, restore
static int best,bBest=1<<30;static double t0;static long nshr=0,nfit=0,nwall=0,trS=0,trN=0;static int trM=1<<30,shrMin=1<<30;
static bool relief(int&pk,long&E){ // order-only search for fewer registers
  for(int it=0;it<6000&&pk>REG;it++){int m=ord.size();int x=ord[rng(m)],p=pos[x];int q=rng(4)?p+(int)rng(25)-12:(int)rng(m);if(q<0)q=0;if(q>=m)q=m-1;if(q==p)continue;
    if(!moveValue(x,q)){moveValue(x,p);continue;}int pk2;long E2=regE(pk2);if(E2<=E||rng.u()<exp((E-E2)/1.0)){E=E2;pk=pk2;}else moveValue(x,p);}
  E=regE(pk);return pk<=REG;}
static u64 wallH[64];static int wallN=0;static long nwskip=0;
static void shrink(){
  static vector<pair<u64,int>> gone;gone.clear();static vector<int> keep;
  while(!R.empty()){int x=R[rng(R.size())];gone.push_back({val[x],pos[x]});removeValue(x,false);}
  int n=ord.size();nshr++;trS+=n;trN++;trM=min(trM,n);shrMin=min(shrMin,n);bool moved=false;
  if(n<min(best,bBest)){int pk;long E=regE(pk);
    if(pk>REG){u64 h=0;for(int s:ord)h^=hh(val[s]);bool seen=false;for(int i=0;i<64;i++)seen|=wallH[i]==h; // a set that did not fit is not searched again (review: 85 % of the time went there when sets kept hitting the limit)
      if(seen)nwskip++;else{keep=ord;moved=true;relief(pk,E);if(pk>REG){wallH[wallN++&63]=h;nwall++;}}}
    vector<Ins> prog;
    if(pk<=REG&&emit(prog)&&(int)prog.size()<=n&&referee(prog)){n=prog.size();bBest=n;nfit++;
      printf("P %s %d %d %.2f |",id.c_str(),n,pk,now()-t0);for(auto&in:prog)printf(" %c %d %d %d",(char)in[0],in[1],in[2],in[3]);printf("\n");
      printf("V %s %d",id.c_str(),n);for(int s:ord)if(liveF[s])printf(" %llu",(unsigned long long)val[s]);printf("\n");fflush(stdout);}}
  if(moved){ord=keep;reindex();}
  for(size_t i=gone.size();i-->0;){int s=addValue(gone[i].first,gone[i].second,false,false);if(!legal(s))abort();}}

// ---- rebuild move. The search for plans is the unordered engine's own code (pse_rb.inc); what is new here is that a plan is
// placed into the order (helpers and the value at the value's old place, everything else as before) and judged by exact registers.
static int na=0,act[MV];
static inline u64 dv(u64 w,double wd,u64 y,double iy){double q=wd*iy;if(__builtin_expect(q<1125899906842624.0,1)){u64 k=(u64)(int64_t)(q+0.5);return k*y==w?k:0;}return w%y?0:w/y;}
#include "pse_rb.inc"
static long nrb=0,nrbh=0,nrba=0,nrbE=0,nrbF=0,dK[16],dSave[16];static double curF=0,UP=.6,PW=2,TRG=2;
static int RP=200;static long nrep=0,nrepOk=0;
static void repair(long&E2,int&pk2,int c,long goal){ // order-only moves around the steps that overflow, after a rebuild was placed (review: 79 % of valid rebuilds on puzzle 0004 were refused after one placement)
  static int hp[64];int hn=hotN;memcpy(hp,hotP,sizeof(int)*hn);const int m=ord.size();
  for(int it=0;it<RP&&E2>goal;it++){int t=hn&&rng(4)?hp[rng(hn)]:c;int p=t+(int)rng(41)-20;if(p<0||p>=m)continue;int q=p+(int)rng(31)-15;if(q<0)q=0;if(q>=m)q=m-1;if(q==p)continue;int x=ord[p];
    if(!moveValue(x,q)){moveValue(x,p);continue;}int pk3;long E3=regE(pk3);if(E3<=E2){E2=E3;pk2=pk3;hn=hotN;memcpy(hp,hotP,sizeof(int)*hn);}else moveValue(x,p);}}
static bool placeNew(const u64*v,int m,int*sl){ // m new values at the end of the order, each derivable when it comes; false: none added
  int done=0;bool used[8]={};
  for(bool g=true;g&&done<m;){g=false;for(int q=0;q<m;q++)if(!used[q]){int s=addValue(v[q],ord.size(),false);if(legal(s)){used[q]=true;sl[done++]=s;g=true;}else removeValue(s);}}
  if(done<m){for(int i=done;i-->0;)removeValue(sl[i]);return false;}return true;}
static void reroute(long&E,int&pk){
  nrb++;const int m0=ord.size();if(m0<4)return;int X=-1;static int MAXD=getenv("PSE_MAXD")?atoi(getenv("PSE_MAXD")):25,K1=20;
  if(rng(2)){ // a target, chosen by the length of the chain that serves only it (estimated on the necessary-value links, nothing is changed)
    static int tl[MV],dec[MV];static double w[MV];static vector<int> st,tch;int nt=0;double tot=0;
    for(int y:ord)if(isT[y]){int c=0;st.clear();tch.clear();st.push_back(y);
        while(!st.empty()){int u=st.back();st.pop_back();for(int g=0;g<2;g++){int o=nec[u][g];if(o<0||isS[o]||isT[o])continue;if(!dec[o])tch.push_back(o);if(++dec[o]==needed[o]){c++;st.push_back(o);}}}
        for(int o:tch)dec[o]=0;tl[nt]=y;w[nt]=c<3?0:c*c*(c>=5&&best>=118?2.:1.);tot+=w[nt++];}
    if(tot>0){double r=rng.u()*tot;for(int i=0;i<nt;i++){r-=w[i];if(r<0){X=tl[i];break;}}}}
  if(X<0)for(int t=0;t<20&&X<0;t++){int v=ord[rng(m0)];if(val[v]==1)continue; // any value that not too many others depend on
      static bool D[MV];int d=0;D[v]=true;for(int i=pos[v]+1;i<m0&&d<=MAXD;i++){int y=ord[i];D[y]=false;if(val[y]==1)continue;bool all=true;for(int ti:S[y]){int p,q;others(T[ti],y,p,q);if(!((pos[p]>=pos[v]&&D[p])||(pos[q]>=pos[v]&&D[q]))){all=false;break;}}if(all){D[y]=true;d++;}}
      if(d<=MAXD)X=v;}
  if(X<0)return;const u64 x=val[X];const bool tX=isT[X];
  static vector<pair<u64,bool>> old,dep;old.clear();dep.clear();for(int s:ord)old.push_back({val[s],isT[s]});
  static bool spare[MV];for(int s:ord)spare[s]=rpos[s]>=0; // spare values stay: only the private chain of X is dropped
  struct Rm{u64 v;int p;};static vector<Rm> rm;rm.clear();
  pseudoX=X;recNec(X);
  for(;;){static vector<int> C;C.clear();for(int u:R)if(!spare[u]&&u!=X)C.push_back(u);if(C.empty())break;int u=C[rng(C.size())];rm.push_back({val[u],pos[u]});removeValue(u);if(rm.size()>16)break;}
  pseudoX=-1;recNec(X);
  int k=rm.size();const int k0=k;dK[min(k,15)]++;
  auto light=[&](){for(size_t i=rm.size();i-->0;)addValue(rm[i].v,rm[i].p,false);};
  if(k==1&&(int)rng(100)>=K1){light();return;}
  const double cf=curF>=.8?0:1-curF/.8;if(m0<MV-70&&cf>0&&rng.u()<UP*pow(cf,PW))k++; // the growth rule of the unordered engine
  if(k<1){light();return;}
  removeValue(X);for(size_t i=0;i<ord.size();){int y=ord[i];if(!legal(y)){dep.push_back({val[y],isT[y]});removeValue(y);}else i++;} // everything that needs X steps aside
  na=0;for(int s:stv)act[na++]=s;for(int s:ord)act[na++]=s;loadK();if(slAge>=16)buildSL();
  static vector<Hit> hits;hits.clear();auto in=[&](u64 v){return inP(v);};
  auto scan=[&](u64 z,Hit pre,size_t lim,bool cov=false){ // z = B op C with B,C pair results
    const size_t m=SL.size();if(!m)return;const u64 hz=hh(z);const double zd=(double)(int64_t)z;auto put=[&](u64 B,u64 C){if(B==z||B==x||C==x||C==z||!in(B)||!in(C)||hits.size()>=lim)return;Hit h=pre;h.v[h.n++]=B;h.v[h.n++]=C;hits.push_back(h);};
    const size_t e=slb(z);size_t st=rng(m);auto sums=[&](size_t a,size_t b){for(size_t i=a;i<b&&hits.size()<lim;i++){if(i<e){if(SL[i]*2>=z&&bh(hz-SLh[i])&&z>SL[i])put(SL[i],z-SL[i]);}else if(bh(SLh[i]-hz)&&SL[i]>z)put(SL[i],SL[i]-z);}};sums(st,m);sums(0,st);
    if(z>1){for(size_t i=slb(2);i<m&&SL[i]<=L/z&&hits.size()<lim;i++)if(bh(hz*SL[i]))put(SL[i]*z,SL[i]);
      if(!cov)for(size_t i=slb(2),q=slb((u64)sqrt(zd)+2);i<q&&hits.size()<lim;i++){double t=zd/(double)(int64_t)SL[i];if(fabs(t-(double)(int64_t)(t+0.5))<=t*1e-15&&z%SL[i]==0)put(SL[i],z/SL[i]);}}};
  static vector<u64> Y;Y.clear();for(int i=0;i<na;i++)rels(x,val[act[i]],[&](u64 z){if(z!=x)Y.push_back(z);});
  if(!Y.empty()){
    for(int r=0;r<4;r++)for(int t=0;t<50;t++){u64 z=Y[rng(Y.size())];if(in(z)&&look(z)<0){hits.push_back(Hit{{z},1});break;}}
    if(k>=2){if(k==2||rng(3)==0)scan(x,Hit{{},0},hits.size()+12,k>=3);size_t lim=hits.size()+12;twoStep(x,Y,hits,lim);}
    if(k>=2){static vector<Hit> nh;nh.clear();nearMiss(x,min(k,6),nh);for(size_t i=nh.size();i>1;i--)swap(nh[i-1],nh[rng(i)]);hits.insert(hits.end(),nh.begin(),nh.end());}
    if(k>=3&&(int)rng(100)<O_MS){static vector<Hit> mh;mh.clear();remSearch(x,min(k,6),mh);hits.insert(hits.end(),mh.begin(),mh.end());}
    if(k>=3&&rng(6)==0){u64 y=Y[rng(Y.size())];if(look(y)<0)scan(y,Hit{{y},1},hits.size()+6);}}
  if(!hits.empty())nrbh++;
  for(auto&h:hits){int m=0;for(int q=0;q<h.n;q++){bool dup=look(h.v[q])>=0;for(int z=0;z<m;z++)dup|=h.v[z]==h.v[q];if(!dup)h.v[m++]=h.v[q];}h.n=m;int o=0;for(int q=0;q<m;q++)for(auto&r:rm)if(r.v==h.v[q]){o++;break;}if(o==m&&m>=k0)h.n=99;} // 99 = the chain that was just dropped
  for(size_t i=hits.size();i>1;i--)swap(hits[i-1],hits[rng(i)]);stable_sort(hits.begin(),hits.end(),[](const Hit&a,const Hit&b){return a.n<b.n;});
  static vector<int> red,hint;red=ord;bool ok=false;
  for(size_t j=0;j<hits.size()&&j<10&&!ok;j++){Hit&H=hits[j];if(H.n>k)continue;bool self=false;for(int q=0;q<H.n;q++)self|=H.v[q]==x||H.v[q]>L||!H.v[q];if(self)continue;
    int sl[8];if(!placeNew(H.v,H.n,sl)){nrbF++;continue;}
    int sx=addValue(x,ord.size(),tX);bool bad=!legal(sx);
    if(!bad)for(auto&d:dep){int q=look(d.first);if(q>=0){if(d.second&&!isT[q]){isT[q]=true;touchR(q);}continue;}q=addValue(d.first,ord.size(),d.second);if(!legal(q)){bad=true;break;}}
    if(!bad){hint.clear();for(auto&o:old){if(o.first==x){for(int q=0;q<H.n;q++)hint.push_back(sl[q]);hint.push_back(sx);continue;}int s=look(o.first);if(s<0)continue;bool nw=false;for(int q=0;q<H.n;q++)nw|=sl[q]==s;if(!nw)hint.push_back(s);}
      if((int)hint.size()!=(int)ord.size()||!resort(hint))bad=true;}
    if(!bad){int pk2;long E2=regE(pk2);if(E2>E&&RP>0){nrep++;repair(E2,pk2,pos[sx],E);if(E2<=E)nrepOk++;}
      if(E2<=E||rng.u()<exp((E-E2)/TRG)){E=E2;pk=pk2;nrba++;dSave[min(k0,15)]+=m0-(int)ord.size();ok=true;break;}nrbE++;}else nrbF++;
    for(size_t i=dep.size();i-->0;){int q=look(dep[i].first);if(q>=0){bool h=false;for(int z=0;z<H.n;z++)h|=sl[z]==q;if(!h)removeValue(q);}}
    {int q=look(x);if(q>=0)removeValue(q);}
    for(int z=H.n;z-->0;){int q=look(H.v[z]);if(q>=0)removeValue(q);}
    for(auto&d:dep){int q=look(d.first);if(q>=0)removeValue(q);}
    if(ord.size()!=red.size())abort();ord=red;reindex();}
  if(!ok){ // nothing fitted: exactly the old state again
    for(auto&o:old)if(look(o.first)<0)addValue(o.first,ord.size(),o.second);
    if(ord.size()!=old.size())abort();for(size_t i=0;i<old.size();i++){int s=look(old[i].first);ord[i]=s;if(isT[s]!=old[i].second){isT[s]=old[i].second;}}
    reindex();for(int s:ord){mark(s);}flushDirty();for(int s:ord)touchR(s);E=regE(pk);}}
static void purge(long&E,int&pk){ // drop the spare values, so that a rebuild cannot use one unnoticed; each drop passes the register test like any other
  static vector<int> c;c=R;for(size_t i=c.size();i>1;i--)swap(c[i-1],c[rng(i)]);
  for(int x:c){if(!pres[x]||rpos[x]<0)continue;u64 w=val[x];int p=pos[x];removeValue(x,false);int pk2;long E2=regE(pk2);
    if(E2<=E||rng.u()<exp((E-E2)/TRG)){pairAdj(w,-1,-1);E=E2;pk=pk2;}else addValue(w,p,false,false);}}

static int audit(){ // fast structures against brute force: supports, droppable list, pair table. Returns the number of faults
  int badS=0,badR=0,badP=0;vector<int> all(stv);all.insert(all.end(),ord.begin(),ord.end());
  for(size_t i=0;i<ord.size();i++)if(pos[ord[i]]!=(int)i)badS++;
  for(int y:ord){int cnt=0;for(size_t i=0;i<all.size();i++)for(size_t j=i;j<all.size();j++){int p=all[i],q=all[j];if(p==y||q==y||pos[p]>=pos[y]||pos[q]>=pos[y])continue;bool hit=false;rels(val[p],val[q],[&](u64 z){hit|=z==val[y];});cnt+=hit;}
    if(cnt!=(int)S[y].size())badS++;if(!legal(y))badS++;}
  vector<int> bf;for(int x:ord){if(isT[x])continue;bool ok=true;for(int y:ord){if(y==x||val[y]==1)continue;bool any=false;for(int t:S[y]){int p,q;others(T[t],y,p,q);if(p!=x&&q!=x)any=true;}if(!any)ok=false;}if(ok)bf.push_back(x);}
  vector<int> r(R);sort(r.begin(),r.end());sort(bf.begin(),bf.end());badR=r!=bf;
  Pairs q;q.init();for(size_t i=0;i<all.size();i++)for(size_t j=i;j<all.size();j++)rels(val[all[i]],val[all[j]],[&](u64 z){q.inc(z);});
  badP=q.used!=pt.used||q.cand.size()!=pt.cand.size();for(auto&e:q.t)if(e.k&&pt.count(e.k)!=e.c)badP++;
  for(u64 g:G0)if(look(g)<0)badS++;
  return (badS?1:0)+(badR?2:0)+(badP?4:0);}
static void selftest(){
  int bad=audit();int pk;regE(pk);vector<Ins> prog;bool em=emit(prog),rf=em&&referee(prog);
  printf("TEST values %zu supports %s droppable %s (%zu) pairs %s | peak %d emit %d referee %d len %zu\n",ord.size(),bad&1?"BAD":"ok",bad&2?"BAD":"ok",R.size(),bad&4?"BAD":"ok",pk,(int)em,(int)rf,prog.size());}

int main(int c,char**v){
  if(c<6){fprintf(stderr,"usage: pse secs seed shi slo best < puzzle\n");return 2;}
  double secs=atof(v[1]);rng.s=hh(atoll(v[2])+1)|1;for(int i=0;i<9;i++)rng.n();double hi=atof(v[3]),lo=atof(v[4]);best=atoi(v[5]);
  double rb=c>6?atof(v[6]):0.8;NM=getenv("PSE_NM")?atoi(getenv("PSE_NM")):600;if(getenv("PSE_UP"))UP=atof(getenv("PSE_UP"));if(getenv("PSE_RP"))RP=atoi(getenv("PSE_RP"));double TR=getenv("PSE_TR")?atof(getenv("PSE_TR")):1.0,PM=getenv("PSE_PM")?atof(getenv("PSE_PM")):0.15;if(getenv("PSE_SOFT"))SOFT=atoi(getenv("PSE_SOFT"));
  char buf[64];int n;unsigned long long x;if(scanf("%63s %llu %d",buf,&x,&n)!=3)return 1;id=buf;L=x;vector<u64> V;
  for(;n--;){scanf("%llu",&x);S0.push_back(x);}scanf("%d",&n);for(;n--;){scanf("%llu",&x);G0.push_back(x);}scanf("%d",&n);for(;n--;){scanf("%llu",&x);V.push_back(x);}
  if(S0.size()+V.size()+G0.size()>(size_t)MV-90){printf("BAD %s too many values\n",id.c_str());return 1;}
  for(int i=MV-1;i>=0;i--)freeS.push_back(i);pt.init();memset(rpos,-1,sizeof rpos);
  for(size_t i=0;i<S0.size();i++)if(look(S0[i])<0){int s=addValue(S0[i],-1,false);sreg[s]=i;}
  auto isG=[&](u64 q){return find(G0.begin(),G0.end(),q)!=G0.end();};
  for(u64 g:G0)if(look(g)<0&&find(V.begin(),V.end(),g)==V.end())V.push_back(g);
  for(bool prog=true;prog;){prog=false;for(u64 q:V)if(look(q)<0){int s=addValue(q,ord.size(),isG(q));if(legal(s))prog=true;else removeValue(s);}}
  for(u64 q:V)if(look(q)<0){printf("BAD %s value %llu cannot be derived\n",id.c_str(),(unsigned long long)q);return 1;}
  int start=ord.size();t0=now();
  if(getenv("PSE_EMIT")){int pk;long E=regE(pk);if(pk>REG&&secs>0)relief(pk,E);vector<Ins> prog; // the given order as a program, if it fits
    if(pk<=REG&&emit(prog)&&referee(prog)){printf("P %s %zu %d %.2f |",id.c_str(),prog.size(),pk,now()-t0);for(auto&in:prog)printf(" %c %d %d %d",(char)in[0],in[1],in[2],in[3]);printf("\n");}
    else printf("F %s %d %d %.2f\n",id.c_str(),nLive,pk,now()-t0);return 0;}
  if(getenv("PSE_TEST")){selftest();for(int k=0;k<3;k++){for(int i=0;i<400;i++){ // random legal changes, then test again
        int m=ord.size();int r=rng(3);
        if(r==0&&!pt.cand.empty()){u64 w=pt.cand[rng(pt.cand.size())];if(w>L||look(w)>=0)continue;int s=addValue(w,rng(m+1),false);if(!legal(s))removeValue(s);}
        else if(r==1&&!R.empty())removeValue(R[rng(R.size())]);
        else if(m>1){int y=ord[rng(m)],p=pos[y],q=rng(m);if(!moveValue(y,q))moveValue(y,p);}}
      selftest();}
    {int pk;long E=regE(pk);curF=.2;for(int i=0;i<300;i++)reroute(E,pk);printf("rebuilds %ld with plans %ld accepted %ld refused by registers %ld failed %ld\n",nrb,nrbh,nrba,nrbE,nrbF);selftest();curF=.9;for(int i=0;i<300;i++)reroute(E,pk);selftest();}
    shrink();selftest();return 0;}
  TRG=TR;int pk;long E=regE(pk);double s=hi,trb=0;long ev=0,nadd=0,nrem=0,nmov=0,nrej=0,nskip=0;int trk=0;const long CHK=getenv("PSE_CHECK")?atol(getenv("PSE_CHECK")):0;long nchk=0,chkBad=0;
  auto chk=[&](){nchk++;int pk9;if(audit()||regE(pk9)!=E||pk9!=pk)chkBad++;}; // PSE_CHECK=N: every N events and after every rebuild batch, everything is recomputed by brute force
  auto record=[&](){if((int)ord.size()-(int)R.size()<min(best,bBest)){shrink();E=regE(pk);}};record();int NL=nLive; // NL: instructions of the program of the current state // the starting order may already be shorter than the record it is compared with
  for(;;ev++){
    if((ev&63)==0){double f=(now()-t0)/secs;if(f>=1)break;curF=f;s=f<.9?hi*pow(lo/hi,f/.9):lo*pow(.03/lo,(f-.9)*10);
      if(f*20>=trk+1){{int n0=(int)ord.size()-(int)R.size();printf("TR s %.3f n %zu R %zu shr %.1f min %d pk %d E %ld wall %ld fit %ld live %d\n",s,ord.size(),R.size(),trN?(double)trS/trN:(double)n0,trN?trM:n0,pk,E,nwall,nfit,nLive);}fflush(stdout);trS=trN=0;trM=1<<30;trk++;}
      while(rb>0&&trb<rb*(now()-t0)&&now()-t0<secs){double a=now();if(f>=.8)purge(E,pk);for(int q=0;q<4;q++){long a0=nrba;reroute(E,pk);if(nrba!=a0)record();if(CHK)chk();}trb+=now()-a;NL=1<<30;}}
    int m=ord.size();if(CHK&&ev%CHK==0)chk();
    if(((ev&1023)==0&&!R.empty())||((m-(int)R.size()<min(best,bBest)||NL<min(best,bBest))&&(ev&31)==0)){shrink();E=regE(pk);NL=nLive;}
    double u=rng.u();
    if(u<PM){ // move one value in the order
      if(m<2)continue;int y=ord[rng(m)],p=pos[y];int q=rng(3)?p+(int)rng(17)-8:(int)rng(m);if(q<0)q=0;if(q>=m)q=m-1;if(q==p)continue;
      if(!moveValue(y,q)){moveValue(y,p);continue;}int pk2;long E2=regE(pk2);
      if(E2<=E||rng.u()<exp((E-E2)/TR)){E=E2;pk=pk2;NL=nLive;nmov++;}else{moveValue(y,p);nrej++;}}
    else if(rng.u()*(s+R.size())<s){ // add a value that has at least two relations with the set
      if(m>=MV-40||pt.cand.empty())continue;u64 w=pt.cand[rng(pt.cand.size())];if(w>L||look(w)>=0)continue;
      int e=1<<30;if(w==1)e=0;else{for(int y:stv)rels(w,val[y],[&](u64 z){int sz=look(z);if(sz>=0)e=min(e,max(pos[y],pos[sz])+1);});
        for(int y:ord)rels(w,val[y],[&](u64 z){int sz=look(z);if(sz>=0)e=min(e,max(pos[y],pos[sz])+1);});}
      if(e>m)continue;double r=rng.u();int q=e+(int)((m-e+1)*r*r);if(q>m)q=m;
      int sl=addValue(w,q,false,false);if(!legal(sl)){removeValue(sl,false);continue;}int pk2;long E2=regE(pk2); // a trial without the pair table: that part is 95 % of the cost and only an accepted change needs it
      if(E2<=E||rng.u()<exp((E-E2)/TR)){
        if(rpos[sl]>=0&&E2>=E&&rng.u()*(s+R.size())<1-PM){removeValue(sl,false);nskip++;continue;} // the next event would drop it again with this probability: same chain, no work
        pairAdj(w,sl,1);E=E2;pk=pk2;NL=nLive;nadd++;}
      else{removeValue(sl,false);nrej++;}}
    else{ // drop a droppable value
      if(R.empty())continue;int xs=R[rng(R.size())];u64 w=val[xs];int p=pos[xs];removeValue(xs,false);int pk2;long E2=regE(pk2);
      if(E2<=E||rng.u()<exp((E-E2)/TR)){pairAdj(w,-1,-1);E=E2;pk=pk2;NL=nLive;nrem++;}else{int sl=addValue(w,p,false,false);if(!legal(sl))abort();nrej++;}}}
  shrink();
  printf("E %s start %d end %zu best %d found %d | shr %ld min %d fit %ld wall %ld ev %ld add %ld rem %ld mov %ld rej %ld cand %zu | rb %ld hit %ld acc %ld regrej %ld fail %ld repair %ld/%ld skip %ld wallskip %ld\n",id.c_str(),start,ord.size(),best,bBest<(1<<30)?bBest:-1,nshr,shrMin,nfit,nwall,ev,nadd,nrem,nmov,nrej,pt.cand.size(),nrb,nrbh,nrba,nrbE,nrbF,nrepOk,nrep,nskip,nwskip);
  if(CHK)printf("CHECK %ld audits, %ld with a fault\n",nchk,chkBad);
  if(getenv("PSE_DG")){printf("DG chain length: calls/steps saved");for(int i=0;i<16;i++)printf(" %d:%ld/%ld",i,dK[i],dSave[i]);printf("\n");}
  return 0;}
