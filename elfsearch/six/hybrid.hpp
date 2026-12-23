// Optional second experiment. Sefa Çiçek's unmodified HYPERWALK is compiled
// from the checksum-pinned external file. No historical donor programs.
#define main hw_original_cli
#define Puzzle HWInput
#include "hyperwalk.cpp"
#undef Puzzle
#undef main
// Rebuild a whole basin before testing the result against its parent. Try to
// schedule the best visited set, then an equally short or near-neutral child.
struct Explorer{
    HWInput q;
    unique_ptr<HyperWalk> w;
    int calls=0,allocated=0;
    Program walk(Agent& a,const Graph& g,const Graph* mate,double budget){
        if(g.size()+a.p.start.size()>470 || g.size()<8 || budget<=0)return {};
        if(!w){
            q.id=a.p.id;q.start=a.p.start;q.targets=a.p.goal;q.regs=a.p.regs;q.L=a.p.limit;
            w=make_unique<HyperWalk>(q,a.rng());
        }
        ++calls;
        vector<V> values;
        for(auto s:g)values.push_back(s.z);
        if(mate){
            Set seen(values.begin(),values.end());
            for(auto s:*mate)if(seen.insert(s.z).second)values.push_back(s.z);
        }
        if(values.size()+q.start.size()>=480)return {};
        w->loadSet(values);if(!w->closureOK(-1))return {};
        w->pruneAll(-1);
        w->best=w->cost();w->schedThresh=-1;w->verifiedBest=int(g.size());
        w->bestSet=w->curSet();w->feasSet=w->bestSet;
        w->pu0=a.pick(2)?.016:.004;w->pu1=.0003;w->chkEvery=320;
        w->deepP=.4;
        w->run(budget,.25,3,.60,.15,0);
        w->pruneAll(-1);
        if(w->best<w->cost())w->loadSet(w->bestSet);
        if(w->cost()>int(g.size())+2)return {};
        vector<array<int,4>> out;
        bool saved=w->cost()<int(g.size());
        if(!w->schedule(out,saved?5:2,saved?26000:2400,false) || !verifyProgExact(q,out))return {};
        Program result;
        for(auto s:out)result.push_back({char(s[0]),s[1],s[2],s[3]});
        ++allocated;
        return result;
    }
};
