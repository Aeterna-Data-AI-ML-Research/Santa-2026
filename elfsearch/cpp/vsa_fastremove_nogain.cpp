// vsa: value-set annealer (own engine, C++ successor of elfsearch/search.py).
// State = set V of computed values. Triples a+b=c, a*b=c inside V; any two members give the third.
// N[v] = values without which v cannot be derived (greatest fixpoint over bitsets) -> exact set of droppable values.
// Moves: add a value with >=2 relations to V at rate s, drop a droppable value at rate 1 each, reroute one value via 2 new ones.
// stdin: id limit nstart starts.. ntarget targets.. nvals vals(in order)  | argv: secs seed shi slo rbfrac best
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <ctime>
#include <vector>
#include <algorithm>
#include <string>
using namespace std;
typedef uint64_t u64; typedef unsigned __int128 u128;
static double now(){timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
struct Rng{u64 s;u64 n(){s^=s<<13;s^=s>>7;s^=s<<17;return s;}uint32_t operator()(uint32_t k){return (uint32_t)(((u128)n()*k)>>64);}double u(){return (n()>>11)*0x1p-53;}}rng;
#ifndef WW
#define WW 5
#endif
static const int W=WW,MV=W*64;
struct BS{u64 w[W];};
static u64 L;
static inline u64 hh(u64 v){return v*0x9E3779B97F4A7C15ULL;}
struct Pairs{ // value -> number of pair relations with V; only live keys are stored
  struct E{u64 k;int c,p;};int bits=15;vector<E> t;vector<u64> cand;size_t used=0;
  void init(){t.assign(1u<<bits,E{0,0,-1});cand.clear();used=0;}
  inline size_t find(u64 v)const{size_t i=hh(v)>>(64-bits),m=(1u<<bits)-1;while(t[i].k&&t[i].k!=v)i=(i+1)&m;return i;}
  inline int count(u64 v)const{return t[find(v)].c;}
  void inc(u64 v){E&e=t[find(v)];if(!e.k){e.k=v;used++;}if(++e.c==2){e.p=cand.size();cand.push_back(v);}}
  void dec(u64 v){size_t i=find(v);E&e=t[i];if(--e.c==1){int p=e.p;u64 l=cand.back();cand.pop_back();if(l!=v){cand[p]=l;t[find(l)].p=p;}e.p=-1;}
    else if(e.c==0){used--;size_t m=(1u<<bits)-1,j=i;for(;;){j=(j+1)&m;if(!t[j].k)break;size_t h=hh(t[j].k)>>(64-bits);if(((j-h)&m)>=((j-i)&m)){t[i]=t[j];i=j;}}t[i]=E{0,0,-1};}}
  void grow(){vector<E> o;o.swap(t);bits++;t.assign(1u<<bits,E{0,0,-1});for(auto&e:o)if(e.k)t[find(e.k)]=e;}
}pt;
struct Tri{short a,b,c;bool alive;int pa,pb,pc;}; // a op b = c
static vector<Tri> T;static vector<int> freeT;static vector<int> inc_[MV];struct PQ{short p,q;};static PQ pq[MV][2048];static int npq[MV]; // pq mirrors inc_: the two values that give v in each triple
static u64 val[MV];static bool alive_[MV],isS[MV],isT[MV];static vector<int> freeS;static int act[MV],apos[MV],na=0;static int oneS=-1,nst=0;
static u64 vk[4096];static short vv[4096];
static inline int look(u64 v){size_t i=hh(v)>>52;while(vk[i]){if(vk[i]==v)return vv[i];i=(i+1)&4095;}return -1;}
static void vput(u64 v,int s){size_t i=hh(v)>>52;while(vk[i])i=(i+1)&4095;vk[i]=v;vv[i]=s;}
static void vdel(u64 v){size_t i=hh(v)>>52;while(vk[i]!=v)i=(i+1)&4095;size_t j=i;for(;;){j=(j+1)&4095;if(!vk[j])break;size_t h=hh(vk[j])>>52;if(((j-h)&4095)>=((j-i)&4095)){vk[i]=vk[j];vv[i]=vv[j];i=j;}}vk[i]=0;}
template<class F>static inline void rels(u64 w,u64 y,F f){ // all z with a relation {w,y,z}
  if(w+y<=L)f(w+y); if(w>y)f(w-y); else if(y>w)f(y-w);
  if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L)f((u64)p); if(w>y){if(w%y==0)f(w/y);}else if(y>w){if(y%w==0)f(y/w);}}
}
static inline void pushT(int v,int t,int p,int q){int k=inc_[v].size();if(k>=2048)abort();pq[v][k]={(short)p,(short)q};inc_[v].push_back(t);}
static void addTri(int a,int b,int c){int t;if(freeT.empty()){t=T.size();T.push_back({});}else{t=freeT.back();freeT.pop_back();}
  Tri&r=T[t];r.a=a;r.b=b;r.c=c;r.alive=true;r.pa=inc_[a].size();if(b!=a){pushT(a,t,c,b);r.pb=inc_[b].size();pushT(b,t,c,a);}else{pushT(a,t,a,a);r.pb=-1;}r.pc=inc_[c].size();pushT(c,t,a,b);}
