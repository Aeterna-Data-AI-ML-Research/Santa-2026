// refin: re-derive single values of a finished program by short chains (1 to 3 new steps) found by meet-in-the-middle.
// For every value v: drop its derivation and all values that only served it (r steps freed), then look for the cheapest
// derivation of v from the rest (values built from v excluded). A derivation with fewer than r steps shortens the program.
// stdin, one puzzle per line: id limit nstart starts.. ntarget targets.. m then m times: op x y   (values, program order)
// stdout: "V id n values.." for every shorter value set found (input for fit.py), "R id old new passes secs" per puzzle
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <vector>
#include <algorithm>
#include <unordered_map>
#include <unordered_set>
using namespace std;
typedef uint64_t u64; typedef unsigned __int128 u128;
static u64 L;
struct Der{char op;u64 x,y;};
static bool apply(char op,u64 x,u64 y,u64&v){
  if(op=='+'){v=x+y;return v<=L;}
  if(op=='-'){if(x<=y)return false;v=x-y;return true;}
  if(op=='*'){u128 p=(u128)x*y;if(p>L)return false;v=(u64)p;return v>0;}
  if(y==0||x%y)return false;v=x/y;return v>0;
}
// all (X, op, side) with T = X op c (side 0) or T = c op X (side 1)
struct Inv{u64 X;char op;int side;};
static inline int invs(u64 T,u64 c,Inv*o){
  int n=0;
  if(T>c)o[n++]={T-c,'+',0};
  if(T+c<=L)o[n++]={T+c,'-',0};
  if(c>T)o[n++]={c-T,'-',1};
  if(c&&T%c==0)o[n++]={T/c,'*',0};
  {u128 p=(u128)T*c;if(p<=L&&p>0)o[n++]={(u64)p,'/',0};}
  if(T&&c%T==0)o[n++]={c/T,'/',1};
  return n;
}
struct Flat{ // open-addressing map u64 -> Der
  vector<u64> k;vector<Der> d;size_t m=0;
  void init(size_t cap){size_t s=1;while(s<cap*2)s<<=1;k.assign(s,0);d.assign(s,Der{0,0,0});m=s-1;}
  inline size_t h(u64 v)const{return (v*0x9E3779B97F4A7C15ULL)>>20&m;}
  inline void put(u64 v,const Der&x){size_t i=h(v);while(k[i]&&k[i]!=v)i=(i+1)&m;if(!k[i]){k[i]=v;d[i]=x;}}
  inline const Der*get(u64 v)const{size_t i=h(v);while(k[i]){if(k[i]==v)return &d[i];i=(i+1)&m;}return nullptr;}
};
struct Step{u64 v;Der d;};
// cheapest derivation of T from set A (vector + membership), at most maxc new steps; returns steps (last one makes T) or empty
static vector<Step> derive(u64 T,const vector<u64>&A,const unordered_set<u64>&in,int maxc,unsigned&rs){
  vector<Step> out;Inv iv[6],iw[6];int n=A.size();
  auto mk=[&](const Inv&q,u64 c,u64 T)->Step{return q.side==0?Step{T,{q.op,q.X,c}}:Step{T,{q.op,c,q.X}};};
  int st=rs%n;rs=rs*1664525u+1013904223u;
  for(int ii=0;ii<n;ii++){u64 c=A[(ii+st)%n];int k=invs(T,c,iv);for(int j=0;j<k;j++)if(in.count(iv[j].X)){out.push_back(mk(iv[j],c,T));return out;}}
  if(maxc<2)return out;
  Flat S;S.init((size_t)n*n*2);
  for(int i=0;i<n;i++)for(int j=i;j<n;j++){u64 a=A[i],b=A[j],v;
    if(apply('+',a,b,v)&&!in.count(v))S.put(v,{'+',a,b});
    if(a>b){if(!in.count(a-b))S.put(a-b,{'-',a,b});}else if(b>a){if(!in.count(b-a))S.put(b-a,{'-',b,a});}
    if(apply('*',a,b,v)&&!in.count(v))S.put(v,{'*',a,b});
    if(apply('/',a,b,v)&&!in.count(v))S.put(v,{'/',a,b});
    if(apply('/',b,a,v)&&!in.count(v))S.put(v,{'/',b,a});}
  for(int ii=0;ii<n;ii++){u64 c=A[(ii+st)%n];int k=invs(T,c,iv);for(int j=0;j<k;j++)if(const Der*d=S.get(iv[j].X)){out.push_back({iv[j].X,*d});out.push_back(mk(iv[j],c,T));return out;}}
  if(maxc<3)return out;
  // chain: T = (X2 op c2) op c, X2 in S
  for(int ii=0;ii<n;ii++){u64 c=A[(ii+st)%n];int k=invs(T,c,iv);for(int j=0;j<k;j++){u64 X=iv[j].X;if(X==T)continue;
    for(int i2=0;i2<n;i2++){u64 c2=A[i2];int k2=invs(X,c2,iw);for(int j2=0;j2<k2;j2++)if(iw[j2].X!=T)if(const Der*d=S.get(iw[j2].X)){
      out.push_back({iw[j2].X,*d});out.push_back(mk(iw[j2],c2,X));out.push_back(mk(iv[j],c,T));return out;}}}}
  // tree: T = Y op Z, both in S
  for(size_t i=0;i<S.k.size();i++)if(S.k[i]){u64 Y=S.k[i];int k=invs(T,Y,iv);for(int j=0;j<k;j++)if(iv[j].X!=Y)if(const Der*d=S.get(iv[j].X)){
    out.push_back({Y,S.d[i]});out.push_back({iv[j].X,*d});out.push_back(mk(iv[j],Y,T));return out;}}
  return out;
}
int main(int argc,char**argv){
  int maxc=argc>1?atoi(argv[1]):3;unsigned rs=argc>2?atoi(argv[2]):1;char id[64];
  while(scanf("%63s %llu",id,(unsigned long long*)&L)==2){
    clock_t t0=clock();int ns,nt,m;vector<u64> starts,targets;unordered_map<u64,Der> der;vector<u64> order;
    scanf("%d",&ns);starts.resize(ns);for(auto&x:starts)scanf("%llu",(unsigned long long*)&x);
    scanf("%d",&nt);targets.resize(nt);for(auto&x:targets)scanf("%llu",(unsigned long long*)&x);
    scanf("%d",&m);unordered_set<u64> sset(starts.begin(),starts.end()),tset(targets.begin(),targets.end());
    for(int i=0;i<m;i++){char op[4];u64 x,y,v;scanf("%3s %llu %llu",op,(unsigned long long*)&x,(unsigned long long*)&y);
      if(!apply(op[0],x,y,v)){fprintf(stderr,"%s bad step %d\n",id,i);continue;}
      if(!sset.count(v)&&!der.count(v)){der[v]={op[0],x,y};order.push_back(v);}}
    int old=order.size(),passes=0;bool any=true;
    while(any&&passes<6){any=false;passes++;
      vector<u64> cand=order;
      for(u64 v:cand){ if(!der.count(v))continue;
        // use counts
        unordered_map<u64,int> use;for(auto&e:der){use[e.second.x]++;use[e.second.y]++;}
        // values that only served v
        vector<u64> gone;vector<u64> stack;Der dv=der[v];
        auto dec=[&](u64 x){if(sset.count(x)||tset.count(x)||x==v)return;if(--use[x]==0)stack.push_back(x);};
        dec(dv.x);dec(dv.y);
        while(!stack.empty()){u64 x=stack.back();stack.pop_back();if(!der.count(x))continue;gone.push_back(x);Der d=der[x];dec(d.x);dec(d.y);}
        int r=1+gone.size();if(r<2)continue;
        // values built from v
        unordered_map<u64,vector<u64>> users;for(auto&e:der){users[e.second.x].push_back(e.first);if(e.second.y!=e.second.x)users[e.second.y].push_back(e.first);}
        unordered_set<u64> desc;stack.assign(1,v);while(!stack.empty()){u64 x=stack.back();stack.pop_back();for(u64 u:users[x])if(desc.insert(u).second)stack.push_back(u);}
        unordered_set<u64> gs(gone.begin(),gone.end());vector<u64> A(starts.begin(),starts.end());
        for(u64 x:order)if(x!=v&&!gs.count(x)&&!desc.count(x)&&der.count(x))A.push_back(x);
        unordered_set<u64> in(A.begin(),A.end());
        vector<Step> ch=derive(v,A,in,min(maxc,r-1),rs);
        if(ch.empty()||(int)ch.size()>=r)continue;
        for(u64 x:gone)der.erase(x);der.erase(v);
        for(auto&s:ch)if(!sset.count(s.v)){if(!der.count(s.v))order.push_back(s.v);der[s.v]=s.d;}   // a value built from v gets the new derivation too, so no cycle can form
        vector<u64> o2;for(u64 x:order)if(der.count(x))o2.push_back(x);order.swap(o2);any=true;
      }
    }
    // group mode: drop the derivations of several targets at once (with everything that only served them) and rebuild them one by one, cheapest first
    double secs=argc>3?atof(argv[3]):0;long trials=0,wins=0;
    auto cleanup=[&](){for(bool ch=true;ch;){ch=false;unordered_map<u64,int> use;for(auto&e:der){use[e.second.x]++;use[e.second.y]++;}
      for(u64 x:order)if(der.count(x)&&!tset.count(x)&&use[x]==0){der.erase(x);ch=true;}}
      vector<u64> o2;for(u64 x:order)if(der.count(x))o2.push_back(x);order.swap(o2);};
    auto rnd=[&](unsigned k){rs=rs*1664525u+1013904223u;return (unsigned)(((u64)(rs>>8)*k)>>24);};
    while(secs>0&&(double)(clock()-t0)/CLOCKS_PER_SEC<secs){trials++;
      vector<u64> tl;for(u64 x:order)if(tset.count(x))tl.push_back(x);int nt2=tl.size();if(nt2<3)break;
      vector<u64> G;
      if(rnd(2)){int j=2+rnd(9),e=nt2-rnd(nt2-1);for(int i=max(0,e-j);i<e;i++)G.push_back(tl[i]);}
      else{int g=2+rnd(4);while((int)G.size()<g){u64 x=tl[rnd(nt2)];if(find(G.begin(),G.end(),x)==G.end())G.push_back(x);}}
      if(G.size()<2)continue;
      unordered_set<u64> gset(G.begin(),G.end());unordered_map<u64,int> use;for(auto&e:der){use[e.second.x]++;use[e.second.y]++;}
      unordered_set<u64> gone;vector<u64> stack;
      auto dec=[&](u64 x){if(sset.count(x)||tset.count(x))return;if(--use[x]==0)stack.push_back(x);};
      for(u64 T:G){Der d=der[T];dec(d.x);dec(d.y);}
      while(!stack.empty()){u64 x=stack.back();stack.pop_back();if(!der.count(x)||!gone.insert(x).second)continue;Der d=der[x];dec(d.x);dec(d.y);}
      int r=G.size()+gone.size();if(r<=(int)G.size())continue;
      unordered_map<u64,vector<u64>> users;for(auto&e:der){users[e.second.x].push_back(e.first);if(e.second.y!=e.second.x)users[e.second.y].push_back(e.first);}
      unordered_set<u64> desc;stack.assign(G.begin(),G.end());while(!stack.empty()){u64 x=stack.back();stack.pop_back();for(u64 u:users[x])if(desc.insert(u).second)stack.push_back(u);}
      vector<u64> A(starts.begin(),starts.end());for(u64 x:order)if(!gset.count(x)&&!gone.count(x)&&!desc.count(x))A.push_back(x);
      unordered_set<u64> in(A.begin(),A.end());vector<u64> und=G;vector<Step> steps;int total=0;bool ok=true;
      while(!und.empty()&&ok){int room=r-1-total-((int)und.size()-1);if(room<1){ok=false;break;}
        vector<Step> best;size_t bi=0;
        for(int c=1;c<=min(maxc,room)&&best.empty();c++)for(size_t i=0;i<und.size();i++){vector<Step> ch=derive(und[i],A,in,c,rs);if(!ch.empty()){best=ch;bi=i;break;}}
        if(best.empty()){ok=false;break;}
        total+=best.size();for(auto&st:best){steps.push_back(st);if(in.insert(st.v).second)A.push_back(st.v);}
        vector<u64> u2;for(u64 x:und)if(!in.count(x))u2.push_back(x);und.swap(u2);}
      if(!ok||total>=r)continue;
      int before=order.size();
      for(u64 x:gone)der.erase(x);for(u64 T:G)der.erase(T);
      for(auto&st:steps)if(!sset.count(st.v)){if(!der.count(st.v)&&find(order.begin(),order.end(),st.v)==order.end())order.push_back(st.v);der[st.v]=st.d;}
      cleanup();wins++;fprintf(stderr,"%s group of %d: freed %d rebuilt %d, %d -> %d\n",id,(int)G.size(),r,total,before,(int)order.size());
    }
    if(secs>0)fprintf(stderr,"%s trials %ld wins %ld\n",id,trials,wins);
    // remove values nobody needs (safety), then report
    for(bool ch=true;ch;){ch=false;unordered_map<u64,int> use;for(auto&e:der){use[e.second.x]++;use[e.second.y]++;}
      for(u64 x:order)if(der.count(x)&&!tset.count(x)&&use[x]==0){der.erase(x);ch=true;}}
    vector<u64> o2;for(u64 x:order)if(der.count(x))o2.push_back(x);order.swap(o2);
    if((int)order.size()<old){printf("V %s %d",id,(int)order.size());for(u64 x:order)printf(" %llu",(unsigned long long)x);printf("\n");}
    printf("R %s %d %d %d %.1f\n",id,old,(int)order.size(),passes,(double)(clock()-t0)/CLOCKS_PER_SEC);fflush(stdout);
  }
}
