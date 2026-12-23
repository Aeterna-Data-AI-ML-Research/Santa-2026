// Standalone construction on a physical register file. No portfolio input.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

using Value = std::uint64_t;
using Wide = __uint128_t;

struct Recipe {
    Value a, b, v;
    char op;
};

struct Plan {
    std::vector<Recipe> steps;
    int quotient_depth = 0;
    bool completion = false;
};

struct TraceStep {
    int a, b, dest;
    Value v;
    char op;
    int depth;
    bool seed, evicted, reload, completion;
};

int bits(Value v) { return v ? 64 - __builtin_clzll(v) : 0; }

std::uint64_t mix(std::uint64_t value) {
    value ^= value >> 30;
    value *= UINT64_C(0xbf58476d1ce4e5b9);
    value ^= value >> 27;
    value *= UINT64_C(0x94d049bb133111eb);
    return value ^ (value >> 31);
}

template<class Visit>
void forward(Value a, Value b, Value limit, Visit visit) {
    if (a < b) std::swap(a,b);
    if (a <= limit-b) visit(Recipe{a,b,a+b,'+'});
    if (b>1 && Wide(a)*b<=limit) visit(Recipe{a,b,a*b,'*'});
    if (a>b) visit(Recipe{a,b,a-b,'-'});
    if (b>1 && a%b==0) visit(Recipe{a,b,a/b,'/'});
}

template<class Visit>
void inverse(Value target, Value a, Value limit, Visit visit) {
    if (target>a) visit(Recipe{a,target-a,target,'+'},target-a);
    if (a>target) visit(Recipe{a,a-target,target,'-'},a-target);
    if (target<=limit-a) visit(Recipe{target+a,a,target,'-'},target+a);
    if (a>1 && target%a==0) visit(Recipe{a,target/a,target,'*'},target/a);
    if (target>1 && a%target==0) visit(Recipe{a,a/target,target,'/'},a/target);
    if (a>1 && Wide(target)*a<=limit) visit(Recipe{target*a,a,target,'/'},target*a);
}

class FlatIndex {
    struct Item { Value key=0; std::uint32_t index=0; };
    std::vector<Item> table;
    std::size_t mask;

public:
    std::vector<Recipe> recipes;

    explicit FlatIndex(unsigned log_size) : table(std::size_t(1)<<log_size), mask(table.size()-1) {}

    const Recipe* find(Value key) const {
        if (!key) return nullptr;
        for (std::size_t i=mix(key)&mask; table[i].key; i=(i+1)&mask)
            if (table[i].key==key) return &recipes[table[i].index];
        return nullptr;
    }

    void insert(const Recipe& recipe) {
        if (recipes.size()*4>=table.size()*3)
            throw std::runtime_error("flat reachability table capacity exceeded");
        std::size_t i=mix(recipe.v)&mask;
        while (table[i].key && table[i].key!=recipe.v) i=(i+1)&mask;
        if (!table[i].key) {
            table[i]={recipe.v,static_cast<std::uint32_t>(recipes.size())};
            recipes.push_back(recipe);
        }
    }
};

class RegisterFile {
public:
    std::array<Value,48> slots{};
    std::unordered_map<Value,int> position;
    std::unordered_set<Value> protected_values, seen;
    std::vector<TraceStep> instructions;
    Value limit;
    int capacity;

    RegisterFile(const std::vector<Value>& starts, Value cap, int registers)
        : limit(cap), capacity(registers) {
        for (std::size_t i=0;i<starts.size();++i) {
            slots[i]=starts[i];
            position.emplace(starts[i],i);
            seen.insert(starts[i]);
        }
    }

    // AUDIT eviction policy
    int destination(const std::unordered_map<Value,int>& pending,
                    const std::unordered_map<Value,int>& demand,
                    const std::vector<Value>& remaining) const {
        int best=-1;
        int merit=std::numeric_limits<int>::max();
        for (int reg=0;reg<capacity;++reg) {
            const Value v=slots[reg];
            if (!v) return reg;
            if (protected_values.count(v) ||
                (pending.count(v) && pending.at(v))) continue;
            int score=8*(demand.count(v)?demand.at(v):0);
            if (v>1) {
                for (Value t:remaining) {
                    if (t==v) continue;
                    score+=4*(t%v==0);
                    const Value r=t%v;
                    score+=std::min(r,v-r)<32;
                    score+=std::abs(bits(v)-bits(t)/2)<=3;
                }
            }
            if (score<merit) { merit=score; best=reg; }
        }
        if (best<0) throw std::runtime_error("all physical registers are protected or needed");
        return best;
    }