static inline void unl(int v,int p,int t){int l=inc_[v].back();inc_[v][p]=l;pq[v][p]=pq[v][inc_[v].size()-1];inc_[v].pop_back();if(l!=t){Tri&q=T[l];if(q.a==v)q.pa=p;else if(q.b==v)q.pb=p;else q.pc=p;}}
static void delTri(int t){Tri r=T[t];unl(r.a,r.pa,t);if(r.b!=r.a)unl(r.b,T[t].pb,t);unl(r.c,T[t].pc,t);T[t].alive=false;freeT.push_back(t);}
static bool tab[MV];static vector<pair<int,long>> pend;static long evc=0;static int AGE=0;static bool noTab=false;
static void flush1(int s){tab[s]=true;u64 w=val[s];for(int i=0;i<na;i++)if(tab[act[i]])rels(w,val[act[i]],[&](u64 z){pt.inc(z);});if(pt.used*2>pt.t.size())pt.grow();}
static void flushOld(long upto){size_t j=0;for(size_t i=0;i<pend.size();i++){if(pend[i].second<=upto)flush1(pend[i].first);else pend[j++]=pend[i];}pend.resize(j);}
static int addV(u64 w,bool st=false,bool tg=false){
  if(look(w)>=0){fprintf(stderr,"DUP\n");abort();}
  int s=freeS.back();freeS.pop_back();val[s]=w;alive_[s]=true;isS[s]=st;isT[s]=tg;apos[s]=na;act[na++]=s;vput(w,s);if(st)nst++;if(w==1)oneS=s;
  for(int i=0;i<na;i++){int q=act[i];u64 y=val[q];int c;
    if(w+y<=L&&(c=look(w+y))>=0)addTri(s,q,c);
    if(w>y&&y>=w-y&&(c=look(w-y))>=0)addTri(q,c,s);
    if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L&&(c=look((u64)p))>=0)addTri(s,q,c);
      if(w>y&&w%y==0){u64 z=w/y;if(y>=z&&(c=look(z))>=0)addTri(q,c,s);}}}
  tab[s]=false;if(!noTab)pend.push_back({s,evc});return s;}
static void remV(int s){u64 w=val[s];while(!inc_[s].empty())delTri(inc_[s].back());
  if(!noTab){if(tab[s]){for(int i=0;i<na;i++)if(tab[act[i]])rels(w,val[act[i]],[&](u64 z){pt.dec(z);});}
    else for(size_t i=pend.size();i-->0;)if(pend[i].first==s){pend.erase(pend.begin()+i);break;}
    tab[s]=false;}
  int p=apos[s];na--;if(p!=na){act[p]=act[na];apos[act[p]]=p;}if(isS[s])nst--;if(oneS==s)oneS=-1;alive_[s]=false;vdel(w);freeS.push_back(s);}
