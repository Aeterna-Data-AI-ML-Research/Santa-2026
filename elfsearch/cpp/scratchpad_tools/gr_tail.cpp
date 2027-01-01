// ---- gr1: growth (1 Jan). The targets enter in groups, each stage starts from the shortest set of the stage before; then one cooling with all targets.
// Method after PGKM16/2026santakaggle ("growth", grow/grow.py), credited there; this driver and the engine under it are our own code. Each stage is a forked copy of the
// unchanged annealer (engine_main), so its options keep their meaning. Options: VSA_GQ group size (4), VSA_GN tries per stage (4), VSA_G0 share of time for the first
// stage (.2), VSA_GF for the last cooling (.35), VSA_GS start temperature of the middle stages (5), VSA_GH of the first stage (20).
#include <unistd.h>
#include <sys/wait.h>
#include <signal.h>
#include <set>
#include <map>
#include <cstring>
#include <string>
static pid_t gKid=0;static void gKill(int){if(gKid>0)kill(gKid,SIGKILL);_exit(143);}
static double gOpt(const char*k,double d){const char*e=getenv(k);return e?atof(e):d;}
struct GSt{vector<u64> v;bool ok=false;};
static void gMk(set<u64>&K,vector<u64>&o,u64 x){ // x by doubling and +1 from what is there
  if(K.count(x))return;gMk(K,o,x/2);if(x/2*2!=x&&!K.count(x/2*2)){K.insert(x/2*2);o.push_back(x/2*2);}K.insert(x);o.push_back(x);}
static bool gStart(const vector<u64>&S,const vector<u64>&cur,const vector<u64>&G,vector<u64>&o){ // cur + the missing targets written in base 64
  set<u64> K(S.begin(),S.end());o.clear();for(u64 x:cur)if(K.insert(x).second)o.push_back(x);if(!K.count(1)){K.insert(1);o.push_back(1);}
  for(u64 t:G){if(K.count(t))continue;int n=0;u64 z=t;while(z>=64){z/=64;n++;}gMk(K,o,z);if(n)gMk(K,o,64);
    for(int i=n-1;i>=0;i--){u64 p=t>>(6*(i+1)),a=p*64,d=(t>>(6*i))&63;if(K.insert(a).second)o.push_back(a);if(d){gMk(K,o,d);if(K.insert(a+d).second)o.push_back(a+d);}}}
  return true;}
static GSt gRun(const string&nm,const vector<u64>&S,const vector<u64>&G,const vector<u64>&V,double secs,u64 seed,double hi,double lo,char**v,int best,bool last){
  string f=nm+" "+to_string(L)+" "+to_string(S.size());for(u64 x:S)f+=" "+to_string(x);f+=" "+to_string(G.size());for(u64 x:G)f+=" "+to_string(x);f+=" "+to_string(V.size());for(u64 x:V)f+=" "+to_string(x);f+="\n";
  int a[2],b[2];if(pipe(a)||pipe(b))_exit(3);fflush(stdout);pid_t k=fork();
  if(!k){signal(SIGTERM,SIG_DFL);dup2(a[0],0);dup2(b[1],1);close(a[0]);close(a[1]);close(b[0]);close(b[1]);setenv("VSA_STAGE","1",1);if(!last)setenv("VSA_K5","2",0);
    string q[7]={to_string(secs),to_string(seed),to_string(hi),to_string(lo),v[5],to_string(best),v[7]};char*w[9]={v[0]};for(int i=0;i<7;i++)w[i+1]=&q[i][0];w[8]=0;int r=engine_main(8,w);fflush(stdout);_exit(r);}
  gKid=k;close(a[0]);close(b[1]);for(size_t i=0;i<f.size();){ssize_t n=write(a[1],f.data()+i,f.size()-i);if(n<=0)break;i+=n;}close(a[1]);
  GSt R;FILE*h=fdopen(b[0],"r");char*l=0;size_t c=0;while(getline(&l,&c,h)>0){if(last){fputs(l,stdout);fflush(stdout);}if(l[0]=='S'&&l[1]==' '){char*e=l+2;while(*e&&*e!=' ')e++;long n=strtol(e,&e,10);R.v.clear();for(;n--;)R.v.push_back(strtoull(e,&e,10));R.ok=true;}else if(!strncmp(l,"BAD",3)){printf("LA gr1 BAD start\n");}}
  fclose(h);free(l);int st;waitpid(k,&st,0);gKid=0;return R;}
