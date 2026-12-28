// pse_rb.inc : the rebuild-plan search of vslow.cpp (its lines 143-247 on 28 Dec 2026, with Nd.v widened from 6 to 8 in both files: divV could write past the end), included by pse.cpp.
// It needs: na, act[], val[], vd[], vi[], look(), pt, L, rng, rels(), hh(), dv(), MV.
struct Hit{u64 v[7];int n;};static long hk[8];
// ---- near-miss products: x = P +- r with P = A*B, A and B pair results (or P = w op v), r small and cheap to build.
// The idea of searching products of two pair results by closeness follows fleongg's published notes; this code is our own.
static vector<u64> SL;static vector<u64> BF(1<<14);static int slAge=1<<30,NM=300;static long nnm=0;static double mulT=1; // SL = sorted pair results (may be a few moves old), BF = bit filter of SL
static vector<u64> SLh;static vector<int> SLb; // hash of SL, and first index of every bucket (exponent + 8 mantissa bits)
static inline int bkey(u64 v){double d=(double)(int64_t)v;u64 b;memcpy(&b,&d,8);return (int)((b>>44)-(1023ull<<8));}
static inline size_t slb(u64 v){if(!v)return 0;int k=bkey(v);size_t i=SLb[k],e=SLb[k+1];while(e-i>16){size_t m=(i+e)/2;if(SL[m]<v)i=m+1;else e=m;}while(i<e&&SL[i]<v)i++;return i;} // first index with SL >= v
static inline u64 bh(u64 h){const u64 w=BF[h>>50];return w>>(h>>44&63)&w>>(h>>38&63)&1;} // two bits of one word: few false alarms, one memory access
static inline bool bf(u64 v){return bh(hh(v));}
static void buildSL(){static vector<u64> raw;static vector<int> pos;raw.clear();for(auto&e:pt.t)if(e.k)raw.push_back(e.k);const size_t n=raw.size(),B=(64<<8)+2;SLb.assign(B,0);
  for(u64 v:raw)SLb[bkey(v)+1]++;for(size_t i=1;i<B;i++)SLb[i]+=SLb[i-1];pos.assign(SLb.begin(),SLb.end());SL.resize(n);for(u64 v:raw)SL[pos[bkey(v)]++]=v;
  for(size_t q=0;q+1<B;q++){int l=SLb[q],h=SLb[q+1];if(h-l<2)continue;if(h-l>24){sort(SL.begin()+l,SL.begin()+h);continue;}for(int i=l+1;i<h;i++){u64 x=SL[i];int j=i;while(j>l&&SL[j-1]>x){SL[j]=SL[j-1];j--;}SL[j]=x;}}
  SLh.resize(n);fill(BF.begin(),BF.end(),0);for(size_t i=0;i<n;i++){u64 h=SLh[i]=hh(SL[i]);BF[h>>50]|=1ull<<(h>>44&63)|1ull<<(h>>38&63);}slAge=0;}
static int kn;static u64 kv[MV+8],kh[MV+8];static double kd[MV+8],ki[MV+8]; // current values sorted, with hash, double and reciprocal
static void loadK(){static pair<u64,int> o[MV];for(int i=0;i<na;i++)o[i]={val[act[i]],act[i]};sort(o,o+na);kn=na;for(int i=0;i<na;i++){int s=o[i].second;kv[i]=val[s];kh[i]=hh(val[s]);kd[i]=vd[s];ki[i]=vi[s];}for(int i=na;i<na+8;i++){kv[i]=~0ull;kh[i]=0;kd[i]=0;ki[i]=0;}}
static inline bool inP(u64 v){return v&&v<=L&&bf(v)&&pt.count(v)>0;}
static u64 viaTwo(u64 r,u64 x){ // a pair result w with r = w op v for some v in V (loadK must be current)
  const double rd=(double)(int64_t)r,ri=1.0/rd;const u64 hr=hh(r),Lr=L/r;const int bl=(kn+3)/4,o=rng(bl);u64 g=0;auto t=[&](u64 w){if(!g&&w&&w<=L&&w!=r&&w!=x&&inP(w))g=w;};
  for(int q=0;q<bl;q++){const int i=(q+o<bl?q+o:q+o-bl)*4;int m=0;for(int l=0;l<4;l++){const u64 h=kh[i+l],v=kv[i+l];m|=(int)(bh(hr+h)|bh(v>r?h-hr:hr-h))<<l;}
    while(m){int j=i+__builtin_ctz(m);m&=m-1;if(j>=kn)break;u64 v=kv[j];t(r+v);t(v>r?v-r:r-v);}
    for(int l=0;l<4;l++){const u64 v=kv[i+l];if(v<=Lr&&v>1&&r>1&&bh(hr*v))t(r*v);const double z=v<r?rd*ki[i+l]:kd[i+l]*ri;if(fabs(z-(double)(int64_t)(z+0.5))<=z*1e-15&&i+l<kn&&v>1&&r>1&&v!=r){u64 k=v<r?dv(r,rd,v,ki[i+l]):dv(v,kd[i+l],r,ri);if(k&&bf(k))t(k);}}
    if(g)return g;}
  return 0;}