static int ord[MV],no;static bool got[MV];static BS N[MV];
static int closure(int pseudo=-1){ // order of derivation; returns number derived
  memset(got,0,sizeof got);no=0;auto g=[&](int s){got[s]=true;ord[no++]=s;};
  for(int i=0;i<na;i++)if(isS[act[i]]||act[i]==pseudo||act[i]==oneS)g(act[i]);
  for(int h=0;h<no;h++){int v=ord[h];for(int t:inc_[v]){const Tri&r=T[t];bool A=got[r.a],B=got[r.b],C=got[r.c];
    if(!C){if(A&&B)g(r.c);}else if(r.a!=r.b){if(A&&!B)g(r.b);else if(B&&!A)g(r.a);}}}
  return no;}
static vector<int> R;
static void removable(int pseudo=-1){ // fills R with droppable non-target values
  closure(pseudo);BS full;memset(&full,255,sizeof full);BS z;memset(&z,0,sizeof z);
  for(int i=0;i<no;i++){int v=ord[i];N[v]=(isS[v]||v==pseudo)?z:full;if(v==oneS&&!isS[v]&&v!=pseudo){N[v]=z;N[v].w[v>>6]|=1ull<<(v&63);}}
  bool ch=true;while(ch){ch=false;for(int i=0;i<no;i++){int v=ord[i];if(isS[v]||v==pseudo||v==oneS)continue;BS acc=N[v];BS old=acc;
    for(int t:inc_[v]){const Tri&r=T[t];int p,q;if(r.c==v){p=r.a;q=r.b;}else if(r.a==r.b)continue;else if(r.a==v){p=r.c;q=r.b;}else{p=r.c;q=r.a;}
      for(int k=0;k<W;k++)acc.w[k]&=N[p].w[k]|N[q].w[k];}
    acc.w[v>>6]|=1ull<<(v&63);for(int k=0;k<W;k++)if(acc.w[k]!=old.w[k]){ch=true;break;}N[v]=acc;}}
  BS u=z;for(int i=0;i<no;i++){int v=ord[i];u64 sv=1ull<<(v&63);BS x=N[v];x.w[v>>6]&=~sv;for(int k=0;k<W;k++)u.w[k]|=x.w[k];}
  R.clear();for(int i=0;i<no;i++){int v=ord[i];if(isS[v]||isT[v]||v==pseudo)continue;if(!(u.w[v>>6]>>(v&63)&1))R.push_back(v);}}
static short po[MV];static int npo=0,fcalls=0;
static void removableFast(){ // same result as removable(), reusing the derivation order of earlier calls
  if((fcalls++&63)==0){removable();npo=0;for(int i=0;i<no;i++)po[npo++]=ord[i];return;}
  static int seen[MV],st=0;st++;int k=0;for(int i=0;i<npo;i++){int v=po[i];if(alive_[v]&&seen[v]!=st){seen[v]=st;po[k++]=v;}}for(int i=0;i<na;i++)if(seen[act[i]]!=st)po[k++]=act[i];npo=k;
  BS z;memset(&z,0,sizeof z);for(int i=0;i<npo;i++){int v=po[i];if(isS[v])N[v]=z;else if(v==oneS){N[v]=z;N[v].w[v>>6]|=1ull<<(v&63);}else memset(&N[v],255,sizeof(BS));}
  bool ch=true;while(ch){ch=false;for(int i=0;i<npo;i++){int v=po[i];if(isS[v]||v==oneS)continue;BS acc=N[v];const PQ*e=pq[v];int m=inc_[v].size();
    for(int j=0;j<m;j++){const u64*x=N[e[j].p].w,*y=N[e[j].q].w;for(int k=0;k<W;k++)acc.w[k]&=x[k]|y[k];}
    acc.w[v>>6]|=1ull<<(v&63);u64 d=0;for(int k=0;k<W;k++)d|=acc.w[k]^N[v].w[k];if(d){ch=true;N[v]=acc;}}}
  BS u=z;for(int i=0;i<npo;i++){int v=po[i];u64 sv=1ull<<(v&63);for(int k=0;k<W;k++)u.w[k]|=k==(v>>6)?N[v].w[k]&~sv:N[v].w[k];}
  R.clear();for(int i=0;i<npo;i++){int v=po[i];if(!isS[v]&&!isT[v]&&!(u.w[v>>6]>>(v&63)&1))R.push_back(v);}}
