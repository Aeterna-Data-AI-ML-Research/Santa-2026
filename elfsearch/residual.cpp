// Multi-target residual reconstruction for Santa 2026. Single-threaded, no donor bank.
// Input and result use the public P / R convention so the same harness can run HYPERWALK.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;
using V = uint64_t;
using Wide = __uint128_t;
using Clock = chrono::steady_clock;
struct Step { V z,a,b; char op; };
struct Ins { char op; int a,b,d; };
using Graph = vector<Step>;
using Program = vector<Ins>;
using Set = unordered_set<V>;
using Index = unordered_map<V,int>;
struct Puzzle {
    string id;
    vector<V> start, goal;
    V limit;
    int regs;
    V eval(char op,V a,V b) const {
        Wide v=0;
        if(op=='+') v=Wide(a)+b;
        if(op=='-' && a>b) v=a-b;
        if(op=='*') v=Wide(a)*b;
        if(op=='/' && b && a%b==0) v=a/b;
        if(!a || !b || !v || v>limit) throw runtime_error("illegal arithmetic");
        return V(v);
    }
    Graph trace(const Program& prog) const {
        vector<V> r=start; r.resize(regs);
        Graph g; Set seen(start.begin(),start.end());
        for(auto [op,i,j,d]:prog){
            V a=r.at(i), b=r.at(j), z=eval(op,a,b);
            r.at(d)=z;
            if(seen.insert(z).second) g.push_back({z,a,b,op});
        }
        for(V t:goal) if(!seen.count(t)) throw runtime_error("missing goal");
        return g;
    }
};
// Backward slice of the whole computation. A shared subgraph is charged once.
Graph trim(const Graph& g, Set keep){
    Graph out;
    for(auto it=g.rbegin();it!=g.rend();++it) if(keep.erase(it->z)){
        out.push_back(*it); keep.insert(it->a); keep.insert(it->b);
    }
    reverse(out.begin(),out.end());
    return out;
}
struct Search {
    Puzzle p;
    mt19937_64 rng;
    Set goals;
    int attempts=0, cuts=0, complete=0, scheduled=0, freshStarts=0, coldBest=0;
    int pick(int n){return int(rng()%n);}
    // A compact direct probe table stores the cheapest known zero/one-operation
    // expression for each positive integer. Generation tags avoid clearing it.
    struct Slot { V key; int id,epoch; };
    vector<Slot> table;
    vector<Step> cat;
    int epoch=0,k=0;
    Search(Puzzle puzzle,V seed):p(puzzle),rng(seed),goals(p.goal.begin(),p.goal.end()){}
    size_t pos(V v) const {
        v^=v>>29; v*=0x9e3779b97f4a7c15ULL; v^=v>>32;
        return v&(table.size()-1);
    }
    int get(V x) const {
        for(size_t i=pos(x);table[i].epoch==epoch;i=(i+1)&(table.size()-1))
            if(table[i].key==x) return table[i].id;
        return -1;
    }
    void put(Step s){
        size_t i=pos(s.z);
        for(;table[i].epoch==epoch;i=(i+1)&(table.size()-1))
            if(table[i].key==s.z) return;
        table[i]={s.z,int(cat.size()),epoch};
        cat.push_back(s);
    }
    void index(const vector<V>& values){
        size_t n=values.size();
        size_t cap=1024; while(cap<6*n*(n+1)) cap*=2;
        if(table.size()<cap) table.resize(cap);
        ++epoch; cat.clear();
        for(V x:values) put({x,0,0,0});
        k=int(cat.size());
        for(int i=0;i<k;++i) for(int j=0;j<=i;++j){
            V a=cat[i].z,b=cat[j].z;
            if(a<b) swap(a,b);
            if(a<=p.limit-b) put({a+b,a,b,'+'});
            if(a>b) put({a-b,a,b,'-'});
            if(Wide(a)*b<=p.limit) put({a*b,a,b,'*'});
            if(a%b==0) put({a/b,a,b,'/'});
        }
    }
    // Reverse with one retained operand, then look up the other exactly.
    bool two(V t,Graph& path){
        if(int id=get(t);id>=0){if(id>=k) path.push_back(cat[id]);return true;}
        auto probe=[&](V x,V a,V b,char op){
            int id=get(x); if(id<0) return false;
            if(id>=k) path.push_back(cat[id]);
            path.push_back({t,a,b,op});return true;
        };
        int j=pick(k);
        for(int i=0;i<k;++i){
            if(++j==k) j=0;
            V a=cat[j].z;
            if(t>a && probe(t-a,a,t-a,'+')) return true;
            if(a>t && probe(a-t,a,a-t,'-')) return true;
            if(t<=p.limit-a && probe(t+a,t+a,a,'-')) return true;
            if(a>1 && t%a==0 && probe(t/a,a,t/a,'*')) return true;
            if(a>1 && Wide(t)*a<=p.limit && probe(t*a,t*a,a,'/')) return true;
            if(a>t && a%t==0 && probe(a/t,a,a/t,'/')) return true;
        }
        return false;
    }
    // Split a difficult quotient or residual into a product and signed offset.
    bool small(V t,Graph& path){
        if(two(t,path)) return true;
        int begin=pick(k);
        for(int i=0;i<k;++i){
            V a=cat[(i+begin)%k].z;
            if(a<2 || a>=t) continue;
            for(V q:{t/a,t/a+1}){
                if(Wide(q)*a>p.limit) continue;
                V product=q*a;
                V r=product>t?product-t:t-product;
                int iq=get(q),ir=get(r);
                if(iq<0 || (r && ir<0)) continue;
                if(iq>=k) path.push_back(cat[iq]);
                if(ir>=k) path.push_back(cat[ir]);
                path.push_back({product,a,q,'*'});
                if(r) path.push_back({t,product,r,product>t?'-':'+'});
                return true;
            }
        }
        return false;
    }
    // Probe both sides of t = a*q +/- r. Favor candidates reusing retained
    // values. A cheap bound skips unpromising branches before the second lookup.
    Graph grow(V t,int maxCost){
        Graph path,best;
        if(two(t,path)) return path;
        int ties=0;
        auto offer=[&](V a,V q,int id,bool deep){
            if(!q || Wide(a)*q>p.limit) return;
            V z=a*q, r=t>z?t-z:z-t;
            int fixed=(id>=k)+1+(r!=0);
            if(fixed>maxCost) return;
            path.clear();
            if(id>=k) path.push_back(cat[id]);
            int iq=get(q), ir=r?get(r):0;
            int lo=fixed+(iq<0?2:iq>=k)+(ir<0?2:ir>=k);
            if(lo>maxCost || (!deep && iq<0 && ir<0)) return;
            if(iq<0){ if(!(deep?small(q,path):two(q,path))) return; }
            else if(iq>=k) path.push_back(cat[iq]);
            if(ir<0){ if(!(deep?small(r,path):two(r,path))) return; }
            else if(ir>=k) path.push_back(cat[ir]);
            path.push_back({z,a,q,'*'});
            if(r) path.push_back({t,z,r,t>z?'+':'-'});
            int cost=int(path.size());
            if(cost>maxCost) return;
            if(cost<maxCost) {ties=0;maxCost=cost;}
            if(!pick(++ties)) best=path;
        };
        int off=pick(k);
        for(int i=0;i<k;++i){
            int id=(i+off)%k; V a=cat[id].z;
            if(a<2 || a>=t) continue;
            offer(a,t/a,id,true);offer(a,t/a+1,id,true);
        }
        int n=int(cat.size())-k;
        if(n){
            int j=pick(n);
            for(int i=0;i<min(n,4500);++i){
                if(++j==n) j=0;
                V a=cat[k+j].z;
                if(a<2 || a>=t) continue;
                offer(a,t/a,k+j,i<180);offer(a,t/a+1,k+j,i<180);
            }
        }
        return best;
    }
    // Priority scheduling over exact dependencies. Try several target orders,
    // derive private branches just before use, and recycle dying inputs.
    Program schedule(const Graph& g){
        int s=int(p.start.size()),n=int(g.size())+s;
        Index ix;
        vector<int> a(n),b(n),uses(n);
        vector<vector<int>> children(n);
        for(int i=0;i<s;++i) ix[p.start[i]]=i;
        for(int i=s;i<n;++i){
            auto st=g[i-s];
            a[i]=ix.at(st.a);b[i]=ix.at(st.b);
            ++uses[a[i]];++uses[b[i]];
            children[a[i]].push_back(i);children[b[i]].push_back(i);
            ix[st.z]=i;
        }
        for(int trial=0;trial<12;++trial){
            vector<int> rem=uses,waiting(n,2),reg(n,-1),ready,free,priority(n,n);
            vector<int> sinks;
            for(int i=s;i<n;++i) if(!uses[i]) sinks.push_back(i);
            if(trial>1) shuffle(sinks.begin(),sinks.end(),rng);
            int tick=0;
            auto visit=[&](auto&& self,int x)->void{
                if(x<s || priority[x]!=n) return;
                bool rev=trial>1 && pick(2);
                self(self,rev?b[x]:a[x]);self(self,rev?a[x]:b[x]);
                priority[x]=tick++;
            };
            for(int x:sinks) visit(visit,x);
            auto done=[&](int i){for(int y:children[i]) if(!--waiting[y]) ready.push_back(y);};
            for(int i=0;i<p.regs;++i){
                if(i<s){done(i); reg[i]=i;}
                if(i>=s || !rem[i]) free.push_back(i);
            }
            Program out;
            while(!ready.empty()){
                int bi=-1,score=-10000000;
                for(int i=0;i<int(ready.size());++i){
                    int x=ready[i],l=a[x],r=b[x];
                    int released=(rem[l]==1+(l==r))+(r!=l && rem[r]==1);
                    if(!released && free.empty()) continue;
                    int sc=(released-(rem[x]>0))*(trial%3==0?2000:trial%3==1?24:0)
                          -(trial==0?x:priority[x]);
                    if(sc>score) score=sc,bi=i;
                }
                if(bi<0) break;
                int x=ready[bi];ready[bi]=ready.back();ready.pop_back();
                int l=a[x],r=b[x];
                if(!--rem[l]) free.push_back(reg[l]);
                if(!--rem[r]) free.push_back(reg[r]);
                reg[x]=free.back();
                if(rem[x]) free.pop_back();
                out.push_back({g[x-s].op,reg[l],reg[r],reg[x]});
                done(x);
            }
            if(out.size()==g.size()) return out;
        }
        return {};
    }
    // Cold restart. Construct a multiscale dictionary using only the starts,
    // then roll a small window of fresh intermediates through the target list.
    // No best solution, puzzle constants or solver outputs are consulted here.
    Graph restart(){
        Graph g;
        Set have(p.start.begin(),p.start.end());
        vector<V> core=p.start;
        auto add=[&](Step s){
            if(have.insert(s.z).second) {g.push_back(s);core.push_back(s.z);}
        };
        V x=core.front();
        add({1,x,x,'/'});
        if(p.limit>=2) add({2,1,1,'+'});
        int goal=min(26+pick(11),p.regs-9);
        for(int trial=0;trial<500 && int(core.size())<goal;++trial){
            V a=core[pick(int(core.size()))],b=core[pick(int(core.size()))];
            if(a<b) swap(a,b);
            int bits=4+int(core.size())*19/goal;
            V hi=min(p.limit,V(1)<<bits);
            if(pick(3) && Wide(a)*b<=hi) add({a*b,a,b,'*'});
            else if(pick(2) && a+b<=hi) add({a+b,a,b,'+'});
            else if(a>b && a-b<=hi) add({a-b,a,b,'-'});
        }
        vector<V> targets=p.goal;
        sort(targets.begin(),targets.end());
        for(int i=0;i<int(targets.size());++i) swap(targets[i],targets[i+pick(min(5,int(targets.size())-i))]);
        int fixed=int(g.size());
        for(V t:targets){
            if(have.count(t)) continue;
            vector<V> pool=core;
            int window=max(0,p.regs-9-int(core.size()));
            for(int i=int(g.size())-1;i>=fixed && window>0;--i,--window) pool.push_back(g[i].z);
            index(pool);
            Graph path=grow(t,12);
            if(path.empty()){
                // Split once more when neither signed remainder fits the shallow index.
                for(int i=0;i<16 && path.empty();++i){
                    V a=pool[pick(int(pool.size()))];
                    if(a<8 || a>=t) continue;
                    V q=t/a,r=t%a;
                    Graph rest;
                    if(r && !small(r,rest)) continue;
                    Graph lead=grow(q,11);
                    if(lead.empty()) continue;
                    path=lead;
                    path.insert(path.end(),rest.begin(),rest.end());
                    path.push_back({q*a,q,a,'*'});
                    if(r) path.push_back({t,q*a,r,'+'});
                }
            }
            if(path.empty()) return {};
            for(auto st:path) if(have.insert(st.z).second) g.push_back(st);
        }
        return trim(g,goals);
    }
    Graph rebuild(const Graph& old){
        // Select a batch of target branches. Backward slices
        // charge a helper to its last remaining consumer, including shared cones.
        vector<V> order=p.goal;
        shuffle(order.begin(),order.end(),rng);
        int count=min(int(order.size()),pick(2)?2:3+pick(4));
        Set keep=goals;
        for(int i=0;i<count;++i) keep.erase(order[i]);
        Graph g=trim(old,keep);
        int removed=int(old.size()-g.size());
        if(removed<6) return {};
        ++cuts;
        Set have(p.start.begin(),p.start.end());
        Index uses;
        for(auto st:g){have.insert(st.z);uses[st.a]++;uses[st.b]++;}
        int cap=pick(3)==0?55:pick(2)?93:175;
        // Some trials keep the most useful private prefix. The unpaid
        // suffixes of two or more targets still have to be built jointly.
        if(removed>=9 && pick(2)){
            int reserve=1+pick(removed/3);
            for(auto st:old) if(!have.count(st.z) && !goals.count(st.z)
                && have.count(st.a) && have.count(st.b)){
                g.push_back(st);have.insert(st.z);++uses[st.a];++uses[st.b];
                if(!--reserve) break;
            }
        }
        int need=0;
        for(int i=0;i<count;++i) need+=!have.count(order[i]);
        if(need<2) return {};
        for(int i=0;i<count;++i){
            V t=order[i]; if(have.count(t)) continue;
            vector<V> pool=p.start;
            vector<pair<int,V>> values;
            for(auto st:g){
                int sc=pick(22)+min(uses[st.z],6)*5+int(st.z<(1ULL<<27))*7;
                values.emplace_back(sc,st.z);
            }
            if(int(values.size())>cap){
                nth_element(values.begin(),values.begin()+cap,values.end(),greater<pair<int,V>>());
                values.resize(cap);
            }
            for(auto v:values) pool.push_back(v.second);
            index(pool);
            Graph add=grow(t,min(11,int(old.size())+2-int(g.size())));
            if(add.empty()) return {};
            for(auto st:add) if(have.insert(st.z).second){
                g.push_back(st);++uses[st.a];++uses[st.b];
            }
        }
        ++complete;
        return trim(g,goals);
    }
    // Reprice the entire surviving graph. Every edge points to earlier nodes,
    // so alternate producers can be selected in reverse without creating cycles.
    // Already needed arguments have zero incremental cost across all targets.
    Graph share(const Graph& g){
        vector<V> nodes=p.start;
        Index idx;
        for(auto st:g){idx[st.z]=int(nodes.size());nodes.push_back(st.z);}
        vector<Graph> options(nodes.size());
        for(int i=0;i<int(nodes.size());++i){
            for(int j=0;j<=i;++j){
                V x=nodes[i],y=nodes[j]; if(x<y) swap(x,y);
                auto save=[&](V z,char op){
                    auto hit=idx.find(z);
                    if(hit!=idx.end() && hit->second>i)
                        options[hit->second].push_back({z,x,y,op});
                };
                if(x<=p.limit-y) save(x+y,'+');
                if(x>y) save(x-y,'-');
                if(Wide(x)*y<=p.limit) save(x*y,'*');
                if(x%y==0) save(x/y,'/');
            }
        }
        Graph best=g;
        for(int round=0;round<4;++round){
            Set needed=goals;needed.insert(p.start.begin(),p.start.end());
            Graph built;
            for(int i=int(nodes.size())-1;i>=int(p.start.size());--i){
                if(!needed.count(nodes[i])) continue;
                Step use=g[i-p.start.size()];
                int low=100;
                for(auto s:options[i]){
                    int score=(!needed.count(s.a)+(!needed.count(s.b)&&s.a!=s.b))*12+pick(8);
                    if(score<low) low=score,use=s;
                }
                built.push_back(use);needed.insert(use.a);needed.insert(use.b);
            }
            if(built.size()<best.size()){
                reverse(built.begin(),built.end());best=std::move(built);
            }
        }
        return best;
    }
    Program run(Program base,double seconds){
        auto t0=Clock::now();
        Graph initial=p.trace(base),best=trim(initial,goals),cur=best;
        Set original; for(auto st:initial) original.insert(st.z);
        Program result=base;
        auto elapsed=[&](){return chrono::duration<double>(Clock::now()-t0).count();};
        while(elapsed()<seconds){
            ++attempts;
            if(!pick(14)) cur=best;
            bool cold=(attempts<=3 || !pick(60)) && best.size()>p.goal.size()*7;
            freshStarts+=cold;
            Graph next=cold?restart():rebuild(cur);
            if(next.empty() || next.size()>best.size()+2) continue;
            if(best.size()>p.goal.size()*7 || !pick(6)) next=share(next);
            Set prior;
            for(auto st:cur) prior.insert(st.z);
            int fresh=0;
            for(auto st:next) fresh+=!prior.count(st.z);
            if(fresh<2 || prior.size()+fresh<next.size()+5) continue;
            if(next.size()>cur.size() && pick(7)) continue;
            auto prog=schedule(next);
            if(prog.empty()) continue;
            ++scheduled;
            p.trace(prog);
            if(cold && (!coldBest || int(prog.size())<coldBest)) coldBest=int(prog.size());
            if(prog.size()<result.size()){
                int novel=0;
                for(auto st:next) novel+=!original.count(st.z);
                if(novel<2 || original.size()+novel<next.size()+5) continue;
                best=next; result=prog;
                cerr<<elapsed()<<"s="<<prog.size()<<" ";
            }
            cur=std::move(next);
        }
        cerr<<"attempts="<<attempts<<" cuts="<<cuts<<" rebuilt="<<complete
            <<" scheduled="<<scheduled<<" restarts="<<freshStarts<<" best_restart="<<coldBest<<"\n";
        return result;
    }
};
int main(int argc,char**argv){
    double seconds=10; V seed=0;
    for(int i=1;i<argc;i+=2){
        if(i+1>=argc) return 2;
        string key=argv[i];
        if(key=="--time") seconds=stod(argv[i+1]);
        else if(key=="--seed") seed=stoull(argv[i+1]);
        else return 2;
    }
    string tag;Puzzle p;int n;
    if(!(cin>>tag>>p.id>>n) || tag!="P") return 2;
    p.start.resize(n);for(auto& x:p.start) cin>>x;
    cin>>n;p.goal.resize(n);for(auto& x:p.goal) cin>>x;
    cin>>p.limit>>p.regs>>n;Program prog(n);
    for(auto& x:prog) cin>>x.op>>x.a>>x.b>>x.d;
    auto result=Search(p,seed).run(prog,seconds);
    cout<<"R "<<p.id<<" "<<n<<" "<<result.size()<<"\n";
    for(auto x:result) cout<<x.op<<" "<<x.a<<" "<<x.b<<" "<<x.d<<"\n";
}
