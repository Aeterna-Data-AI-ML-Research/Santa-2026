// Uses the workspace v21 solver as a library. No external search code.
#include "v21_core.hpp"
#include <fstream>
#include <sstream>
#include <map>
using Vec=vector<double>;
static int bits(V x){ return x ? 64-__builtin_clzll(x) : 0; }
static int pop(V x){return __builtin_popcountll(x);}
struct Plan{
    V mask=0;
    vector<V> order;
    Vec f;
    int cap, reserve, cost;
};
struct Info {
    vector<V> mask;
    Index uses;
    Set known;
    vector<int> end;
    int pressure=0;
    Info(const Puzzle& p,const Graph& g){
        unordered_map<V,V> reach;
        Index last;
        for(int j=0;j<int(p.goal.size());++j) reach[p.goal[j]]|=V(1)<<j;
        for(int i=0;i<int(g.size());++i){
            auto s=g[i];known.insert(s.z);
            for(V x:{s.a,s.b}){++uses[x];last[x]=i;}
        }
        mask.resize(g.size());end.resize(g.size());
        vector<int> delta(g.size()+1,0);
        for(int i=int(g.size())-1;i>=0;--i){
            auto s=g[i];mask[i]=reach[s.z];reach[s.a]|=mask[i];reach[s.b]|=mask[i];
            end[i]=max(i,last[s.z]);
            if(end[i]>i){++delta[i];--delta[end[i]];}
        }
        int active=0;
        for(int x:delta){active+=x;pressure=max(pressure,active);}
    }
};
// An operator is specified before reconstruction. No outcome enters its features.
struct Agent:Search{
    using Search::Search;
    int tried=0, rebuilt=0, legal=0, improved=0;
    bool collecting=false;
    vector<int> factors;
    Plan propose(const Graph& g,const Info& info,int maxGroup=6){
        Plan a{};
        int n=int(p.goal.size());
        if(n<2) return a;
        int count=min(n,pick(3)?2+pick(min(3,maxGroup-1)):2+pick(maxGroup-1));
        while(pop(a.mask)<count){
            int id=pick(n);
            if(a.mask>>id&1) continue;
            a.mask|=V(1)<<id;a.order.push_back(p.goal[id]);
        }
        a.cap=array<int,3>{38,62,98}[pick(3)];
        int shared=0,len=0,low=0,muls=0,depth=0,internal=0,span=0;
        for(int i=0;i<int(g.size());++i){
            V m=info.mask[i]; if(!(m&a.mask))continue;
            if(m&~a.mask){++shared;continue;}
            ++len;internal+=pop(m)>1;span+=info.end[i]-i;low+=bits(g[i].z)<17;
            muls+=g[i].op=='*';depth=max(depth,bits(g[i].z));
        }
        int lo=64,hi=0,tot=0,fac=0;
        for(V t:a.order){
            int b=bits(t);lo=min(lo,b);hi=max(hi,b);tot+=b;
            for(int f:{2,3,5,7,11,13,17,19})fac+=t%f==0;
        }
        a.reserve=(len>8 && pick(3)==0)?1+pick(len/3):0;
        a.cost=len-a.reserve;
        a.f={double(g.size()),double(n),double(count),double(len),double(a.reserve),double(a.cap),
             double(lo),double(hi),double(tot),double(fac),double(shared),double(internal),
             double(low),double(muls),double(span),double(depth),double(info.pressure),
             double(a.cost)/count,a.cost-0.13*tot,double(g.size())/n,double(bits(a.order.front()))};
        return a;
    }
    // Raw node features and operand links allow a learned message passing layer.
    void dumpGraph(const Graph& g){
        Index pos;
        for(int i=0;i<int(g.size());++i){
            auto s=g[i];
            cout<<bits(s.z)<<','<<(s.op=='*')<<','<<goals.count(s.z)<<','<<pos[s.a]<<','<<pos[s.b]<<';';
            pos[s.z]=i+1;
        }
    }
    Graph generate(V t,int cap);
    Graph mutate(const Graph& old,const Info& info,Plan& plan){
        ++tried;
        Graph g;Set have(p.start.begin(),p.start.end());
        Index uses;
        auto put=[&](Step s){
            if(have.insert(s.z).second){g.push_back(s);++uses[s.a];++uses[s.b];}
        };
        for(int i=0;i<int(old.size());++i) if(info.mask[i]&~plan.mask) put(old[i]);
        int reserve=plan.reserve;
        for(auto s:old) if(reserve && !goals.count(s.z) && !have.count(s.z)
                && have.count(s.a) && have.count(s.b)){put(s);--reserve;}
        int missing=0;
        for(V t:plan.order) missing+=!have.count(t);
        if(missing<2)return {};
        for(auto t:plan.order){
            if(have.count(t)) continue;
            vector<pair<int,V>> values;
            for(auto s:g)values.emplace_back(pick(24)+min(uses[s.z],5)*5+7*(s.z<(1ULL<<27)),s.z);
            if(int(values.size())>plan.cap){
                nth_element(values.begin(),values.begin()+plan.cap,values.end(),greater<pair<int,V>>());
                values.resize(plan.cap);
            }
            vector<V> pool=p.start;
            for(auto v:values)pool.push_back(v.second);
            index(pool);
            Graph path=generate(t,min(11,int(old.size())+3-int(g.size())));
            if(path.empty())return {};
            if(collecting){
                // Supervision from successful constructions, even when a later target fails.
                for(auto it=path.rbegin();it!=path.rend();++it)if(it->op=='*'){
                    factors.insert(factors.end(),{bits(t),pop(t),int(t%2),int(t%3),int(t%5),k,
                        int(path.size()),(bits(it->a)-1)/8});
                    break;
                }
            }
            for(auto s:path)put(s);
        }
        ++rebuilt;
        return trim(g,goals);
    }
    bool changed(const Graph& g,const Info& u){
        int added=0;
        for(auto s:g) added+=!u.known.count(s.z);
        return added>=2 && u.known.size()+added>=g.size()+5;
    }
    void collect(int n){
        collecting=true;
        Graph hist=trim(p.trace(initial),goals);
        Graph cold;
        for(int i=0;i<3 && cold.empty();++i){
            auto r=restart();if(r.empty())continue;
            auto z=schedule(r);if(!z.empty())cold=p.trace(z);
        }
        if(cold.empty())cold=hist;
        Info old(p,hist),weak(p,cold);
        for(int i=0;i<n;++i){
            bool w=i%2 && cold.size()!=hist.size();
            auto& base=w?cold:hist;auto& info=w?weak:old;
            auto a=propose(base,info);
            if(a.cost<5){--i;continue;}
            factors.clear();
            auto start=Clock::now();
            auto graph=mutate(base,info,a);
            bool valid=false,ok=!graph.empty() && changed(graph,info);
            if(ok){
                auto prog=schedule(graph);
                if(!prog.empty()){p.trace(prog);valid=true;++legal;}
            }
            int gain=valid?int(base.size())-int(graph.size()):0;
            improved+=gain>0;
            auto us=chrono::duration_cast<chrono::microseconds>(Clock::now()-start).count();
            cout<<i<<'\t'<<w<<'\t'<<a.mask<<'\t'<<ok<<'\t'<<valid<<'\t'<<gain<<'\t'<<us<<'\t';
            for(auto x:a.f)cout<<x<<',';
            cout<<'\t';for(auto v:factors)cout<<v<<',';
            cout<<'\t';if(ok && (i%3==0 || gain>0))dumpGraph(graph);
            cout<<'\n';
        }
    }
    Program initial;
    string mode;
    Program solve(double);
};
#include "policy.hpp"
int main(int argc,char** argv){
    int count=0;V seed=0;double seconds=0;string mode;
    for(int i=1;i+1<argc;i+=2){
        string flag=argv[i];
        if(flag=="--mode")mode=argv[i+1];
        else if(flag=="--n")count=stoi(argv[i+1]);
        else if(flag=="--seed")seed=stoull(argv[i+1]);
        else if(flag=="--time")seconds=stod(argv[i+1]);
        else return 2;
    }
    Puzzle p;int n;string tag;
    if(!(cin>>tag>>p.id>>n)||tag!="P")return 2;
    p.start.resize(n);for(auto& v:p.start)cin>>v;
    cin>>n;p.goal.resize(n);for(auto& v:p.goal)cin>>v;
    cin>>p.limit>>p.regs>>n;Program prog(n);
    for(auto& s:prog)cin>>s.op>>s.a>>s.b>>s.d;
    if(!cin || p.goal.size()>63)return 2;
    Agent a(p,seed);a.mode=mode;a.initial=prog;
    if(count)a.collect(count);
    else{
        auto result=a.solve(seconds);p.trace(result);
        cout<<"R "<<p.id<<" "<<n<<" "<<result.size()<<"\n";
        for(auto s:result)cout<<s.op<<" "<<s.a<<" "<<s.b<<" "<<s.d<<"\n";
    }
    cerr<<"tried="<<a.tried<<" complete="<<a.rebuilt<<" valid="<<a.legal<<" better="<<a.improved<<"\n";
}