struct VT{int a,b,c;};static VT vt[4*MV];static BS NWs;
static bool useless(u64 w){ // true iff adding w leaves every other value's necessary set (and so the droppable set) unchanged
  if(w==1)return false;int nt=0;BS nw;memset(&nw,255,sizeof nw);bool der=false;auto cut=[&](int p,int q){der=true;for(int k=0;k<W;k++)nw.w[k]&=N[p].w[k]|N[q].w[k];};
  for(int i=0;i<na;i++){int q=act[i],c;u64 y=val[q];
    if(w+y<=L&&(c=look(w+y))>=0){vt[nt++]={-1,q,c};cut(q,c);}
    if(w>y&&y>=w-y&&(c=look(w-y))>=0){vt[nt++]={q,c,-1};cut(q,c);}
    if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L&&(c=look((u64)p))>=0){vt[nt++]={-1,q,c};cut(q,c);}
      if(w>y&&w%y==0){u64 z=w/y;if(y>=z&&(c=look(z))>=0){vt[nt++]={q,c,-1};cut(q,c);}}}}
  int c;static BS zz;if(2*w<=L&&(c=look(2*w))>=0)vt[nt++]={-1,-1,c};if(w>1&&(u128)w*w<=L&&(c=look(w*w))>=0)vt[nt++]={-1,-1,c};
  if(!der)return false;
  auto same=[&](int v,int o){if(isS[v]||v==oneS)return true;const u64*n=N[v].w;for(int k=0;k<W;k++){u64 x=n[k]&~(nw.w[k]|(o>=0?N[o].w[k]:0));if(k==(v>>6))x&=~(1ull<<(v&63));if(x)return false;}return true;};
  for(int i=0;i<nt;i++){auto&t=vt[i];if(t.a<0){if(!same(t.c,t.b))return false;if(t.b>=0&&!same(t.b,t.c))return false;}
    else if(t.a!=t.b){if(!same(t.a,t.b)||!same(t.b,t.a))return false;}}
  return true;}
static BS bufA[MV],bufB[MV];static BS*N0=bufA,*NV=bufB;static vector<int> R0,RV;static int lastS=-1; // snapshot valid while the newest value is still the last change
struct V3{int a,b,c;};static V3 vx[4*MV];static int nvx;
static void collectR(int s){ // R from N, s = virtual slot or -1
  BS u;memset(&u,0,sizeof u);auto go=[&](int v){u64 sv=1ull<<(v&63);for(int k=0;k<W;k++)u.w[k]|=k==(v>>6)?N[v].w[k]&~sv:N[v].w[k];};
  for(int i=0;i<na;i++)go(act[i]);if(s>=0&&!alive_[s])go(s);
  R.clear();for(int i=0;i<na;i++){int v=act[i];if(!isS[v]&&!isT[v]&&!(u.w[v>>6]>>(v&63)&1))R.push_back(v);}
  if(s>=0&&!alive_[s])R.push_back(s);}
