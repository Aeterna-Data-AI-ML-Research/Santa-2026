// gscan: hidden shared factors. For targets t1,t2 and offsets a,b from the current value set, a huge gcd(t1+-a, t2+-b) cannot be chance: it points to a value of the hidden program.
// stdin lines: id best nv vals.. nt targets..   argv: maxoffsets eps    out: H id g  significance  list of (target offset cofactor)
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>
#include <algorithm>
#include <set>
#include <map>
#include <cmath>
#include <array>
using namespace std; typedef uint64_t u64;
static inline u64 g2(u64 a,u64 b){if(!a||!b)return a|b;int s=__builtin_ctzll(a|b);a>>=__builtin_ctzll(a);do{b>>=__builtin_ctzll(b);if(a>b)swap(a,b);b-=a;}while(b);return a<<s;}
int main(int c,char**v){int MO=c>1?atoi(v[1]):60;double eps=c>2?atof(v[2]):.01;char id[64];int best,nv,nt;
  while(scanf("%63s %d %d",id,&best,&nv)==3){vector<u64>V(nv);for(auto&x:V)scanf("%llu",(unsigned long long*)&x);scanf("%d",&nt);vector<u64>T(nt);for(auto&x:T)scanf("%llu",(unsigned long long*)&x);
    sort(V.begin(),V.end());sort(T.begin(),T.end());set<u64> inV(V.begin(),V.end());vector<u64> A;A.push_back(0);for(u64 x:V)if((int)A.size()<MO)A.push_back(x); // smallest values first: they are the cheap offsets
    struct X{u64 x;long a;};vector<vector<X>> L(nt);double N=0;for(int i=0;i<nt;i++)if(T[i]>1000000)for(u64 a:A){if(a&&T[i]>a*2)L[i].push_back({T[i]-a,(long)a});L[i].push_back({T[i]+a,-(long)a});}
    for(int i=0;i<nt;i++)for(int j=0;j<i;j++)N+=(double)L[i].size()*L[j].size();double thr=.61*N/eps;map<u64,vector<array<long,3>>> H;
    for(int i=0;i<nt;i++)for(int j=0;j<i;j++)for(auto&p:L[i])if(p.x>thr)for(auto&q:L[j]){if(q.x<=thr)break;u64 d=g2(p.x,q.x);if(d>thr&&!H.count(d))H[d]={};} // offsets are sorted, so t+-a stays large
    for(auto&h:H){u64 g=h.first;auto&z=h.second;set<int> ts;for(int i=0;i<nt;i++)for(auto&p:L[i])if(p.x%g==0){z.push_back({(long)T[i],p.a,(long)(p.x/g)});ts.insert(i);}
      printf("H %s %d %llu %.0f %d %d %zu",id,best,(unsigned long long)g,g/thr/eps*1.,inV.count(g)?1:0,(int)ts.size(),z.size());for(auto&q:z)printf(" %ld:%ld:%ld",q[0],q[1],q[2]);printf("\n");}
    fprintf(stderr,"%s N %.2g thr %.3g hits %zu\n",id,N,thr,H.size());fflush(stdout);}}