struct NC{u64 r,p,a,b;};
static int O_R1=getenv("VSA_R1")?atoi(getenv("VSA_R1")):1,O_H=getenv("VSA_H")?atoi(getenv("VSA_H")):50,O_MIN=getenv("VSA_MIN")?atoi(getenv("VSA_MIN")):1,O_Y=getenv("VSA_Y")?atoi(getenv("VSA_Y")):100;
static void viaMid(u64 x,int k,vector<Hit>&out){ // x = y op v, or x = y*w +- v, where the new middle value y = P +- r lies next to a pair result P
  size_t ns=SL.size();static vector<pair<u64,u64>> ys;ys.clear();for(int i=0;i<na;i++){u64 v=val[act[i]];rels(x,v,[&](u64 y){if(y!=x&&y>1)ys.push_back({y,0});});
    if(k>=4)for(int g=0;g<2;g++){u64 z=g?(x<=L-v?x+v:0):(x>v?x-v:v-x);if(z<4||z==x||look(z)>=0)continue;const double zd=(double)(int64_t)z;for(int j=0;j<na;j++){u64 w=val[act[j]],y;if(w>1&&w<z&&(y=dv(z,zd,w,vi[act[j]]))){if(y>1&&y!=x)ys.push_back({y,z});}}}}
  static vector<NC> far;far.clear();static vector<u64> fz;for(auto&q:ys){u64 y=q.first,z=q.second;if(look(y)>=0)continue;int c0=1+(z!=0);size_t j=slb(y);
    auto one=[&](u64 P){if(P==y||P==x||!P)return;u64 r=P>y?P-y:y-P;bool pk=look(P)>=0,rk=look(r)>=0;if(r==x)return;
      if(rk||bf(r)){if(!pk&&!inP(P))return;if(!rk&&!inP(r))return;Hit h{{},0};if(!pk)h.v[h.n++]=P;if(!rk&&r!=P)h.v[h.n++]=r;h.v[h.n++]=y;if(z)h.v[h.n++]=z;if(h.n<=k)out.push_back(h);}
      else if(c0+!pk+2<=k)far.push_back({r,P,y,z});};
    if(j<ns)one(SL[j]);if(j+1<ns)one(SL[j+1]);if(j>0)one(SL[j-1]);if(j>1)one(SL[j-2]);}
  if(far.size()>(size_t)NM/2){nth_element(far.begin(),far.begin()+NM/2,far.end(),[](const NC&p,const NC&q){return p.r<q.r;});far.resize(NM/2);}
  for(auto&c:far){bool pk=look(c.p)>=0;if(!pk&&!inP(c.p))continue;u64 w=viaTwo(c.r,x);if(!w)continue;Hit h{{},0};if(!pk)h.v[h.n++]=c.p;if(look(w)<0&&w!=c.p)h.v[h.n++]=w;h.v[h.n++]=c.r;h.v[h.n++]=c.a;if(c.b)h.v[h.n++]=c.b;if(h.n<=k)out.push_back(h);}}
