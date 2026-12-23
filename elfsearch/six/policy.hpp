// Runtime for the learned proposal policies and population. Weights are exported by fit.py.
struct Dense {
    int n,m;
    Vec w,b;
    Dense(int ni,int no):n(ni),m(no),w(n*m),b(m){}
    void read(istream& f){for(double& x:w)f>>x;for(double& x:b)f>>x;}
    Vec operator()(const Vec& x,bool relu=true)const{
        Vec v=b;
        for(int i=0;i<m;++i){
            for(int j=0;j<n;++j)v[i]+=x[j]*w[i*n+j];
            if(relu)v[i]=max(0.,v[i]);
        }
        return v;
    }
};
struct Model {
    struct Node{int feature;double split;int left,right;double value;};
    vector<vector<Node>> trees;
    double intercept=0,threshold=0;
    Dense factor1{6,24},factor2{24,8},gnn{15,16},out{32,1};
    void read(bool mature=false){
        ifstream f(mature?"short.txt":"models.txt");int n;
        if(!(f>>n>>intercept))throw runtime_error("Missing models.txt");
        trees.resize(n);
        for(auto& tree:trees){
            int len;f>>len;tree.resize(len);
            for(auto& v:tree)f>>v.feature>>v.split>>v.left>>v.right>>v.value;
        }
        factor1.read(f);factor2.read(f);gnn.read(f);out.read(f);f>>threshold;
        if(!f)throw runtime_error("Model truncated");
    }
    double rank(const Vec& x)const{
        double y=intercept;
        for(auto& tree:trees){
            int j=0;
            while(tree[j].feature>=0){
                auto& v=tree[j]; j=x[v.feature]<=v.split?v.left:v.right;
            }
            y+=tree[j].value;
        }
        return y;
    }
    double scheduleScore(const Graph& g,const Set& goals)const{
        Index idx;int n=int(g.size());
        vector<Vec>x(n,Vec(15));
        vector<vector<int>> edges(n);
        for(int i=0;i<n;++i){
            auto s=g[i];
            x[i][0]=bits(s.z)/64.;x[i][1]=(s.op=='*');x[i][2]=goals.count(s.z);x[i][4]=double(i)/n;
            for(V v:{s.a,s.b})if(idx.count(v))edges[idx[v]].push_back(i);
            idx[s.z]=i;
        }
        for(int i=0;i<n;++i)x[i][3]=min(8,int(edges[i].size()))/8.;
        for(int i=0;i<n;++i)for(int j:edges[i])for(int m=0;m<5;++m){
            x[j][5+m]+=x[i][m]*.5;
            x[i][10+m]+=x[j][m]/edges[i].size();
        }
        Vec h(32);
        for(auto& node:x){
            auto z=gnn(node);
            for(int j=0;j<16;++j){h[j]+=z[j]/n;h[16+j]=max(h[16+j],z[j]);}
        }
        return 1./(1.+exp(-out(h,false)[0]));
    }
};
static Model model;
static bool guided=false;
static int proposals=0,changedPath=0;
// The network proposes two size ranges for a one-operation multiplier.
// Sample operands from those ranges and try both signed residuals. Every
// product and residual is checked before appending a construction.
Graph Agent::generate(V t,int cap){
    auto path=grow(t,cap);
    if(!guided || path.size()==1 || cap<3 || int(cat.size())==k)return path;
    auto logits=model.factor2(model.factor1({bits(t)/64.,pop(t)/40.,double(t%2),double(t%3)/2,double(t%5)/4,k/128.}),false);
    int first=int(max_element(logits.begin(),logits.end())-logits.begin());
    logits[first]=-1e20;
    int second=int(max_element(logits.begin(),logits.end())-logits.begin());
    int n=int(cat.size())-k,start=pick(n),tries=0;
    for(int j=0;j<min(n,2300) && tries<84;++j){
        auto s=cat[k+(start+j)%n];
        V a=s.z;
        int bin=(bits(a)-1)/8;
        if(a<2 || a>=t || (bin!=first && bin!=second))continue;
        ++tries;++proposals;
        for(V q:{t/a,t/a+1}){
            if(Wide(q)*a>p.limit)continue;
            V z=q*a,r=z>t?z-t:t-z;
            int limit=path.empty()?cap:int(path.size());
            Graph trial{s};
            if(!small(q,trial) || int(trial.size())+1+(r>0)>limit)continue;
            if(r && !small(r,trial))continue;
            trial.push_back({z,a,q,'*'});
            if(r)trial.push_back({t,z,r,z>t?'-':'+'});
            if(int(trial.size())<limit || (int(trial.size())==limit && (path.empty() || pick(3)==0))){
                ++changedPath;path=std::move(trial);
            }
        }
    }
    return path;
}
struct Individual{
    Graph g;
    Info info;
    V sig=0;
    Individual(const Puzzle& p, Graph graph):g(std::move(graph)),info(p,g){
        for(auto s:g)sig^=s.z*0x9e3779b97f4a7c15ULL+(s.z>>11);
    }
};
// Crossover charges the combined dependencies of a random set of donor targets
// once. Each parent's order is topological. The first producer wins duplicates.
Graph cross(Agent& a,const Individual& mom,const Individual& dad){
    Set keep=a.goals,other;
    int count=min(int(keep.size())-1,2+a.pick(11));
    while(int(other.size())<count){
        V x=a.p.goal[a.pick(int(a.p.goal.size()))];keep.erase(x);other.insert(x);
    }
    auto g=trim(mom.g,keep);Set seen;
    for(auto s:g)seen.insert(s.z);
    for(auto s:trim(dad.g,other))if(seen.insert(s.z).second)g.push_back(s);
    return trim(g,a.goals);
}
#ifdef WITH_HYPERWALK
#include "hybrid.hpp"
#endif
Program Agent::solve(double seconds){
    bool mature=initial.size()<=p.goal.size()*7;
    bool refined=mode=="refined";
    bool hybrid=mode=="hybrid" || (refined && mature);
#ifdef WITH_HYPERWALK
    Explorer explorer;
#else
    if(hybrid)throw runtime_error("compile with WITH_HYPERWALK");
#endif
    auto t0=Clock::now();
    const bool randOnly=mode=="random",cheap=mode=="heuristic";
    const bool popMode=refined || hybrid || mode=="pop" || mode=="neural" || mode=="graph" || mode=="rl";
    const bool useNet=refined || mode=="neural" || mode=="graph" || mode=="rl";
    const bool graph=mode=="graph" || mode=="rl";
    const bool policy=mode=="rl";
    if(!randOnly && !cheap)model.read(refined && mature);
    Program answer=initial;
    Graph start=trim(p.trace(initial),goals);
    Individual original(p,start),champion=original;
    vector<Individual> pool;pool.reserve(33);pool.push_back(original);
    int crosses=0,kept=0,pruned=0,evictions=0,cycles=0,top=1,collisions=0;
    int masks=0;
    // Online softmax policy gradient. Three contexts describe the incumbent's
    // density. Actions select a neighborhood policy or a second parent.
    double theta[3][5]={};int plays[5]={};double returns[5]={};
    double baseline[3]={};
    auto elapsed=[&](){return chrono::duration<double>(Clock::now()-t0).count();};
    while(elapsed()<seconds && goals.size()>=2 && start.size()>=5){
        ++cycles;
        int parent=(!popMode || pick(3))?0:pick(int(pool.size()));
        if(!popMode && !pick(14))pool[0]=champion;
        auto& src=pool[parent];
        bool cold=(cycles<=3 || !pick(60)) && champion.g.size()>p.goal.size()*7;
        int ctx=src.g.size()>goals.size()*7?0:src.g.size()>goals.size()*5?1:2;
        double probs[5]={};int action=0;
        if(policy && !cold){
            double mass=0;
            for(int i=0;i<5;++i)if(i!=4 || pool.size()>1)mass+=probs[i]=exp(theta[ctx][i]);
            double u=pick(1000000)*1e-6;
            for(double& x:probs)x/=mass;
            for(int i=0;i<5;++i){u-=probs[i];if(u<=0){action=i;break;}}
            ++plays[action];
        }else if(popMode && pool.size()>1 && !pick(8))action=4;
        guided=useNet && (!policy || action==2 || action==3);
        Graph g;
        Program witness;
#ifdef WITH_HYPERWALK
        if(hybrid && !cold && cycles%(refined?3:4)==0){
            const Graph* mate=nullptr;
            if(pool.size()>1 && !pick(3)){
                mate=&pool[(parent+1+pick(int(pool.size())-1))%int(pool.size())].g;
                ++crosses;
            }
            witness=explorer.walk(*this,src.g,mate,min(refined?.18:.095,seconds-elapsed()));
            if(!witness.empty())g=p.trace(witness);
        }else
#endif
        if(cold)g=restart();
        else if(action==4 && pool.size()>1){
            ++crosses;
            int other=(parent+1+pick(int(pool.size())-1))%int(pool.size());
            g=cross(*this,src,pool[other]);
        }else{
            Plan best;
            double high=-1e20;
            int width=randOnly?1:(refined && mature?24:10);
            for(int j=0;j<width;++j){
                auto plan=propose(src.g,src.info,policy && action==3?12:6);
                if(plan.cost<5)continue;
                double merit=(cheap || (policy && action==1))?plan.f[18]:randOnly?0:model.rank(plan.f);
                if(merit>high || (!pick(30) && !randOnly)){high=merit;best=std::move(plan);}
            }
            if(!best.order.empty()){
                ++masks;
                g=mutate(src.g,src.info,best);
            }
        }
        int parentLen=int(src.g.size()),bestLen=int(answer.size());
        double reward=0;
        auto assess=[&](){
            if(g.empty() || int(g.size())>bestLen+3)return;
            if(witness.empty() && (cold || action==4 || champion.g.size()>p.goal.size()*7 || !pick(6)))g=share(g);
            if(!changed(g,src.info))return;
            if(int(g.size())>bestLen+(popMode?3:2))return;
            if(!popMode && int(g.size())>parentLen && pick(7))return;
            Individual child(p,std::move(g));
            for(auto& b:pool)if(b.sig==child.sig){++collisions;return;}
            if(graph && int(child.g.size())>=bestLen && model.scheduleScore(child.g,goals)<model.threshold && pick(5)){++pruned;return;}
            auto prog=witness.empty()?schedule(child.g):witness;
            if(prog.empty())return;
            ++legal;
            p.trace(prog);
            int len=int(prog.size());
            bool win=len<bestLen && changed(child.g,original.info);
            if(len<bestLen && !win)return;
            reward=win?1.+min(5,bestLen-len):len<parentLen?.50:len==parentLen?.24:.06;
            if(win){
                ++improved;answer=prog;champion=child;
                cerr<<elapsed()<<"="<<len<<" ";
            }
            ++kept;
            if(!popMode){pool[0]=std::move(child);return;}
            if(win){
                pool.erase(remove_if(pool.begin(),pool.end(),[&](auto& b){return int(b.g.size())>len+3;}),pool.end());
                pool.insert(pool.begin(),std::move(child));
            }else pool.push_back(std::move(child));
            if(pool.size()>32){
                // Preserve the champion. Evict costly near-duplicates first.
                double worst=-1;int id=1;
                for(int r=0;r<8;++r){
                    int i=1+pick(int(pool.size())-1);
                    int unique=0;
                    for(auto s:pool[i].g)unique+=!champion.info.known.count(s.z);
                    double bad=10.*pool[i].g.size()-min(24,unique)+pick(6);
                    if(bad>worst)worst=bad,id=i;
                }
                pool.erase(pool.begin()+id);++evictions;
            }
            top=max(top,int(pool.size()));
        };
        assess();
        if(policy && !cold){
            double advantage=reward-baseline[ctx];
            for(int j=0;j<5;++j)theta[ctx][j]=clamp(theta[ctx][j]+.32*advantage*((j==action)-probs[j]),-2.,2.);
            baseline[ctx]+=.04*advantage;returns[action]+=reward;
        }
    }
#ifdef WITH_HYPERWALK
    cerr<<"walks="<<explorer.calls<<" allocated="<<explorer.allocated<<" ";
#endif
    cerr<<"cycles="<<cycles<<" peak_pop="<<top<<" cross="<<crosses<<" dedup="<<collisions
        <<" kept="<<kept<<" evict="<<evictions<<" factor="<<proposals<<" replacements="<<changedPath<<" screened="<<pruned;
    if(policy){cerr<<" actions=";for(int i=0;i<5;++i)cerr<<plays[i]<<":"<<returns[i]<<",";}
    cerr<<" ";
    return answer;
}