static int virtualAdd(u64 w){ // updates N,R as if w was added; returns its slot. Undo with N0,R0
  int s=freeS.back();memcpy(NV,N,sizeof N);RV=R;nvx=0;bool one=w==1;
  for(int i=0;i<na;i++){int q=act[i],c;u64 y=val[q];
    if(w+y<=L&&(c=look(w+y))>=0)vx[nvx++]={s,q,c};
    if(w>y&&y>=w-y&&(c=look(w-y))>=0)vx[nvx++]={q,c,s};
    if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L&&(c=look((u64)p))>=0)vx[nvx++]={s,q,c};
      if(w>y&&w%y==0){u64 z=w/y;if(y>=z&&(c=look(z))>=0)vx[nvx++]={q,c,s};}}}
  int c;if(2*w<=L&&(c=look(2*w))>=0)vx[nvx++]={s,s,c};if(w>1&&(u128)w*w<=L&&(c=look(w*w))>=0)vx[nvx++]={s,s,c};
  memset(&N[s],one?0:255,sizeof(BS));N[s].w[s>>6]|=1ull<<(s&63);
  static int q[1<<16];int qh=0,qt=0;static bool inq[MV];
  auto cut=[&](int m,int p,int o){if(isS[m]&&m!=s)return;if(m==oneS||(m==s&&one))return;BS&n=N[m];u64 ch=0;for(int k=0;k<W;k++){u64 x=N[p].w[k]|N[o].w[k];if(k==(m>>6))x|=1ull<<(m&63);u64 y=n.w[k]&x;ch|=y^n.w[k];n.w[k]=y;}
    if(ch&&!inq[m]){inq[m]=true;q[qt++&65535]=m;}};
  auto tri=[&](int a,int b,int c){cut(c,a,b);if(a!=b){cut(a,c,b);cut(b,c,a);}};
  for(int i=0;i<nvx;i++)if(vx[i].c==s)cut(s,vx[i].a,vx[i].b);
  for(int i=0;i<nvx;i++)if(vx[i].c!=s&&vx[i].a!=vx[i].b)cut(s,vx[i].b,vx[i].c);
  inq[s]=true;q[qt++]=s;
  while(qh!=qt){int v=q[qh++&65535];inq[v]=false;if(v!=s)for(int t:inc_[v])tri(T[t].a,T[t].b,T[t].c);
    for(int i=0;i<nvx;i++){V3&x=vx[i];if(v==s||x.a==v||x.b==v||x.c==v)tri(x.a,x.b,x.c);}}
  alive_[s]=false;isS[s]=isT[s]=false;collectR(s);return s;}
static inline void undoVirtual(){memcpy(N,NV,sizeof N);R=RV;}
static string id;static int best;static int emitted=0;static long nskip=0,nadd=0,nrem=0,nrb=0,nrbk=0,nrbh=0,nrba=0;
static double curS=0,curF=0;static int refc=0,ecnt=0;static double lastE=0;
static void check(){int c=na-nst;if(c>best||c>=refc)return;if(c==best){if(ecnt>=25||now()-lastE<0.3)return;}else ecnt=0;best=c;ecnt++;lastE=now();
  printf("W %s %d at s %.2f frac %.3f\n",id.c_str(),c,curS,curF);closure();printf("V %s %d",id.c_str(),c);for(int i=0;i<no;i++)if(!isS[ord[i]])printf(" %llu",(unsigned long long)val[ord[i]]);printf("\n");fflush(stdout);}
static long nshr=0;static double trS=0;static long trN=0;static int trM=1<<30;static int shrMin=1<<30;
static void shrink(){ // drop everything droppable on the current state in random order, record, then restore exactly
  static BS NS[MV];static bool tb[MV];memcpy(tb,tab,sizeof tab);noTab=true;memcpy(NS,N,sizeof N);vector<int> RS=R;vector<u64> gone;nshr++;
  while(!R.empty()){int u=R[rng(R.size())];gone.push_back(val[u]);remV(u);removableFast();}
  shrMin=min(shrMin,na-nst);trS+=na-nst;trN++;trM=min(trM,na-nst);check();
  for(size_t i=gone.size();i-->0;)addV(gone[i]);memcpy(N,NS,sizeof N);R=RS;memcpy(tab,tb,sizeof tab);noTab=false;} // slots are reused last-in first-out, so N and R stay valid