static void nearMiss(u64 x,int k,vector<Hit>&out){ // rebuilds of x with at most k new values
  if(slAge++>=16)buildSL();size_t ns=SL.size();if(ns<64)return;nnm++;static vector<NC> nc;
  auto finish=[&](const NC&z){Hit h{{},0};auto put=[&](u64 v){if(look(v)>=0)return;for(int i=0;i<h.n;i++)if(h.v[i]==v)return;h.v[h.n++]=v;};
    if(z.a){if(look(z.a)<0&&!inP(z.a))return;put(z.a);}if(z.b){if(look(z.b)<0&&!inP(z.b))return;put(z.b);}if(z.r==0){if(h.n<=k)out.push_back(h);return;}
    put(z.p);if(h.n>k)return;if(look(z.r)>=0||z.r==z.a||z.r==z.b){out.push_back(h);return;}
    if(h.n+1>k)return;if(inP(z.r)){put(z.r);out.push_back(h);return;}
    bool f=false;for(u64 o:{z.a,z.b})if(o)rels(z.r,o,[&](u64 w){if(w!=x&&(look(w)>=0||w==z.a||w==z.b))f=true;});if(f){put(z.r);out.push_back(h);return;}
    if(h.n+2>k)return;u64 w=viaTwo(z.r,x);if(w){put(w);put(z.r);if(h.n<=k)out.push_back(h);}};
  auto run=[&](size_t M){if(nc.size()>M){nth_element(nc.begin(),nc.begin()+M,nc.end(),[](const NC&p,const NC&q){return p.r<q.r;});nc.resize(M);}for(auto&z:nc)finish(z);nc.clear();};
  auto add=[&](u64 p,u64 a,u64 b){if(p&&p<=L&&p!=x)nc.push_back({p>x?p-x:x-p,p,a,b});};auto lb=[&](u64 v){return slb(v);};
  nc.clear();if(k>=2){size_t j=lb(x);int g=0;for(size_t q=j;q<ns&&q<j+64&&g<16;q++)if(SL[q]!=x&&inP(SL[q])){nc.push_back({SL[q]-x,SL[q],SL[q],0});g++;}g=0;for(size_t q=j,t=0;q-->0&&t<64&&g<16;t++)if(inP(SL[q])){nc.push_back({x-SL[q],SL[q],SL[q],0});g++;}run(40);}
  if(k>=2){for(int i=0;i<na;i++){u64 v=val[act[i]];
      auto two=[&](u64 c,int m,auto f){size_t j=lb(c);int g=0;for(size_t q=j;q<ns&&q<j+8&&g<m;q++)if(SL[q]!=x&&inP(SL[q])){f(SL[q]);g++;}g=0;for(size_t q=j,t=0;q-->0&&t<8&&g<m;t++)if(SL[q]!=x&&inP(SL[q])){f(SL[q]);g++;}};
      if(x>v)two(x-v,1,[&](u64 w){add(w+v,w,0);});two(x+v,1,[&](u64 w){if(w>v)add(w-v,w,0);});if(v>1&&x/v>=2)two(x/v,2,[&](u64 w){if(w<=L/v)add(w*v,w,0);});}
    run(NM);}
  if(k>=3){size_t lo=lb(2),e=min(lb((u64)sqrt((double)x)+2),ns);if(lo<e){double thr=mulT*NM*(double)x/(double(e-lo)*ns/8.);u64 T=thr>4e18?(u64)4e18:(u64)thr+1;size_t j=min(lb(x/SL[lo]+1),ns-1);static vector<NC> sm;sm.clear();
      for(size_t i=lo;i<e;i++){u64 a=SL[i],q=x/a;while(j>0&&SL[j]>q)j--;auto one=[&](u64 b){if(b<2||a==x||b==x)return;u64 p=a*b,r=p>x?p-x:x-p;if(r<T)nc.push_back({r,p,a,b});else if(k>=4&&O_R1&&bf(r))sm.push_back({r,p,a,b});};
        if(SL[j]<=q)one(SL[j]);if(j+1<ns&&SL[j+1]<=L/a)one(SL[j+1]);}
      if(nc.size()<(size_t)NM)mulT=min(1e9,mulT*1.15);else if(nc.size()>(size_t)NM*6)mulT*=.85;run(NM);for(auto&z:sm)if(inP(z.r))finish(z);}}
  if(k>=3&&O_H&&(int)rng(100)<O_H)viaMid(x,k,out);}