    // AUDIT physical instruction emitter
    void execute(const Plan& plan, bool seed, const std::unordered_map<Value,int>& demand,
                 const std::vector<Value>& remaining) {
        std::unordered_map<Value,int> pending;
        for (const auto& r:plan.steps) { ++pending[r.a]; ++pending[r.b]; }
        for (const auto& r:plan.steps) {
            if (!position.count(r.a) || !position.count(r.b))
                throw std::runtime_error("emitter operand has no physical register");
            const int a=position.at(r.a), b=position.at(r.b);
            --pending[r.a];
            --pending[r.b];
            if (position.count(r.v)) continue;
            const int dest=destination(pending,demand,remaining);
            Wide signed_result=0;
            if (r.op=='+') signed_result=Wide(slots[a])+slots[b];
            else if (r.op=='*') signed_result=Wide(slots[a])*slots[b];
            else if (r.op=='-' && slots[a]>slots[b]) signed_result=slots[a]-slots[b];
            else if (r.op=='/' && slots[b] && slots[a]%slots[b]==0) signed_result=slots[a]/slots[b];
            if (!signed_result || signed_result!=r.v || signed_result>limit)
                throw std::runtime_error("emitter found an illegal arithmetic instruction");
            const bool evicted=slots[dest]!=0;
            const bool reload=seen.count(r.v);
            const auto old=position.find(slots[dest]);
            if (old!=position.end() && old->second==dest) position.erase(old);
            instructions.push_back({a,b,dest,r.v,r.op,plan.quotient_depth,seed,evicted,reload,
                                    plan.completion});
            slots[dest]=r.v;
            position.emplace(r.v,dest);
            seen.insert(r.v);
        }
    }
};

class Planner {
    const RegisterFile& regs;
    FlatIndex one{14};
    std::optional<FlatIndex> two;
    std::vector<Value> roots, pool, divisors;
    std::unordered_set<Value> root_set;
    bool expanded=false;
    bool full;
    std::unordered_map<Value,Plan> completion_cache;
    std::array<std::unordered_map<Value,Plan>,4> short_cache;

    bool known(const Plan& plan, Value value) const {
        if (root_set.count(value)) return true;
        return std::any_of(plan.steps.begin(),plan.steps.end(),
                           [&](const Recipe& r) { return r.v==value; });
    }

    void append(Plan& into,const Recipe& recipe) const {
        if (!known(into,recipe.v)) into.steps.push_back(recipe);
    }

    void merge(Plan& into,const Plan& from) const {
        for (const auto& r:from.steps) append(into,r);
        into.quotient_depth=std::max(into.quotient_depth,from.quotient_depth);
        into.completion=into.completion || from.completion;
    }

    int cost(Value v, bool allow_two=true) const {
        if (!v || root_set.count(v)) return 0;
        if (one.find(v)) return 1;
        if (allow_two && expanded && two->find(v)) return 2;
        return 1000;
    }

    bool add_atom(Plan& plan, Value v, bool allow_two=true) const {
        if (!v || known(plan,v)) return true;
        const Recipe* r=one.find(v);
        if (r) { append(plan,*r); return true; }
        if (!allow_two || !expanded || !(r=two->find(v))) return false;
        if (!add_atom(plan,r->a,false) || !add_atom(plan,r->b,false))
            throw std::runtime_error("two-step catalogue has an unreachable operand");
        append(plan,*r);
        return true;
    }

    void expand() {
        if (expanded || !full) return;
        unsigned size=10;
        const std::size_t bound=6*(roots.size()+1)*one.recipes.size();
        while ((std::size_t(1)<<size)<bound) ++size;
        two.emplace(size);
        for (const auto& input:one.recipes) {
            for (Value root:roots) {
                forward(input.v,root,regs.limit,[&](const Recipe& r) {
                    if (!root_set.count(r.v) && !one.find(r.v)) two->insert(r);
                });
            }
            forward(input.v,input.v,regs.limit,[&](const Recipe& r) {
                if (!root_set.count(r.v) && !one.find(r.v)) two->insert(r);
            });
        }
        expanded=true;
    }

