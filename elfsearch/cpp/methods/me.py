"""me.py : pm1 -> me1. BASE SWAP FROM MEMORY (1 Jan): VSA_ME=q tries per rebuild group: a shared value v goes, every value that breaks is brought back by its cheapest remembered plan (never using v),
and the whole exchange is taken with probability s^(net growth). Needs VSA_PM>0 so that the memory fills."""
s=open('pm1.cpp').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
rep("static void purge(){while","""static int MEQ=getenv("VSA_ME")?atoi(getenv("VSA_ME")):0,MEX=getenv("VSA_MEX")?atoi(getenv("VSA_MEX")):8;static long meT=0,meB=0,meP=0,meA=0,meD[40];static double meS=0;
static void baseSwap(double s){
  int v=-1;for(int t=0;t<20;t++){int u=act[rng(na)];if(isS[u]||isT[u]||u==oneS)continue;if(find(R.begin(),R.end(),u)!=R.end())continue;v=u;break;}if(v<0||na>MV-24)return;
  const double t0=now();meT++;flushOld(1l<<60);static int od[MV];closure();const int n0=no;memcpy(od,ord,sizeof(int)*n0);static bool sp[MV];for(int i=0;i<na;i++)sp[act[i]]=false;for(int u:R)sp[u]=true;const u64 w=val[v];
  static vector<u64> nw;nw.clear();remV(v);bool ok=true;int nb=0;
  while(closure()!=na){int u=-1;for(int i=0;i<n0;i++)if(od[i]!=v&&!got[od[i]]){u=od[i];break;}if(u<0){ok=false;break;}if(++nb>MEX){ok=false;break;}
    const u64 x=val[u];auto it=pmM.find(x);ok=false;if(it==pmM.end())break;static vector<pair<int,int>> c;c.clear();auto&H=it->second.h;
    for(size_t j=0;j<H.size();j++){int m=0,g=0;bool bad=false;for(int q=0;q<H[j].n;q++){u64 y=H[j].v[q];if(y==w){bad=true;break;}if(look(y)<0){m++;g+=pt.count(y)>0;}}if(bad||!m||!g||m>5)continue;c.push_back({m*1024+(int)rng(1024),(int)j});}
    sort(c.begin(),c.end());const int ng=no;for(size_t z=0;z<c.size()&&z<6&&!ok;z++){Hit&h=H[c[z].second];int a[7],m=0;for(int q=0;q<h.n;q++)if(look(h.v[q])<0)a[m++]=addV(h.v[q]);closure();bool g=got[u];for(int q=0;q<m;q++)g&=(bool)got[a[q]];if(g){ok=true;for(int q=0;q<m;q++){nw.push_back(val[a[q]]);sp[a[q]]=false;}}else for(int q=0;q<m;q++)remV(a[q]);}
    if(!ok)break;if(nw.size()>14){ok=false;break;}}
  meB+=nb;if(ok){meP++;removable();int d=(int)nw.size()-1;for(int u:R)if(!sp[u])d--;meD[max(0,min(39,d+10))]++;ok=d<=0||rng.u()<pow(min(s,1.),d);if(ok){meA++;meS+=d;}}
  if(!ok){for(u64 y:nw)remV(look(y));addV(w);flushOld(1l<<60);removable();}
  pmT+=now()-t0;lastS=-1;if(ok)check();}
static void purge(){while""")
rep("for(int q=0;q<4;q++){if(CLP&&(int)rng(100)<CLP)","if(MEQ)for(int q=0;q<MEQ;q++){baseSwap(s);flushOld(1l<<60);lastS=-1;}for(int q=0;q<4;q++){if(CLP&&(int)rng(100)<CLP)")
rep("""  if(getenv("VSA_DG"))printf("DL loads""","""  if(MEQ){printf("LA base swaps: tried %ld broken per try %.2f planned %ld taken %ld mean growth %.2f | net",meT,meB/max(1.,(double)meT),meP,meA,meS/max(1l,meA));for(int i=0;i<40;i++)if(meD[i])printf(" %+d:%ld",i-10,meD[i]);printf("\\n");}
  if(getenv("VSA_DG"))printf("DL loads""")
open('me1.cpp','w').write(s)