static void twoStep(u64 x,const vector<u64>&Y,vector<Hit>&hits,size_t lim){ // x = y op v, y = z op v' with z a pair result; the hash is linear, so sums need no multiplication
  size_t yo=rng(Y.size()),yn=Y.size()*O_Y/100;auto hit=[&](u64 z,u64 y){if(z!=x&&inP(z)&&hits.size()<lim)hits.push_back(Hit{{z,y},2});};
  for(size_t r=0;r<yn&&hits.size()<lim;r++){u64 y=Y[r+yo<Y.size()?r+yo:r+yo-Y.size()];if(look(y)>=0||y==x)continue;const u64 hy=hh(y);const double yd=(double)(int64_t)y;
    int e=lower_bound(kv,kv+kn,y)-kv; // values below y
    for(int i=0;i<kn;i+=4){u64 b=bh(hy+kh[i])|bh(hy+kh[i+1])<<1|bh(hy+kh[i+2])<<2|bh(hy+kh[i+3])<<3;while(b){int j=i+__builtin_ctzll(b);b&=b-1;if(j<kn&&y+kv[j]<=L)hit(y+kv[j],y);}}
    int i=0;for(;i+4<=e;i+=4){u64 b=bh(hy-kh[i])|bh(hy-kh[i+1])<<1|bh(hy-kh[i+2])<<2|bh(hy-kh[i+3])<<3;while(b){int j=i+__builtin_ctzll(b);b&=b-1;hit(y-kv[j],y);}}
    for(;i<e;i++)if(bh(hy-kh[i]))hit(y-kv[i],y);for(;i<kn;i++)if(kv[i]>y&&bh(kh[i]-hy))hit(kv[i]-y,y);
    if(y<2)continue;for(int q=0;q<kn&&kv[q]<=L/y;q++)if(kv[q]>1&&bh(hy*kv[q]))hit(y*kv[q],y);
    for(int q=0;q<e;q+=4){int m=0;for(int l=0;l<4;l++){double t=yd*ki[q+l];m|=(fabs(t-(double)(int64_t)(t+0.5))<=t*1e-15)<<l;}while(m){int j=q+__builtin_ctz(m);m&=m-1;if(j>=e||kv[j]<2)continue;u64 k=dv(y,yd,kv[j],ki[j]);if(k&&bf(k))hit(k,y);}}
    for(int q=kn-1;q>=0&&kv[q]>=2*y;q--){u64 k=dv(kv[q],kd[q],y,1.0/yd);if(k&&bf(k))hit(k,y);}}}
// ---- remainder search (our own): x = y*d +- e. For a multiplier d the remainder x mod d says which correction e makes the division exact, so every pair (d,e) is found
// without trying all corrections. d and e are stored values or pair results; y must then be a stored value, a pair result, or one step away from a pair result.
struct Nd{u64 v[8];int n;u64 y;};static vector<Nd> ndV,ndP,ndR;static u64 VF[64];
static int O_MS=getenv("VSA_MS")?atoi(getenv("VSA_MS")):50,O_MR=getenv("VSA_MR")?atoi(getenv("VSA_MR")):8,O_MW=getenv("VSA_MW")?atoi(getenv("VSA_MW")):60,O_MP=getenv("VSA_MP")?atoi(getenv("VSA_MP")):1500;
static double O_YC=getenv("VSA_YC")?atof(getenv("VSA_YC")):1e9,O_YF=getenv("VSA_YF")?atof(getenv("VSA_YF")):.1; // a small y is much more likely to be one step from a pair result, so larger ones are tested less often
static inline bool vf(u64 v){u64 h=hh(v)>>52;return VF[h>>6]>>(h&63)&1;}
static void divV(u64 x,const Nd&pre,vector<Nd>&out){ // all y with x = y*d, y*d+e, y*d-e or e-y*d for stored d and e
  auto put=[&](u64 y1,u64 y){if(y<2||y1>L)return;Nd z=pre;if(y1!=x)z.v[z.n++]=y1;z.v[z.n++]=y;z.y=y;out.push_back(z);};
  for(int i=0;i<kn;i++){const u64 d=kv[i];if(d<2)continue;const u64 q=x/d,rho=x-q*d,rc=rho?d-rho:0;if(!q&&i+1<kn&&kv[kn-1]<=x)break;
    if(!rho)put(x,q);else{if(vf(rho)&&look(rho)>=0&&rho<x)put(x-rho,q);if(vf(rc)&&look(rc)>=0)put(x+rc,q+1);}
    for(int j=i;j<kn;j++){const u64 e=kv[j];u64 r=e-(u64)(kd[j]*ki[i])*d;if(r>=d){r+=d;if(r>=d)r=e%d;}
      if(r==rho){if(e<x)put(x-e,(x-e)/d);else if(e>x)put(e-x,(e-x)/d);}
      if(r==rc)put(x+e,(x+e)/d);}}}