struct Hit{u64 v[4];int n;};static long hk[5];
static void reroute(){ // rebuild one value from the others with at most min(k,4) new values, k = values that only served it
  nrb++;int X=-1;for(int k=0;k<20;k++){int v=act[rng(na)];if(isS[v]||v==oneS)continue;int d=0;for(int i=0;i<na;i++)if(act[i]!=v&&(N[act[i]].w[v>>6]>>(v&63)&1))d++;if(d<=8){X=v;break;}}
  if(X<0)return;flushOld(1l<<60);u64 x=val[X];vector<pair<u64,bool>> rm;
  for(;;){removable(X);if(R.empty())break;int u=R[rng(R.size())];rm.push_back({val[u],isT[u]});remV(u);if(rm.size()>12)break;}
  int k=rm.size();bool tX=isT[X];static vector<Hit> hits;hits.clear();
  if(k>=1){remV(X);
    auto in=[&](u64 v){return v&&v<=L&&pt.count(v)>0;};
    auto scan=[&](u64 z,Hit pre,size_t lim){ // z = B op C with B,C pair results
      size_t m=pt.t.size(),st=rng(m);for(size_t q=0;q<m&&hits.size()<lim;q++){size_t i=(st+q)&(m-1);u64 B=pt.t[i].k;if(!B||B==z||B==x)continue;u64 C=0;
        auto put=[&](u64 C){Hit h=pre;h.v[h.n++]=B;h.v[h.n++]=C;hits.push_back(h);};
        if(z>B){if(z-B<=B&&in(z-B))put(z-B);if(B>1&&z%B==0&&z/B<=B&&in(z/B))put(z/B);}else{if(in(B-z))put(B-z);if(z>1&&B%z==0&&in(B/z))put(B/z);}}};
    auto near=[&](u64 z,Hit pre,int take,size_t lim){ // z = p +- r, r small, r = a op C: 3 new values
      static vector<pair<u64,u64>> nb;nb.clear();u64 cut=~0ull;
      for(auto&e:pt.t)if(e.k&&e.k!=x&&e.k!=z){u64 r=e.k>z?e.k-z:z-e.k;if(r<cut){nb.push_back({r,e.k});if((int)nb.size()>=take*4){nth_element(nb.begin(),nb.begin()+take,nb.end());nb.resize(take);cut=0;for(auto&q:nb)cut=max(cut,q.first);}}}
      for(size_t i=nb.size();i>1;i--)swap(nb[i-1],nb[rng(i)]);
      for(auto&q:nb){if(hits.size()>=lim)break;u64 r=q.first;if(look(r)>=0){Hit h=pre;h.v[h.n++]=q.second;hits.push_back(h);continue;}
        for(int i=0;i<na;i++)rels(r,val[act[i]],[&](u64 c){if(c!=x&&in(c)&&hits.size()<lim){Hit h=pre;h.v[h.n++]=q.second;h.v[h.n++]=r;if(look(c)<0)h.v[h.n++]=c;hits.push_back(h);}});}};
    static vector<u64> Y;Y.clear();for(int i=0;i<na;i++)rels(x,val[act[i]],[&](u64 z){if(z!=x)Y.push_back(z);});
    for(int r=0;r<4;r++){for(int t=0;t<50;t++){u64 z=Y[rng(Y.size())];if(in(z)&&look(z)<0){hits.push_back(Hit{{z},1});break;}}}
    if(k>=2){scan(x,Hit{{},0},hits.size()+12);size_t lim=hits.size()+12;
      for(int r=0;r<(int)Y.size()/4&&hits.size()<lim;r++){u64 y=Y[rng(Y.size())];if(look(y)>=0)continue;for(int i=0;i<na;i++)rels(y,val[act[i]],[&](u64 z){if(z!=x&&in(z))hits.push_back(Hit{{z,y},2});});}}
    if(k>=3)near(x,Hit{{},0},100,hits.size()+12);
    if(k>=3&&rng(2)){u64 y=Y[rng(Y.size())];if(look(y)<0)scan(y,Hit{{y},1},hits.size()+6);}
    if(k>=4){u64 y=~0ull;for(int t=0;t<3;t++)y=min(y,Y[rng(Y.size())]);if(look(y)<0)near(y,Hit{{y},1},50,hits.size()+8);}
    if(!hits.empty())nrbh++;
    for(size_t i=hits.size();i>1;i--)swap(hits[i-1],hits[rng(i)]);if(rng(2))stable_sort(hits.begin(),hits.end(),[](const Hit&a,const Hit&b){return a.n<b.n;});
    for(size_t j=0;j<hits.size()&&j<10;j++){Hit&H=hits[j];if(H.n>k)continue;bool self=false;for(int q=0;q<H.n;q++)self|=H.v[q]==x||H.v[q]>L||!H.v[q];if(self)continue;int a[4],m=0;for(int q=0;q<H.n;q++)if(look(H.v[q])<0)a[m++]=addV(H.v[q]);int sx=addV(x,false,tX);
      if(closure()==na){nrba++;hk[m]++;removable();check();return;}
      remV(sx);for(int q=0;q<m;q++)remV(a[q]);}
    addV(x,false,tX);}
  for(auto&r:rm)addV(r.first,false,r.second);removable();}