    Plan direct(Value v) const {
        Plan plan;
        if (add_atom(plan,v,false)) return plan;
        auto offer=[&](const Recipe& close,Value sub) {
            if (sub==v || !one.find(sub)) return;
            Plan trial;
            add_atom(trial,sub,false);
            append(trial,close);
            if (plan.steps.empty() || trial.steps.size()<plan.steps.size()) plan=std::move(trial);
        };
        for (Value a:roots) inverse(v,a,regs.limit,offer);
        if (v%2==0) offer({v/2,v/2,v,'+'},v/2);
        Value square=static_cast<Value>(std::sqrt(static_cast<long double>(v)));
        while (Wide(square+1)*(square+1)<=v) ++square;
        while (Wide(square)*square>v) --square;
        if (Wide(square)*square==v) offer({square,square,v,'*'},square);
        return plan;
    }

    Plan shallow(Value target) const {
        Plan best;
        if (add_atom(best,target)) return best;
        auto offer=[&](const Recipe& closing,Value partner) {
            if (partner==target || cost(closing.a)+cost(closing.b)>=1000) return;
            Plan trial;
            if (add_atom(trial,closing.a) && add_atom(trial,closing.b)) {
                append(trial,closing);
                if (best.steps.empty() || trial.steps.size()<best.steps.size()) best=std::move(trial);
            }
        };
        for (Value a:pool) {
            if (a!=target) inverse(target,a,regs.limit,offer);
            if (best.steps.size()==3) break;
        }
        return best;
    }

    // AUDIT free-divisor congruence and nearest factor search
    template<class Product, class Recurse>
    void scan_congruences(Value target, int neighbors, Product product, Recurse recurse) const {
        for (Value x:divisors) {
            const Value floor_q=target/x;
            const Value mod=target%x;
            const Value q=floor_q+(mod>=x-mod);
            if (q>=2 && Wide(x)*q<=regs.limit) {
                const Value p=x*q;
                const Value r=p>target?p-target:target-p;
                if (r!=target && cost(r)<1000) {
                    if (cost(q)<1000) product(x,q,p,r);
                    else recurse(x,q,p,r);
                }
            }
            if (neighbors==0) continue;
            const auto center=std::lower_bound(pool.begin(),pool.end(),floor_q);
            const std::size_t at=center-pool.begin();
            const std::size_t from=at>static_cast<std::size_t>(neighbors)?at-neighbors:0;
            const std::size_t to=std::min(pool.size(),at+neighbors+1);
            for (std::size_t i=from;i<to;++i) {
                const Value y=pool[i];
                if (y<2 || Wide(x)*y>regs.limit) continue;
                const Value p=x*y;
                const Value r=p>target?p-target:target-p;
                if (r!=target && cost(r)<1000) product(x,y,p,r);
            }
        }
    }

    void finish_product(Plan& plan,Value target,Value x,Value q,Value p,Value r) const {
        append(plan,{x,q,p,'*'});
        if (r) append(plan,{p,r,target,p>target?'-':'+'});
    }