static void remSearch(u64 x,int k,vector<Hit>&out){ // rebuilds of x with at most k new values; loadK and SL must be current
  memset(VF,0,sizeof VF);for(int i=0;i<kn;i++){u64 h=hh(kv[i])>>52;VF[h>>6]|=1ull<<(h&63);}
  auto emit=[&](const Nd&z,u64 w){Hit h{{},0};for(int i=0;i<z.n;i++)h.v[h.n++]=z.v[i];if(w)h.v[h.n++]=w;out.push_back(h);};
  auto term=[&](const Nd&z){if(z.y==x)return;if(look(z.y)>=0||inP(z.y)){emit(z,0);return;}if(z.n<k&&(z.y<O_YC||rng.u()<max(O_YF,O_YC/(double)(int64_t)z.y))){u64 w=viaTwo(z.y,x);if(w)emit(z,w);}};
  Nd e0{{},0,x};ndV.clear();divV(x,e0,ndV);for(auto&z:ndV)if(z.n<=k)term(z);
  auto adds=[&](const Nd&z,int st){ // y = y' +- v, then y' one step away from a pair result
    if(z.n+2>k)return;for(int i=rng(st);i<kn;i+=st){const u64 v=kv[i];for(int g=0;g<2;g++){u64 y=g?(z.y<=L-v?z.y+v:0):(z.y>v?z.y-v:v-z.y);if(!y||y==x)continue;Nd q=z;q.v[q.n++]=y;q.y=y;term(q);}}};
  if(k>=3&&!ndV.empty()){static vector<Nd> pool;pool.clear();for(auto&z:ndV)if(z.n<k&&z.y>3)pool.push_back(z); // the same step once more: every exact divisor, and some of the smaller y
    if(k>=4)for(int t=0;t<3;t++){u64 v=kv[rng(kn)],y=rng(2)?(x<=L-v?x+v:0):(x>v?x-v:v-x);if(y<4||y==x)continue;Nd z{{y},1,y};ndR.clear();divV(y,z,ndR);for(auto&q:ndR)if(q.n<=k){term(q);if(q.n<k&&q.y>3)pool.push_back(q);}}
    sort(pool.begin(),pool.end(),[](const Nd&a,const Nd&b){return a.n!=b.n?a.n<b.n:a.y<b.y;});size_t one=0;while(one<pool.size()&&pool[one].n==1)one++;
    for(int t=0;t<O_MR&&!pool.empty();t++){double u=rng.u();const Nd z=one&&(k==3||rng(3)==0)?pool[rng(one)]:pool[(size_t)(u*u*pool.size())];if(z.n+1>k)continue;ndR.clear();divV(z.y,z,ndR);for(auto&q:ndR)if(q.n<=k)term(q);if(t%2==0)adds(z,z.n==1?1:4);
      if(k>=5&&!ndR.empty()&&t<4){const Nd w=ndR[rng(ndR.size())];if(w.n+1<=k&&w.y>3){static vector<Nd> nd3;nd3.clear();divV(w.y,w,nd3);for(auto&q:nd3)if(q.n<=k)term(q);}}}}
  const size_t m=SL.size();if(!m)return;
  if(k>=3){ndP.clear();ndR.clear();const double xd=(double)(int64_t)x;for(size_t i=slb(2);i<m;i++){const u64 d=SL[i];if(d>x)break;u64 q=(u64)(xd/(double)(int64_t)d),r=x-q*d;if(r>=d){if((int64_t)r<0&&r+d<d){r+=d;q--;}else{q=x/d;r=x-q*d;}}
      const u64 c=d-r;if(!r){if(q>1)ndP.push_back({{d,q},2,q});continue;}
      if(vf(r)&&look(r)>=0&&q>1)ndP.push_back({{d,x-r,q},3,q});if(vf(c)&&look(c)>=0&&x+c<=L)ndP.push_back({{d,x+c,q+1},3,q+1});
      if(k>=4){if(q>1&&bf(r)&&(k>4||bf(q)))ndR.push_back({{d,r,x-r,q},4,q});if(bf(c)&&x+c<=L&&(k>4||bf(q+1)))ndR.push_back({{d,c,x+c,q+1},4,q+1});}}
    for(auto&z:ndP)if(z.n<=k&&inP(z.v[0]))term(z);
    size_t lim=min(ndR.size(),(size_t)O_MP);for(size_t i=0;i<lim;i++){swap(ndR[i],ndR[i+rng(ndR.size()-i)]);const Nd&z=ndR[i];if((k>4||inP(z.y))&&inP(z.v[1])&&inP(z.v[0]))term(z);}
    for(int t=0;t<2;t++){double u=rng.u();const u64 e=kv[(int)((1-u*u)*kn)<kn?(int)((1-u*u)*kn):kn-1],y1=rng(3)?(x>e?x-e:e-x):(x<=L-e?x+e:0);if(y1<4||y1==x)continue;const double yd=(double)(int64_t)y1; // one larger correction e with every d
      for(size_t i=slb(2);i<m;i++){const u64 d=SL[i];if(d>y1/2)break;const double q=yd/(double)(int64_t)d;if(fabs(q-(double)(int64_t)(q+0.5))<=q*1e-15&&y1%d==0&&inP(d)){Nd z{{d,y1,y1/d},3,y1/d};if(look(d)<0)term(z);}}}
    if(k>=4)for(int t=0;t<2;t++){const int i=rng(kn);const u64 d=kv[i];if(d<50)continue;const u64 rx=x%d;int c=0; // one stored multiplier d with every pair result as correction
      for(size_t g=0;g<m&&c<400;g++){const u64 e=SL[g];u64 r=e-(u64)((double)(int64_t)e*ki[i])*d;if(r>=d){r+=d;if(r>=d)r=e%d;}if(r==rx&&e!=x){const u64 y1=e<x?x-e:e-x;if(y1/d>1){c++;if(inP(e))term(Nd{{e,y1,y1/d},3,y1/d});}}if(r+rx==d&&x+e<=L){c++;if(inP(e))term(Nd{{e,x+e,(x+e)/d},3,(x+e)/d});}}}
    // wide windows: x = w*v +- r and x = w +- v +- r with w and r pair results
    for(int i=0;i<kn&&O_MW;i++){const u64 v=kv[i];auto win=[&](u64 c,int op){if(c<1||c>L)return;size_t j=slb(c);long a=(long)j-(long)O_MW,b=(long)j+O_MW;a=max(a,0l);b=min(b,(long)m);
        for(long g=a;g<b;g++){const u64 w=SL[g];u64 D;if(op==0){if(w>L/v)break;D=w*v;}else if(op==1){D=w+v;if(D>L)break;}else{if(w<=v)continue;D=w-v;}if(D==x)continue;const u64 r=D>x?D-x:x-D;if(bf(r)&&inP(r)&&inP(w)&&r!=x&&w!=x&&D!=x)out.push_back(Hit{{w,D,r},3});}};
      if(v>1&&x/v>=1)win(x/v,0);if(rng(4)==0){if(x>v)win(x-v,1);win(x+v,2);}}}}