static void selftest(){ // compares fast structures with brute force
  removable();vector<u64> r0;for(int u:R)r0.push_back(val[u]);sort(r0.begin(),r0.end());vector<u64> bf;vector<int> a(act,act+na);
  for(int u:a){if(isS[u]||isT[u])continue;u64 w=val[u];remV(u);if(closure()==na)bf.push_back(w);addV(w);}
  sort(bf.begin(),bf.end());removable();int bad=r0!=bf,un=0,ub=0;
  vector<u64> c(pt.cand);for(int q=0;q<300&&!c.empty();q++){u64 w=c[rng(c.size())];if(w>L||look(w)>=0)continue;removable();vector<u64> x;for(int u:R)x.push_back(val[u]);bool ul=useless(w);int s=addV(w);removable();vector<u64> y;for(int u:R)if(u!=s)y.push_back(val[u]);sort(x.begin(),x.end());sort(y.begin(),y.end());if(ul){un++;if(x!=y)ub++;}remV(s);removable();}
  int cnt=0;for(int i=0;i<na;i++)for(int j=i;j<na;j++)rels(val[act[i]],val[act[j]],[&](u64){cnt++;});long t2=0;for(auto&e:pt.t)t2+=e.c;
  printf("TEST removable %s | useless %d wrong %d | pairs %d %ld\n",bad?"BAD":"ok",un,ub,cnt,t2);}