    Plan short_product(Value target,int recursion) {
        auto& cache=short_cache[recursion];
        if (auto it=cache.find(target); it!=cache.end()) return it->second;
        Plan best;
        if (add_atom(best,target)) return best;
        auto product=[&](Value x,Value q,Value p,Value r) {
            const int estimate=cost(x)+cost(q)+cost(r)+1+(r!=0);
            if (estimate>5 || (!best.steps.empty() && estimate>static_cast<int>(best.steps.size())+1))
                return;
            Plan trial;
            if (add_atom(trial,x) && add_atom(trial,q) && add_atom(trial,r)) {
                finish_product(trial,target,x,q,p,r);
                trial.quotient_depth=1;
                if (best.steps.empty() || trial.steps.size()<best.steps.size()) best=std::move(trial);
            }
        };
        struct Split { Value x,q,p,r; int price; };
        std::vector<Split> follow;
        auto recurse=[&](Value x,Value q,Value p,Value r) {
            const int price=cost(x)+cost(r)+1+(r!=0);
            if (recursion>0 && price<=3)
                follow.push_back({x,q,p,r,price});
        };
        scan_congruences(target,recursion==3?4:0,product,recurse);
        const std::size_t keep=std::min<std::size_t>(follow.size(),recursion==3?3:1);
        std::partial_sort(follow.begin(),follow.begin()+keep,follow.end(),[](const Split& a,const Split& b) {
            return std::make_tuple(a.price,bits(a.q),a.x,a.q)<std::make_tuple(b.price,bits(b.q),b.x,b.q);
        });
        for (std::size_t i=0;i<keep;++i) {
            const auto& s=follow[i];
            if (!best.steps.empty() && s.price+2>=static_cast<int>(best.steps.size())) continue;
            Plan inner=shallow(s.q);
            if ((inner.steps.empty() || inner.steps.size()>3) && recursion>1 && s.price<=2) {
                Plan nested=short_product(s.q,recursion-1);
                if (!nested.steps.empty() && (inner.steps.empty() || nested.steps.size()<inner.steps.size()))
                    inner=std::move(nested);
            }
            if (inner.steps.empty() || inner.steps.size()+s.price>6) continue;
            Plan trial;
            add_atom(trial,s.x);
            add_atom(trial,s.r);
            merge(trial,inner);
            finish_product(trial,target,s.x,s.q,s.p,s.r);
            trial.quotient_depth=std::max(1,1+inner.quotient_depth);
            if (trial.steps.size()<=5 && (best.steps.empty() || trial.steps.size()<best.steps.size()))
                best=std::move(trial);
        }
        cache.emplace(target,best);
        return best;
    }

    Plan complete(Value target) {
        Plan atomic;
        if (add_atom(atomic,target)) return atomic;
        if (auto old=completion_cache.find(target);old!=completion_cache.end()) return old->second;
        // Always choose a legal, state-dependent divisor and smaller children.
        // Dividing by the live value 2 provides a terminating last choice.
        Value bx=2,bq=target/2, bp=2*(target/2),br=target%2;
        int best_rank=std::numeric_limits<int>::max();
        const auto rate=[&](Value v) {
            int d=cost(v);
            return d<1000?6*d:12+bits(v);
        };
        std::vector<Value> choices=roots;
        const auto center=std::lower_bound(pool.begin(),pool.end(),
            static_cast<Value>(std::sqrt(static_cast<long double>(target))));
        for (int offset=-10;offset<=10;++offset) {
            auto at=(center-pool.begin())+offset;
            if (at>=0 && at<static_cast<decltype(at)>(pool.size())) choices.push_back(pool[at]);
        }
        for (Value x:choices) {
            if (x<2 || x>target/2) continue;
            const Value q0=target/x;
            for (Value q:{q0,q0+1}) {
                if (q>=target || Wide(x)*q>regs.limit) continue;
                const Value p=x*q;
                const Value r=p>target?p-target:target-p;
                if (r>=target) continue;
                const int rank=rate(x)+rate(q)+rate(r)+6*(r!=0)+bits(q);
                if (std::tie(rank,r,x)<std::tie(best_rank,br,bx)) {
                    best_rank=rank; bx=x; bq=q; bp=p; br=r;
                }
            }
        }
        if (target<4 || bx>=target || bq>=target || br>=target)
            throw std::runtime_error("mixed-divisor completion did not decrease");
        Plan plan;
        if (!add_atom(plan,bx)) throw std::runtime_error("selected divisor is not available");
        const Plan quotient=complete(bq);
        merge(plan,quotient);
        if (br) merge(plan,complete(br));
        finish_product(plan,target,bx,bq,bp,br);
        plan.quotient_depth=std::max(plan.quotient_depth,1+quotient.quotient_depth);
        plan.completion=true;
        completion_cache.emplace(target,plan);
        return plan;
    }

public:
    Planner(const RegisterFile& file,bool full_search)
        : regs(file),full(full_search) {
        for (auto [v,_]:regs.position) roots.push_back(v);
        std::sort(roots.begin(),roots.end());
        root_set.insert(roots.begin(),roots.end());
        for (std::size_t i=0;i<roots.size();++i)
            for (std::size_t j=0;j<=i;++j)
                forward(roots[i],roots[j],regs.limit,[&](const Recipe& r) {
                    if (!root_set.count(r.v)) one.insert(r);
                });
        pool=roots;
        for (const auto& r:one.recipes) pool.push_back(r.v);
        std::sort(pool.begin(),pool.end());
        divisors.assign(std::lower_bound(pool.begin(),pool.end(),Value(16)),pool.end());
    }

