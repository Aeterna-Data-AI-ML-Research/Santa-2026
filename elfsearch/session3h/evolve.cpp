// Three temperature replicas and delayed credit on fully scheduled Elf programs.
// The v22 controller includes Sefa Çiçek's HYPERWALK through hybrid.hpp.
#include "learn_core.hpp"
#include <deque>
using namespace std;
struct Member {
    Individual state;
    Program program;
    int fresh, slack;
    Vec features;
    Member(Agent& a,Program p,const Info& root):state(a.p,a.p.trace(p)),program(std::move(p)){
        int shared=0,wide=0,span=0,prod=0,anchors=0,fan=0;fresh=0;
        int n=state.g.size();
        for(int i=0;i<n;++i){
            auto s=state.g[i];int reach=pop(state.info.mask[i]);
            shared+=reach>=2;wide+=reach>=6;span+=state.info.end[i]-i;
            prod+=s.op=='*';anchors+=bits(s.z)<=22;fan+=state.info.uses[s.z]>=3;
            fresh+=!root.known.count(s.z);
        }
        slack=int(program.size())-int(root.known.size());
        features={1.,slack/3.,fresh/60.,state.info.pressure/48.,shared/90.,wide/50.,span/6000.,
                  prod/100.,anchors/100.,fan/30.,double(n)/200.,double(a.goals.size())/32.,
                  (slack*fresh)/180.,double(fresh>10),double(fresh>25),double(slack==0)};
    }
};
using Ptr=shared_ptr<Member>;
// Merge three complete value inventories. A parent contributes its next
// recipe only after all of its own predecessors have been visited. Duplicate
// values can therefore use the first available recipe without creating cycles.
// Search::share prices equivalent edges over this entire larger inventory.
Graph unionGraph(Agent& a,const Ptr& first,const Ptr& second,const Ptr& third){
    array<const Graph*,3> parent{&first->state.g,&second->state.g,&third->state.g};
    array<size_t,3> offset{};
    Graph out;Set known;
    int active=3;
    while(active){
        int ix=a.pick(active);
        auto& g=*parent[ix];
        for(int run=1+a.pick(9);run>0 && offset[ix]<g.size();--run){
            auto st=g[offset[ix]++];
            if(known.insert(st.z).second)out.push_back(st);
        }
        if(offset[ix]==g.size()){
            --active;parent[ix]=parent[active];offset[ix]=offset[active];
        }
    }
    return a.share(out);
}
// Whole-graph helper synthesis over the combined parents. For many suffix
// outputs, invert one arithmetic edge to find a common missing operand.
// Make that operand from the prefix, and force it into at least two different
// target dependency sets. Only the complete target closure is scheduled.
Graph synthesize(Agent& a,const Graph& original,long& found,long& used,bool pairs,long& pairsTried,long& pairsUsed,int incumbent){
    Graph g=trim(original,a.goals);
    int n=int(g.size());if(n<20)return g;
    Info info(a.p,g);
    int cut=8+a.pick(max(1,n*2/3-8));
    vector<V> values=a.p.start;
    for(int i=0;i<cut;++i)values.push_back(g[i].z);
    a.index(values);
    struct Edge {int i;Step step;};
    unordered_map<int,vector<Edge>> options;
    for(int i=cut;i<n;++i){
        V t=g[i].z;
        if(!info.mask[i])continue;
        auto probe=[&](V h,V u,V v,char op){
            int ix=a.get(h);
            if(ix<a.k || info.known.count(h))return;
            auto& edges=options[ix];
            if(edges.empty() || edges.back().i!=i)edges.push_back({i,{t,u,v,op}});
        };
        for(V x:values){
            if(t>x)probe(t-x,x,t-x,'+');
            if(x>t)probe(x-t,x,x-t,'-');
            if(t<=a.p.limit-x)probe(t+x,t+x,x,'-');
            if(x>1 && t%x==0)probe(t/x,x,t/x,'*');
            if(x>1 && Wide(t)*x<=a.p.limit)probe(t*x,t*x,x,'/');
            if(x>t && x%t==0)probe(x/t,x,x/t,'/');
        }
        values.push_back(t);
    }
    vector<pair<int,V>> eligible;
    Graph best;int quality=100000;
    for(auto& item:options){
        auto& edges=item.second;
        if(edges.size()<2)continue;
        V common=info.mask[edges[0].i],all=common;
        for(auto& e:edges){all|=info.mask[e.i];common&=info.mask[e.i];}
        if(all==common||pop(all)<2)continue;
        ++found;eligible.emplace_back(item.first,all);
        Graph rewrite=g;
        for(auto& e:edges)rewrite[e.i]=e.step;
        rewrite.insert(rewrite.begin()+cut,a.cat[item.first]);
        auto cand=trim(rewrite,a.goals);
        if(!any_of(cand.begin(),cand.end(),[&](auto s){return s.z==a.cat[item.first].z;}))continue;
        int uses=0;
        for(auto s:cand)uses+=s.a==a.cat[item.first].z||s.b==a.cat[item.first].z;
        if(uses<2)continue;
        int score=int(cand.size())*10+a.pick(14);
        if(score<quality){quality=score;best=std::move(cand);}
    }
    // Try correlated choices where two new shared values can retire the
    // same old ancestor. Recompute the entire target closure for every pair.
    if(pairs && eligible.size()>1 && (best.empty()||int(best.size())>=incumbent)){
        Graph winner;int bestScore=100000;
        for(int i=int(eligible.size());i>1;--i)
            swap(eligible[i-1],eligible[a.pick(i)]);
        int count=min(9,int(eligible.size()));
        for(int i=0;i<count;++i)for(int j=0;j<i;++j){
            auto [x,u]=eligible[i];auto [y,v]=eligible[j];
            if(pop(u|v)<3)continue;
            Graph rewrite=g;
            for(auto& e:options[x])rewrite[e.i]=e.step;
            for(auto& e:options[y])rewrite[e.i]=e.step;
            rewrite.insert(rewrite.begin()+cut,{a.cat[x],a.cat[y]});
            ++pairsTried;
            auto cand=trim(rewrite,a.goals);
            int nx=0,ny=0;
            for(const auto& s:cand){
                nx+=(s.a==a.cat[x].z || s.b==a.cat[x].z);
                ny+=(s.a==a.cat[y].z || s.b==a.cat[y].z);
            }
            if(nx<2||ny<2)continue;
            int score=int(cand.size())*10+a.pick(10);
            if(score<bestScore){bestScore=score;winner=std::move(cand);}
        }
        if(!winner.empty()&&int(winner.size())<=incumbent+2){
            ++pairsUsed;best=std::move(winner);
        }
    }
    if(best.empty())return g;
    ++used;
    return best;
}
struct Trace{Vec state;int len,best,novel;};
void printProgram(ostream& out,const Program& p){
    out<<p.size()<<"\n";
    for(auto s:p)out<<s.op<<' '<<s.a<<' '<<s.b<<' '<<s.d<<"\n";
}
Program readProgram(istream& f){
    int n;f>>n;Program p(n);
    for(auto& s:p)f>>s.op>>s.a>>s.b>>s.d;
    if(!f)throw runtime_error("Bad input");
    return p;
}
int main(int argc,char**argv){
    if(argc!=6)return 2;
    string mode=argv[1],dir=argv[4];double duration=stod(argv[2]);
    auto t0=Clock::now();
    auto elapsed=[&](){return chrono::duration<double>(Clock::now()-t0).count();};
    string tag;Puzzle p;int n;
    cin>>tag>>p.id>>n;
    if(tag!="P")return 3;
    p.start.resize(n);for(auto& x:p.start)cin>>x;
    cin>>n;p.goal.resize(n);for(auto& x:p.goal)cin>>x;
    cin>>p.limit>>p.regs;
    Program initial=readProgram(cin);
    Agent a(p,stoull(argv[3]));a.initial=initial;
    auto toss=[&](){return a.pick(1000000)*1e-6;};
    model.read(true);
    Vec weights(16,0.);ifstream mod(argv[5]);for(auto& v:weights)if(!(mod>>v))break;
    auto value=[&](const Ptr& h){return inner_product(weights.begin(),weights.end(),h->features.begin(),0.);};
    auto g=a.p.trace(initial);Info original(p,g);
    Ptr champ=make_shared<Member>(a,initial,original);
    vector<Ptr> pool{champ};Set visited{champ->state.sig};
    int incoming;cin>>incoming;
    for(int i=0;i<incoming;++i){
        auto m=make_shared<Member>(a,readProgram(cin),original);
        if(visited.insert(m->state.sig).second)pool.push_back(m);
        if(m->program.size()<champ->program.size())champ=m;
    }
    array<Ptr,3> chain={champ,pool.back(),pool[a.pick(pool.size())]};
    array<deque<Trace>,3> trace;
    double temp[]={.14,.62,2.25};
    ofstream examples(dir+"/credit.tsv");
    long moves=0,accept=0,exchanges=0,tests=0,mixed=0,large=0,failed=0,learned=0,credits=0,recoveries=0;
    int peak=int(pool.size()),largest=0;
    // Final comparison. Both arms synthesize new helpers, one also tests pairs.
    bool multi=mode=="deep"||mode=="neural";
    bool synth=multi;
    long pairsTried=0,pairsUsed=0,pairsValid=0,pairsShort=0;
    bool pairs=multi && (mt19937_64(stoull(argv[3])+117)()&1);
    long probes=0,hits=0,used=0,validHelper=0,shortHelper=0;
    long unions=0,competitive=0,distinct=0,shorter=0,newBest=0;
    Explorer walk;
    auto archive=[&](Ptr child){
        pool.push_back(child);
        if(pool.size()>32){
            // Favor distance to the nearest sampled inventory while preserving the minimum.
            int discard=-1;double high=-1e9;
            for(int r=0;r<10;++r){
                int i=a.pick(int(pool.size()));auto& s=pool[i];if(s==champ)continue;
                int other=(i+1+a.pick(int(pool.size()-1)))%int(pool.size());
                int distance=0;for(auto step:s->state.g)distance+=!pool[other]->state.info.known.count(step.z);
                double score=1.5*s->slack-.045*min(65,distance)-.025*min(60,s->fresh)+toss();
                if(score>high){high=score;discard=i;}
            }
            if(discard<0)discard=pool[0]==champ?1:0;
            pool.erase(pool.begin()+discard);
        }
        peak=max(peak,int(pool.size()));
    };
    auto feedback=[&](int j,const Ptr& child){
        auto& q=trace[j];
        for(auto& item:q){item.best=min(item.best,int(child->program.size()));item.novel=max(item.novel,child->fresh);}
        if(q.size()==6){
            auto& item=q.front();
            // Reward a later return to the live level and preserve a small exploration bonus.
            double y=2.*max(0,int(initial.size())-item.best)+.5*(item.len-item.best)
                    +.12*(item.best<=int(initial.size()))+.002*min(item.novel,55);
            for(double x:item.state)examples<<x<<'\t';
            examples<<y<<'\n';++credits;recoveries+=item.best<item.len;q.pop_front();
        }
        q.push_back({child->features,int(child->program.size()),int(child->program.size()),child->fresh});
    };
    // Only complete value graphs enter these replicas. No register windows are edited.
    while(elapsed()<duration){
        ++moves;int j=(moves-1)%3;
        if(moves%17==0){
            int x=a.pick(2);++tests;
            double ratio=(1./temp[x]-1./temp[x+1])*(chain[x]->slack-chain[x+1]->slack);
            if(ratio>=0 || toss()<exp(ratio)){
                swap(chain[x],chain[x+1]);swap(trace[x],trace[x+1]);++exchanges;
            }
        }
        if(moves%73==0){chain[0]=champ;trace[0].clear();}
        if(mode=="value" && pool.size()>2 && !a.pick(9)){
            Ptr leader=chain[j];double high=-1e9;
            for(int r=0;r<5;++r){
                Ptr v=pool[a.pick(pool.size())];double score=value(v)-.24*v->slack+.001*v->fresh+toss()*.05;
                if(score>high){high=score;leader=v;}
            }
            if(chain[j]!=leader){chain[j]=leader;trace[j].clear();++learned;}
        }
        auto old=chain[j];auto& src=old->state;
        auto mate=pool[a.pick(pool.size())];
        Program witness;
        Graph graph;
        bool deep=mode=="deep",neural=mode=="neural";
        bool merged=false,injected=false,paired=false;
        int action=a.pick(100);
        if(action<(deep?10:neural?6:mode=="hybrid"?78:52)){
            const Graph* partner=nullptr;
            if(mate!=old && a.pick(4)==0){partner=&mate->state.g;++mixed;}
            double budget=mode=="hybrid"?(.12+.38*toss()):(.065+.11*toss());
            witness=walk.walk(a,src.g,partner,min(duration-elapsed(),budget));
            if(witness.empty())continue;
            graph=a.p.trace(witness);
        }else if(multi && action>=66 && pool.size()>=3 && mate!=old){
            Ptr third=pool[a.pick(pool.size())];
            if(third==old||third==mate)third=champ;
            if(third==old||third==mate)continue;
            merged=true;++unions;
            graph=unionGraph(a,old,mate,third);
            if(synth && !a.pick(2) && graph.size()>=champ->program.size()){
                ++probes;
                long before=used;
                long priorPairs=pairsUsed;
                graph=synthesize(a,graph,hits,used,pairs,pairsTried,pairsUsed,int(champ->program.size()));
                paired=pairsUsed>priorPairs;
                if(paired && graph.size()<champ->program.size())++pairsShort;
                injected=used>before;
                if(injected && graph.size()<champ->program.size())++shortHelper;
            }
            if(graph.size()<=champ->program.size()+2)++competitive;
            if(graph.size()<champ->program.size())++shorter;
        }else if(action>=89 && mate!=old){
            ++mixed;graph=cross(a,src,mate->state);
        }else{
            guided=neural||deep||mode=="value";
            Plan choice;double high=-1e12;
            for(int r=0;r<(deep?32:10);++r){
                auto q=a.propose(src.g,src.info,deep?16:6);
                if(q.cost<5 || (deep && q.order.size()<6))continue;
                double merit=deep?q.f[18]+.25*q.f[11]+toss()*4:model.rank(q.f)+toss()*.2;
                if(merit>high){high=merit;choice=std::move(q);}
            }
            if(choice.order.empty())continue;
            if(deep){++large;choice.cap=130+a.pick(60);largest=max(largest,int(choice.order.size()));}
            graph=a.mutate(src.g,src.info,choice);
        }
        if(graph.empty()||graph.size()>champ->program.size()+5)continue;
        if(witness.empty()&&!merged&&(deep||!a.pick(5)))graph=a.share(graph);
        if(!a.changed(graph,src.info))continue;
        if(witness.empty())witness=a.schedule(graph);
        if(witness.empty()){++failed;continue;}
        auto child=make_shared<Member>(a,std::move(witness),original);
        if(!visited.insert(child->state.sig).second)continue;
        ++a.legal;if(merged)++distinct;if(injected)++validHelper;if(paired)++pairsValid;
        if(child->program.size()<champ->program.size()){
            if(!a.changed(child->state.g,original))continue;
            champ=child;++a.improved;if(merged)++newBest;
            ofstream best(dir+"/best.tmp");printProgram(best,champ->program);best.close();
            rename((dir+"/best.tmp").c_str(),(dir+"/best").c_str());
        }
        if(child->program.size()>champ->program.size()+4)continue;
        archive(child);
        double delta=child->slack-old->slack;
        if(mode=="value")delta-=.5*clamp(value(child)-value(old),-1.,1.);
        if(delta<=0||toss()<exp(-delta/temp[j])){
            chain[j]=child;++accept;
            feedback(j,child);
        }
    }
    // Save a few distinct, near-best witnesses for cross-job mixing and the Metal search.
    sort(pool.begin(),pool.end(),[](auto& x,auto& y){return x->slack-.014*min(60,x->fresh)<y->slack-.014*min(60,y->fresh);});
    ofstream bank(dir+"/bank");
    int saved=0;for(auto& h:pool)if(h->fresh>=2 && h->slack<=2 && ++saved<=5)printProgram(bank,h->program);
    cout<<"R "<<p.id<<" "<<initial.size()<<" ";printProgram(cout,champ->program);
    cerr<<"cycles="<<moves<<" tried="<<a.tried<<" complete="<<a.rebuilt<<" valid="<<a.legal<<" kept="<<accept
        <<" walks="<<walk.calls<<" allocated="<<walk.allocated<<" peak_pop="<<peak<<" exchange_tests="<<tests
        <<" exchanges="<<exchanges<<" cross="<<mixed<<" groups6to16="<<large<<" largest="<<largest
        <<" failed_schedule="<<failed<<" factor="<<proposals<<" replacements="<<changedPath<<" credits="<<credits
        <<" paired="<<int(pairs)<<" pairs_tried="<<pairsTried<<" pairs_used="<<pairsUsed
        <<" pairs_valid="<<pairsValid<<" pairs_short="<<pairsShort<<" helper_tries="<<probes<<" helper_hits="<<hits<<" helper_used="<<used
        <<" helper_valid="<<validHelper<<" helper_short="<<shortHelper<<" unions="<<unions<<" competitive="<<competitive
        <<" union_valid="<<distinct<<" union_shorter="<<shorter<<" union_best="<<newBest<<" recoveries="<<recoveries<<" picks="<<learned<<" better="<<a.improved<<"\n";
}