int main(int c,char**v){double secs=atof(v[1]);rng.s=hh(atoll(v[2])+1)|1;for(int i=0;i<9;i++)rng.n();double hi=atof(v[3]),lo=atof(v[4]),rb=atof(v[5]);best=refc=atoi(v[6]);if(c>7)AGE=atoi(v[7]);
  char buf[64];int n;unsigned long long x;if(scanf("%63s %llu %d",buf,&x,&n)!=3)return 1;id=buf;L=x;vector<u64>S,G,V;for(;n--;){scanf("%llu",&x);S.push_back(x);}scanf("%d",&n);for(;n--;){scanf("%llu",&x);G.push_back(x);}scanf("%d",&n);for(;n--;){scanf("%llu",&x);V.push_back(x);}
  vector<u64> PL;double px=c>8?atof(v[8]):0;if(px>0&&scanf("%d",&n)==1)for(;n--;){scanf("%llu",&x);if(x&&x<=L)PL.push_back(x);}long nx=0; // values of other good programs, offered with probability px
  for(int i=MV-1;i>=0;i--)freeS.push_back(i);pt.init();
  for(u64 s:S)if(look(s)<0)addV(s,true);for(u64 q:V)if(look(q)<0)addV(q,false,find(G.begin(),G.end(),q)!=G.end());
  if(closure()!=na){printf("BAD %s\n",id.c_str());return 1;}int start=na-nst;flushOld(1l<<60);removable();check();
  if(getenv("VSA_TEST")){for(int i=0;i<12;i++){u64 w=pt.cand[rng(pt.cand.size())];if(w<=L&&look(w)<0)addV(w);}selftest();return 0;}double t0=now(),s=hi,trb=0,tl=t0;long ev=0,nt=0,bad1=0,bad2=0;long nf=0,bad3=0;bool trc=getenv("VSA_TR")!=0;int trk=0;bool tst=getenv("VSA_INC")!=0;
  flushOld(1l<<60);for(;;ev++){evc=ev;if(!pend.empty()&&pend[0].second<=ev-AGE)flushOld(ev-AGE);if((s<2||trc)&&R.size()&&((ev&511)==0||(na-nst-(int)R.size()<best&&(ev&15)==0))){shrink();lastS=-1;}if((ev&63)==0){double t=now();double f=(t-t0)/secs;if(f>=1)break;curS=s;curF=f;if(trc&&f*20>=trk+1){printf("TR s %.3f n %d R %zu shr %.1f min %d\n",s,na-nst,R.size(),trS/max(1l,trN),trM);trS=trN=0;trM=1<<30;trk++;}s=f<.9?hi*pow(lo/hi,f/.9):lo*pow(.03/lo,(f-.9)*10);tl=t;
      while(rb>0&&trb<rb*(now()-t0)){double a=now();for(int q=0;q<4;q++){reroute();flushOld(1l<<60);lastS=-1;}trb+=now()-a;}}
    if(rng.u()*(s+R.size())<s){if(na>=MV-16||pt.cand.empty())goto rem;u64 w;if(!PL.empty()&&rng.u()<px){w=PL[rng(PL.size())];if(look(w)>=0||pt.count(w)<1)continue;nx++;}else w=pt.cand[rng(pt.cand.size())];if(w>L||look(w)>=0)continue;
      int q=virtualAdd(w);bool same=R.size()<=RV.size()+1; // nothing but w became droppable: the next event undoes it with prob 1/(s+|R|)
      if(same)for(int u:R)if(u!=q&&find(RV.begin(),RV.end(),u)==RV.end()){same=false;break;}
      if(same&&rng.u()*(s+R.size())<1){nskip++;undoVirtual();continue;}
      if(addV(w)!=q)abort();lastS=q;swap(N0,NV);R0.swap(RV);nadd++;
      if(tst&&++nt%50==0){vector<int> r=R;static BS M[MV];memcpy(M,N,sizeof N);removable();sort(r.begin(),r.end());vector<int> r2=R;sort(r2.begin(),r2.end());if(r!=r2)bad1++;for(int i=0;i<na;i++)if(memcmp(&M[act[i]],&N[act[i]],sizeof(BS)))bad2++;}}
    else{rem:if(R.empty())continue;int u=R[rng(R.size())];remV(u);nrem++;if(u==lastS){memcpy(N,N0,sizeof N);R=R0;}else{removableFast();if(tst&&++nf%50==0){vector<int> r=R;static BS M[MV];memcpy(M,N,sizeof N);removable();sort(r.begin(),r.end());vector<int> r2=R;sort(r2.begin(),r2.end());if(r!=r2)bad3++;for(int i=0;i<na;i++)if(memcmp(&M[act[i]],&N[act[i]],sizeof(BS)))bad3++;}}lastS=-1;check();}}
  if(tst){flushOld(1l<<60);Pairs q=pt;q.init();while(q.t.size()<pt.t.size())q.grow();for(int i=0;i<na;i++)for(int j=i;j<na;j++)rels(val[act[i]],val[act[j]],[&](u64 z){q.inc(z);});long bad=q.used!=pt.used||q.cand.size()!=pt.cand.size();for(auto&e:q.t)if(e.k&&pt.count(e.k)!=e.c)bad++;printf("TABLE bad %ld ",bad+bad3);fprintf(stderr,"fast removals checked %ld bad %ld\n",nf/50,bad3);}if(tst)printf("INC tests %ld badR %ld badN %ld\n",nt/50,bad1,bad2);
  while(!R.empty()){remV(R[rng(R.size())]);removable();check();}
  printf("E %s start %d end %d best %d | shr %ld min %d ev %ld skip %ld add %ld rem %ld rb %ld hit %ld acc %ld cand %zu m %ld/%ld/%ld/%ld px %ld\n",id.c_str(),start,na-nst,best,nshr,shrMin,ev,nskip,nadd,nrem,nrb,nrbh,nrba,pt.cand.size(),hk[1],hk[2],hk[3],hk[4],nx);}