    std::vector<Plan> routes(const std::vector<Value>& remaining) {
        std::vector<Plan> plans;
        std::size_t minimum=std::numeric_limits<std::size_t>::max();
        for (Value target:remaining) {
            auto plan=direct(target);
            if (!plan.steps.empty()) minimum=std::min(minimum,plan.steps.size());
            plans.push_back(std::move(plan));
        }
        // A complete direct scan certifies the next marginal cost when it is <= 2.
        if (minimum<=2) return plans;
        for (std::size_t i=0;i<remaining.size();++i) {
            const Value t=remaining[i];
            Plan immediate=shallow(t);
            if (!immediate.steps.empty()) minimum=std::min(minimum,immediate.steps.size());
            plans[i]=std::move(immediate);
        }
        if (minimum==3) return plans;
        if (full) {
            expand();
            for (std::size_t i=0;i<remaining.size();++i) {
                Plan immediate=shallow(remaining[i]);
                if (!immediate.steps.empty()) {
                    minimum=std::min(minimum,immediate.steps.size());
                    plans[i]=std::move(immediate);
                }
            }
            if (minimum==3) return plans;
        }
        for (std::size_t i=0;i<remaining.size();++i) {
            const Value t=remaining[i];
            Plan product=short_product(t,full?3:0);
            if (!product.steps.empty() && (plans[i].steps.empty() ||
                                          product.steps.size()<plans[i].steps.size()))
                plans[i]=std::move(product);
            if (plans[i].steps.empty() || plans[i].steps.size()>4) {
                Plan guaranteed=complete(t);
                if (plans[i].steps.empty() || guaranteed.steps.size()<plans[i].steps.size())
                    plans[i]=std::move(guaranteed);
            }
        }
        return plans;
    }
};

void make_core(RegisterFile& regs,const std::vector<Value>& starts) {
    auto step=[&](Value a,Value b,Value v,char op) {
        if (v && v<=regs.limit && regs.position.count(a) && regs.position.count(b)) {
            regs.execute(Plan{{{a,b,v,op}}},true,{},{});
            regs.protected_values.insert(v);
        }
    };
    const Value initial=starts.front();
    step(initial,initial,1,'/');
    step(1,1,2,'+');
    step(2,1,3,'+');
    step(2,2,4,'*');
    step(4,2,8,'*');
    step(4,4,16,'*');
    step(16,4,64,'*');
    step(16,8,128,'*');
    step(16,16,256,'*');
    step(256,16,4096,'*');
    step(256,256,65536,'*');
    for (Value p=65536;Wide(p)*p<=regs.limit;p*=p) step(p,p,p*p,'*');
    // Preserve the starts with remaining utility as part of the small seed core.
    for (Value v:starts) {
        if (regs.protected_values.size()>=17) break;
        regs.protected_values.insert(v);
    }
}

std::vector<TraceStep> compact(const std::vector<TraceStep>& program,
                               const std::vector<Value>& starts,const std::vector<Value>& targets,
                               int registers) {
    std::array<int,48> writers{};
    writers.fill(-1);
    for (std::size_t i=0;i<starts.size();++i) writers[i]=-2-static_cast<int>(i);
    std::vector<std::pair<int,int>> reads;
    std::unordered_map<Value,int> first;
    for (Value value:starts) first.emplace(value,-1);
    for (std::size_t i=0;i<program.size();++i) {
        const auto& r=program[i];
        reads.emplace_back(writers[r.a],writers[r.b]);
        writers[r.dest]=static_cast<int>(i);
        first.emplace(r.v,static_cast<int>(i));
    }
    std::vector<bool> keep(program.size());
    std::vector<int> demand;
    for (Value value:targets) demand.push_back(first.at(value));
    while (!demand.empty()) {
        const int id=demand.back();
        demand.pop_back();
        if (id<0 || keep[id]) continue;
        keep[id]=true;
        demand.push_back(reads[id].first);
        demand.push_back(reads[id].second);
    }
    // The input trace already fits the machine. Renumber live ranges in the
    // same instruction order after removing dead writes; no DAG is scheduled here.
    std::unordered_map<int,int> uses,location;
    for (std::size_t i=0;i<program.size();++i) if (keep[i]) {
        ++uses[reads[i].first];
        ++uses[reads[i].second];
    }
    std::array<bool,48> busy{};
    for (std::size_t i=0;i<starts.size();++i) {
        const int id=-2-static_cast<int>(i);
        if (uses[id]) { busy[i]=true; location[id]=i; }
    }
    std::vector<TraceStep> out;
    for (std::size_t i=0;i<program.size();++i) if (keep[i]) {
        TraceStep step=program[i];
        const auto [a,b]=reads[i];
        step.a=location.at(a);
        step.b=location.at(b);
        for (int id:{a,b}) if (!--uses[id]) busy[location[id]]=false;
        int dest=0;
        while (dest<registers && busy[dest]) ++dest;
        if (dest==registers) throw std::runtime_error("valid trace could not be compacted in order");
        step.dest=dest;
        if (uses[i]) { location[i]=dest; busy[dest]=true; }
        out.push_back(step);
    }
    return out;
}

