"""me3.py : me2 -> me3. VSA_ME1=1: when a value breaks in a base swap, every one-value repair (x = z op stored, z a pair result) is listed directly and stored in the plan memory; VSA_ME1=2: only if the memory has no usable plan."""
s=open('me2.cpp').read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:80]); s=s.replace(a,b)
rep("    const u64 x=val[u];auto it=pmM.find(x);ok=false;if(it==pmM.end())break;static vector<pair<int,int>> c;c.clear();auto&H=it->second.h;\n","""    const u64 x=val[u];ok=false;static vector<pair<int,int>> c;c.clear();static vector<Hit> H;H.clear();{auto it=pmM.find(x);if(it!=pmM.end())H=it->second.h;}const size_t nmem=H.size();
    auto one=[&](){me1Q++;static vector<u64> Y;Y.clear();for(int i=0;i<na;i++)if(act[i]!=u)rels(x,val[act[i]],[&](u64 z){if(z!=x&&z!=w&&z&&z<=L&&look(z)<0&&pt.count(z)>1)Y.push_back(z);});sort(Y.begin(),Y.end());Y.erase(unique(Y.begin(),Y.end()),Y.end());me1N+=Y.size();for(size_t i=Y.size();i>1;i--)swap(Y[i-1],Y[rng(i)]);if(Y.size()>12)Y.resize(12);for(u64 z:Y)H.push_back(Hit{{z},1});};
    if(ME1==1)one();
""")
rep("    for(size_t j=0;j<H.size();j++){int m=0,g=0;bool bad=false;","    auto use=[&](size_t j0){for(size_t j=j0;j<H.size();j++){int m=0,g=0;bool bad=false;")
rep("c.push_back({m*1024+(int)rng(1024),(int)j});}\n    sort(c.begin(),c.end());","c.push_back({m*1024+(int)rng(1024),(int)j});}};use(0);if(ME1==2&&c.empty()){one();use(nmem);}\n    sort(c.begin(),c.end());")
rep("static long meT=0,",'static int ME1=getenv("VSA_ME1")?atoi(getenv("VSA_ME1")):0;static long me1Q=0,me1N=0;static long meT=0,')
rep('printf("LA base swaps: tried %ld','printf("LA one-value repairs: lists %ld plans %ld\\n",me1Q,me1N);printf("LA base swaps: tried %ld')
open('me3.cpp','w').write(s)