int main(int c,char**v){if(c<8)return 1;signal(SIGTERM,gKill);signal(SIGPIPE,SIG_IGN);string in;char bf[65536];ssize_t n;while((n=read(0,bf,sizeof bf))>0)in.append(bf,n);
  const char*p=in.c_str();char*e;while(*p==' ')p++;const char*q=p;while(*q&&*q!=' ')q++;string nm(p,q);u64 lim=strtoull(q,&e,10);L=lim;vector<u64> S,G,V;
  for(auto*X:{&S,&G,&V}){long k=strtol(e,&e,10);for(;k--;)X->push_back(strtoull(e,&e,10));}
  const double secs=atof(v[1]),hi=atof(v[3]),lo=atof(v[4]);const u64 seed=strtoull(v[2],0,10);const int best=atoi(v[6]);rng.s=hh(seed+77)|1;for(int i=0;i<9;i++)rng.n();
  const int Q=(int)gOpt("VSA_GQ",4),N=(int)gOpt("VSA_GN",4);const double F0=gOpt("VSA_G0",.2),FF=gOpt("VSA_GF",.35),gs=gOpt("VSA_GS",5),gh=gOpt("VSA_GH",20);
  set<u64> sS(S.begin(),S.end());vector<u64> T0;for(u64 t:G)if(!sS.count(t)&&find(T0.begin(),T0.end(),t)==T0.end())T0.push_back(t);
  // first group: the targets that do not have the most common size when sizes differ (the structured ones), otherwise a random quarter
  map<int,int> bc;for(u64 t:T0)bc[(int)to_string(t).size()]++;int D=0,m=0;for(auto&x:bc)if(x.second>m){m=x.second;D=x.first;}
  vector<u64> cur,rest;for(u64 t:T0)((int)to_string(t).size()!=D?cur:rest).push_back(t);
  if(cur.size()<3||rest.empty()){cur.clear();rest=T0;for(size_t i=rest.size();i>1;i--)swap(rest[i-1],rest[rng(i)]);size_t k=max<size_t>(3,T0.size()/4);k=min(k,rest.size());cur.assign(rest.begin(),rest.begin()+k);rest.erase(rest.begin(),rest.begin()+k);}
  const int st=(rest.size()+Q-1)/Q;const double per=st?secs*(1-F0-FF)/st/N:0;u64 sd=seed*1000;vector<u64> B,o;string lg;
  auto stage=[&](vector<vector<u64>> gr,double T,double h){size_t bi=0,bl=1<<30;vector<u64> bv;string z;for(size_t i=0;i<gr.size();i++){gStart(S,B,gr[i],o);if(o.size()+S.size()>MV-20){z+=",full";continue;}GSt r=gRun(nm,S,gr[i],o,T,++sd,h,lo,v,1,false);if(!r.ok)continue;z+=(z.empty()?"":",")+to_string(r.v.size());if(r.v.size()<bl){bl=r.v.size();bi=i;bv=r.v;}}
    if(bl==1u<<30)return false;B=bv;cur=gr[bi];lg+=" "+to_string(cur.size())+":"+z;return true;};
  if(!stage(vector<vector<u64>>(N,cur),secs*F0/N,gh)){printf("LA gr1 first stage failed\n");return 2;}
  while(!rest.empty()){vector<vector<u64>> gr;for(int i=0;i<N;i++){vector<u64> r=rest,g=cur;for(int j=0;j<Q&&!r.empty();j++){size_t k=rng(r.size());g.push_back(r[k]);r.erase(r.begin()+k);}gr.push_back(g);}
    if(!stage(gr,per,gs)){printf("LA gr1 stage failed\n");return 2;}vector<u64> r;for(u64 t:rest)if(find(cur.begin(),cur.end(),t)==cur.end())r.push_back(t);rest=r;}
  printf("LA gr1 stages%s | grown %zu, last cooling %.0f s\n",lg.c_str(),B.size(),secs*FF);fflush(stdout);
  if((int)B.size()<best){printf("V %s %zu",nm.c_str(),B.size());for(u64 x:B)printf(" %llu",(unsigned long long)x);printf("\n");fflush(stdout);}
  gStart(S,B,T0,o);if(o.size()+S.size()>MV-20){printf("LA gr1 table full\n");return 2;}GSt r=gRun(nm,S,T0,o,secs*FF,++sd,hi,lo,v,best,true);return r.ok?0:2;}