int main(int argc,char** argv) {
    const bool gate=argc==2 && std::string(argv[1])=="--gate";
    if (argc!=1 && !gate) throw std::runtime_error("unknown option");
    Value limit, seed;
    int registers,nstarts,ntargets;
    if (!(std::cin>>limit>>registers>>nstarts>>ntargets>>seed) ||
        registers!=48 || nstarts<1 || nstarts>17 || ntargets<1)
        throw std::runtime_error("invalid standalone puzzle header");
    std::vector<Value> starts(nstarts), targets(ntargets);
    for (auto& value:starts) if (!(std::cin>>value) || !value || value>limit)
        throw std::runtime_error("invalid starting value");
    for (auto& value:targets) if (!(std::cin>>value) || !value || value>limit)
        throw std::runtime_error("invalid target value");
    std::sort(targets.begin(),targets.end());
    targets.erase(std::unique(targets.begin(),targets.end()),targets.end());
    RegisterFile regs(starts,limit,registers);
    make_core(regs,starts);
    std::vector<Value> remaining=targets;
    while (!remaining.empty()) {
        remaining.erase(std::remove_if(remaining.begin(),remaining.end(),
            [&](Value v) { return regs.seen.count(v); }),remaining.end());
        if (remaining.empty()) break;
        Planner planner(regs,!gate);
        auto plans=planner.routes(remaining);
        std::unordered_map<Value,int> demand;
        for (const auto& plan:plans) {
            std::unordered_set<Value> vals;
            for (auto r:plan.steps) { vals.insert(r.a); vals.insert(r.b); vals.insert(r.v); }
            for (Value v:vals) ++demand[v];
        }
        std::size_t selected=plans.size();
        double score=std::numeric_limits<double>::infinity();
        for (std::size_t i=0;i<plans.size();++i) {
            const auto& plan=plans[i];
            if (plan.steps.empty()) continue;
            double reuse=0;
            for (const auto& step:plan.steps) reuse+=std::min(4,demand[step.v]-1);
            const double rank=plan.steps.size()-std::min(0.4,0.012*reuse)-
                0.0005*bits(remaining[i])+0.0001*(mix(remaining[i]+seed)%31);
            if (rank<score) { selected=i; score=rank; }
        }
        if (selected==plans.size()) throw std::runtime_error("no legal plan covers a remaining target");
        regs.execute(plans[selected],false,demand,remaining);
        if (!regs.seen.count(remaining[selected]))
            throw std::runtime_error("plan did not produce its requested target");
        if (regs.instructions.size()>4096) throw std::runtime_error("instruction limit exceeded");
    }
    const auto program=compact(regs.instructions,starts,targets,registers);
    int core=0,reloads=0,evictions=0,raw_evictions=0,completion=0;
    std::array<int,8> depth{};
    for (const auto& s:regs.instructions) raw_evictions+=s.evicted;
    for (const auto& s:program) {
        core+=s.seed;
        reloads+=s.reload;
        evictions+=s.evicted;
        completion+=s.completion;
        if (!s.seed) ++depth[std::min<std::size_t>(depth.size()-1,s.depth)];
    }
    std::cout<<program.size()<<' '<<regs.instructions.size()<<' '<<core<<' '<<evictions
             <<' '<<raw_evictions<<' '<<reloads<<' '<<completion;
    for (int count:depth) std::cout<<' '<<count;
    std::cout<<'\n';
    for (const auto& s:program) std::cout<<s.op<<' '<<s.a<<' '<<s.b<<' '<<s.dest<<'\n';
}
