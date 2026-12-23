// Search coupled target branches around a retained arithmetic graph.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using Value = std::uint64_t;

struct Recipe { char op; Value a, b, v; };
using Graph = std::vector<Recipe>;

struct Hash {
    std::size_t operator()(Value v) const {
        v = (v ^ (v >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
        v = (v ^ (v >> 27)) * UINT64_C(0x94d049bb133111eb);
        return v ^ (v >> 31);
    }
};
using Set = std::unordered_set<Value, Hash>;
using Bank = std::unordered_map<Value, Recipe, Hash>;
using Rng = std::mt19937_64;

struct ExactDivisor {
    unsigned bits;
    Value mask, inverse, max_quotient;

    explicit ExactDivisor(Value divisor)
        : bits(__builtin_ctzll(divisor)), mask((Value{1}<<bits)-1), inverse(1),
          max_quotient(std::numeric_limits<Value>::max()/(divisor>>bits)) {
        const Value odd=divisor>>bits;
        // Each iteration doubles the correct bits of the inverse modulo 2^64.
        for (int i=0;i<6;++i) inverse*=Value{2}-odd*inverse;
    }

    Value quotient(Value dividend) const {
        if (dividend&mask) return 0;
        const Value candidate=(dividend>>bits)*inverse;
        // An exact multiple has a quotient that can be multiplied back without overflow.
        return candidate<=max_quotient?candidate:0;
    }
};

template<class Visit>
void forward(Value a, Value b, Value limit, Visit visit) {
    if (a < b) std::swap(a,b);
    if (a <= limit-b) visit(Recipe{'+',a,b,a+b});
    if (b>1 && a <= limit/b) visit(Recipe{'*',a,b,a*b});
    if (a>b) visit(Recipe{'-',a,b,a-b});
    if (b>1 && a%b==0) visit(Recipe{'/',a,b,a/b});
}

template<class Visit>
void inverse(Value t, Value a, Value limit, Visit visit) {
    if (t>a) visit(Recipe{'+',a,t-a,t},t-a);
    if (a>t) visit(Recipe{'-',a,a-t,t},a-t);
    if (t<=limit-a) visit(Recipe{'-',t+a,a,t},t+a);
    if (a>1 && t%a==0) visit(Recipe{'*',a,t/a,t},t/a);
    if (a>1 && t<=limit/a) visit(Recipe{'/',t*a,a,t},t*a);
    if (t>1 && a%t==0) visit(Recipe{'/',a,a/t,t},a/t);
}

struct Totals {
    std::size_t groups=0, stages=0, exposed=0, shifts=0, probes=0;
    std::size_t candidates=0, completed=0, rewired=0;
    std::size_t material_rebuilds=0, cuts_searched=0;
    int best_gap=std::numeric_limits<int>::max();
};

struct Options {
    int shifts, factors, exposure, passes, rewrites;
    std::size_t budget, novelty;
};

struct Trial { Graph retained; std::vector<Value> targets; };

struct Puzzle {
    Value limit, seed;
    std::vector<Value> starts, targets;
    Graph original;
    std::vector<Bank> donors;
    std::vector<Trial> trials;
};

std::vector<Value> sorted_values(const Set& set) {
    std::vector<Value> values(set.begin(),set.end());
    std::sort(values.begin(),values.end());
    return values;
}

Graph prune(const Graph& sequence, const std::vector<Value>& targets) {
    Set needed(targets.begin(),targets.end());
    Graph out;
    for (auto it=sequence.rbegin();it!=sequence.rend();++it) {
        if (needed.erase(it->v)) {
            out.push_back(*it);
            needed.insert(it->a);
            needed.insert(it->b);
        }
    }
    std::reverse(out.begin(),out.end());
    return out;
}

bool reachable(const Graph& graph, const std::vector<Value>& starts,
               const std::vector<Value>& targets) {
    Set built(starts.begin(),starts.end());
    for (const auto& r:graph) {
        if (!built.count(r.a) || !built.count(r.b) || !built.insert(r.v).second) return false;
    }
    return std::all_of(targets.begin(),targets.end(),[&](Value v) { return built.count(v); });
}

class Catalog {
    Value limit;
    const Options& config;
    Set base;
    Bank one, two;
    std::vector<Value> values, factors, shifts;
    std::unordered_map<Value,int,Hash> exposure;

    int cost(Value x) const {
        if (!x || base.count(x)) return 0;
        if (one.count(x)) return 1;
        if (two.count(x)) return 2;
        return 100;
    }

public:
    Catalog(const Puzzle& puzzle,const Graph& graph,const std::vector<Value>& pending,
            const Options& opt,Rng& rng,Totals& stats,bool wide)
        : limit(puzzle.limit),config(opt),base(puzzle.starts.begin(),puzzle.starts.end()) {
        for (const auto& r:graph) base.insert(r.v);
        values=sorted_values(base);
        one.reserve(values.size()*values.size());
        for (std::size_t i=0;i<values.size();++i)
            for (std::size_t j=0;j<=i;++j)
                forward(values[i],values[j],limit,[&](const Recipe& r) {
                    if (!base.count(r.v) && r.v!=r.a && r.v!=r.b) one.emplace(r.v,r);
                });

        // Expose a value when it also admits an alternate recipe for an older vertex.
        if (wide || config.exposure) {
            for (Value output:values) for (Value a:values) {
                if (output==a) continue;
                inverse(output,a,limit,[&](const Recipe&,Value missing) {
                    const auto hit=one.find(missing);
                    if (hit!=one.end() && hit->second.a!=output && hit->second.b!=output)
                        ++exposure[missing];
                });
            }
        }
        std::vector<Value> exposed;
        for (auto [v,_]:exposure) exposed.push_back(v);
        std::sort(exposed.begin(),exposed.end(),[&](Value a,Value b) {
            return std::make_pair(-exposure.at(a),a)<std::make_pair(-exposure.at(b),b);
        });
        exposed.resize(std::min(exposed.size(),static_cast<std::size_t>(config.exposure)));
        stats.exposed+=exposed.size();

        std::vector<Value> lookup;
        lookup.reserve(one.size());
        for (auto [v,r]:one) if (r.op=='+' || r.op=='-') lookup.push_back(v);
        std::sort(lookup.begin(),lookup.end());
        std::shuffle(lookup.begin(),lookup.end(),rng);
        factors=values;
        factors.insert(factors.end(),exposed.begin(),exposed.end());
        const auto factor_draw=std::min(lookup.size(),static_cast<std::size_t>(config.factors));
        factors.insert(factors.end(),lookup.begin(),lookup.begin()+factor_draw);
        std::sort(factors.begin(),factors.end());
        factors.erase(std::unique(factors.begin(),factors.end()),factors.end());

        shifts=values;
        shifts.insert(shifts.end(),exposed.begin(),exposed.end());
        const auto offset_draw=std::min(lookup.size(),static_cast<std::size_t>(config.shifts));
        shifts.insert(shifts.end(),lookup.begin(),lookup.begin()+offset_draw);
        if (wide && shifts.size()<static_cast<std::size_t>(config.shifts)) {
            const std::size_t capacity=config.shifts-shifts.size();
            two.reserve(capacity);
            lookup.insert(lookup.begin(),exposed.begin(),exposed.end());
            for (Value v:lookup) {
                for (Value a:values) {
                    forward(v,a,limit,[&](const Recipe& r) {
                        if (two.size()<capacity && r.v!=r.a && r.v!=r.b &&
                            !base.count(r.v) && !one.count(r.v)) two.emplace(r.v,r);
                    });
                }
                if (two.size()>=capacity) break;
            }
            for (auto [v,_]:two) shifts.push_back(v);
        }
        // Include every pending target as an explicit possible output only, not as an input.
        shifts.erase(std::remove_if(shifts.begin(),shifts.end(),[&](Value v) {
            return std::find(pending.begin(),pending.end(),v)!=pending.end();
        }),shifts.end());
        std::sort(shifts.begin(),shifts.end());
        shifts.erase(std::unique(shifts.begin(),shifts.end()),shifts.end());
        stats.shifts+=shifts.size();
    }

    bool add(Graph& plan,Value v) const {
        if (base.count(v) || std::any_of(plan.begin(),plan.end(),[&](const Recipe& r) {return r.v==v;}))
            return true;
        const Recipe* recipe=nullptr;
        if (auto it=one.find(v);it!=one.end()) recipe=&it->second;
        else if (auto it=two.find(v);it!=two.end()) recipe=&it->second;
        if (!recipe || !add(plan,recipe->a) || !add(plan,recipe->b)) return false;
        plan.push_back(*recipe);
        return true;
    }

    double merit(const Graph& plan) const {
        double score=plan.size();
        for (const auto& r:plan) {
            if (auto it=exposure.find(r.v);it!=exposure.end())
                score-=0.025*std::min(6,it->second);
        }
        return score;
    }

    Graph search(Value t,const std::vector<Value>& pending,const std::vector<Bank>& donors,
                 Rng& rng,Totals& stats,int variant,bool deep) const {
        Graph best;
        double score=1000.0;
        const auto offer=[&](Graph plan) {
            if (plan.empty() || plan.back().v!=t || plan.size()>18) return;
            std::unordered_set<Value,Hash> outputs;
            double reuse=0;
            for (const auto& r:plan) {
                if (!outputs.insert(r.v).second) return;
                if (r.v==t) continue;
                for (Value goal:pending) {
                    if (goal!=t && one.count(goal>r.v?goal-r.v:r.v-goal)) reuse+=0.12;
                    if (goal!=t && r.v>1 && goal%r.v==0 && one.count(goal/r.v)) reuse+=0.10;
                }
            }
            ++stats.candidates;
            const double price=merit(plan)-std::min(0.65,reuse)+
                               (variant ? 0.8*static_cast<double>(rng()%256)/256 : 0);
            if (price<score) { score=price; best=std::move(plan); }
        };
        {
            Graph plan;
            if (add(plan,t)) offer(std::move(plan));
        }
        if (score<=1.1) return best;

        const auto close=[&](Value a) {
            if (a==t) return;
            inverse(t,a,limit,[&](const Recipe& r,Value b) {
                if (b==t || cost(a)+cost(b)>std::min(17.0,score+2.0)) return;
                Graph plan;
                if (add(plan,a) && add(plan,b)) { plan.push_back(r); offer(std::move(plan)); }
            });
        };
        for (Value a:values) close(a);
        if (score>2.1) for (Value a:factors) if (!base.count(a)) close(a);

        // A donor contributes a complete cone, with already-built values as roots.
        for (const auto& donor:donors) {
            Graph plan;
            Set seen=base, active;
            const auto collect=[&](auto&& self,Value v)->bool {
                if (seen.count(v)) return true;
                if (plan.size()>18 || !active.insert(v).second) return false;
                auto it=donor.find(v);
                if (it==donor.end() || !self(self,it->second.a) || !self(self,it->second.b)) return false;
                seen.insert(v);
                active.erase(v);
                plan.push_back(it->second);
                return true;
            };
            if (collect(collect,t)) offer(std::move(plan));
        }
        if (score<=2.1 || (!deep && score<=3.1)) return best;

        // Shifted products: a modular test rejects most pairs before expanding recipes.
        for (Value p:factors) {
            if (p<2 || p>limit/2) continue;
            const ExactDivisor divisor(p);
            for (Value w:shifts) {
                if (w==t) continue;
                ++stats.probes;
                const Value diff=w>t?w-t:t-w;
                const std::array<Value,2> products{diff,t<=limit-w?t+w:0};
                for (std::size_t j=0;j<products.size();++j) {
                    const Value product=products[j];
                    const Value q=divisor.quotient(product);
                    if (q<2 || q==t || product==t || product==w) continue;
                    if (cost(p)+cost(q)+cost(w)>std::min(15.0,score+1.0)) continue;
                    Graph plan;
                    if (!add(plan,p) || !add(plan,q) || !add(plan,w)) continue;
                    if (std::any_of(plan.begin(),plan.end(),[&](auto r) {return r.v==t;})) continue;
                    if (!base.count(product) &&
                        !std::any_of(plan.begin(),plan.end(),[&](auto r) {return r.v==product;}))
                        plan.push_back({'*',p,q,product});
                    if (j) plan.push_back({'-',product,w,t});
                    else if (w>t) plan.push_back({'-',w,product,t});
                    else plan.push_back({'+',product,w,t});
                    offer(std::move(plan));
                }
            }
        }
        return best;
    }
};

std::size_t novel(const Graph& graph,const Set& old) {
    return std::count_if(graph.begin(),graph.end(),[&](const Recipe& r) {return !old.count(r.v);});
}

Graph target_closure(const Puzzle& p,const Bank& recipes) {
    Set built(p.starts.begin(),p.starts.end()), active;
    Graph schedule;
    const auto visit=[&](auto&& self,Value v)->bool {
        if (built.count(v)) return true;
        if (!active.insert(v).second) return false;
        const auto it=recipes.find(v);
        if (it==recipes.end() || !self(self,it->second.a) || !self(self,it->second.b)) return false;
        active.erase(v);
        built.insert(v);
        schedule.push_back(it->second);
        return true;
    };
    for (Value target:p.targets) if (!visit(visit,target)) return {};
    return schedule;
}

Graph reconcile(const Puzzle& p,const Graph& complete,const Options& opt,const Set& old_values,
                Rng& rng,Totals& stats,bool joint) {
    Graph best=prune(complete,p.targets);
    if (best.size()>p.original.size()+10 || !opt.rewrites) return best;
    Set pool(p.starts.begin(),p.starts.end());
    for (const auto& r:complete) pool.insert(r.v);
    const auto values=sorted_values(pool);
    std::unordered_map<Value,std::vector<Recipe>,Hash> recipes;
    for (const auto& r:complete) recipes[r.v].push_back(r);
    Graph bridges;
    for (std::size_t i=0;i<values.size();++i)
        for (std::size_t j=0;j<=i;++j)
            forward(values[i],values[j],p.limit,[&](const Recipe& r) {
                auto it=recipes.find(r.v);
                if (it==recipes.end() || r.v==r.a || r.v==r.b) return;
                if (it->second.size()<35) it->second.push_back(r);
                if (joint && old_values.count(r.v) &&
                    (!old_values.count(r.a) || !old_values.count(r.b))) bridges.push_back(r);
            });
    if (joint && !bridges.empty()) {
        Bank producers;
        for (const auto& r:complete) producers.emplace(r.v,r);
        std::shuffle(bridges.begin(),bridges.end(),rng);
        if (bridges.size()>384) bridges.resize(384);
        for (int pass=0;pass<opt.rewrites;++pass) {
            Set live;
            for (const auto& r:best) live.insert(r.v);
            std::size_t before=best.size();
            for (const Recipe& bridge:bridges) {
                if (!live.count(bridge.v)) continue;
                const Recipe prior=producers.at(bridge.v);
                producers.at(bridge.v)=bridge;
                auto candidate=target_closure(p,producers);
                if (!candidate.empty() && candidate.size()<best.size() &&
                    novel(candidate,old_values)>=opt.novelty) {
                    best=std::move(candidate);
                    ++stats.rewired;
                    live.clear();
                    for (const auto& r:best) live.insert(r.v);
                } else {
                    producers.at(bridge.v)=prior;
                }
            }
            if (best.size()==before) break;
        }
        if (opt.rewrites>=6 && best.size()>=p.original.size()) {
            // A shared intermediate can pay off only after changing both consumers.
            Set live;
            for (const auto& r:best) live.insert(r.v);
            std::vector<Recipe> close_bridges;
            for (const Recipe& first:bridges) {
                if (!live.count(first.v)) continue;
                const Recipe prior=producers.at(first.v);
                producers.at(first.v)=first;
                const Graph candidate=target_closure(p,producers);
                producers.at(first.v)=prior;
                if (!candidate.empty() && candidate.size()<=best.size()+1) close_bridges.push_back(first);
                if (close_bridges.size()==48) break;
            }
            for (const Recipe& first:close_bridges) {
                const Recipe prior=producers.at(first.v);
                producers.at(first.v)=first;
                for (const Recipe& second:bridges) {
                    if (second.v==first.v || !live.count(second.v)) continue;
                    const bool shared_a=!old_values.count(first.a) && (first.a==second.a || first.a==second.b);
                    const bool shared_b=!old_values.count(first.b) && (first.b==second.a || first.b==second.b);
                    if (!shared_a && !shared_b) continue;
                    const Recipe other=producers.at(second.v);
                    producers.at(second.v)=second;
                    Graph candidate=target_closure(p,producers);
                    if (!candidate.empty() && candidate.size()<best.size() &&
                        novel(candidate,old_values)>=opt.novelty) {
                        best=std::move(candidate);
                        ++stats.rewired;
                    }
                    producers.at(second.v)=other;
                }
                producers.at(first.v)=prior;
            }
        }
    }
    Set targets(p.targets.begin(),p.targets.end());
    for (int pass=0;pass<opt.rewrites;++pass) {
        // Both original and alternate producers compete under the same closure.
        // A producer is available only after both of its operands are reachable.
        std::unordered_map<Value,Set,Hash> support;
        for (Value v:p.starts) support.emplace(v,Set{});
        Graph reassembled;
        bool changed=true;
        while (changed && reassembled.size()<complete.size()) {
            changed=false;
            for (const auto& old:complete) {
                if (support.count(old.v)) continue;
                const Recipe* chosen=nullptr;
                double price=1e9;
                for (const auto& option:recipes.at(old.v)) {
                    auto a=support.find(option.a), b=support.find(option.b);
                    if (a==support.end() || b==support.end()) continue;
                    std::size_t union_size=a->second.size();
                    for (Value v:b->second) union_size+=!a->second.count(v);
                    const double candidate=union_size+static_cast<double>(rng()%256)/64;
                    if (candidate<price) { price=candidate; chosen=&option; }
                }
                if (!chosen) continue;
                auto operands=support.at(chosen->a);
                const auto& right=support.at(chosen->b);
                operands.insert(right.begin(),right.end());
                operands.insert(chosen->v);
                support.emplace(chosen->v,std::move(operands));
                reassembled.push_back(*chosen);
                changed=true;
            }
        }
        if (std::any_of(targets.begin(),targets.end(),[&](Value t) {return !support.count(t);}))
            continue;
        Graph pruned=prune(reassembled,p.targets);
        if (pruned.size()<best.size() && novel(pruned,old_values)>=opt.novelty) {
            best=std::move(pruned);
            ++stats.rewired;
        }
    }
    return best;
}

std::vector<Graph> search(const Puzzle& p,const Options& opt,Totals& stats) {
    Rng rng(p.seed);
    Set old(p.starts.begin(),p.starts.end());
    for (const auto& r:p.original) old.insert(r.v);
    std::vector<Graph> winners;
    for (const auto& trial:p.trials) {
        ++stats.groups;
        bool completed_cut=false;
        for (int variant=0;variant<opt.passes;++variant) {
            Graph graph=trial.retained;
            auto pending=trial.targets;
            if (variant) std::shuffle(pending.begin(),pending.end(),rng);
            while (!pending.empty() && graph.size()+pending.size()<opt.budget) {
                ++stats.stages;
                const bool wide=(pending.size()<=2 && variant%3!=0);
                Catalog catalog(p,graph,pending,opt,rng,stats,wide);
                Graph next;
                double price=1e9;
                for (std::size_t i=0;i<pending.size();++i) {
                    Graph plan=catalog.search(pending[i],pending,p.donors,rng,stats,variant,wide);
                    if (plan.empty()) continue;
                    const double score=catalog.merit(plan)+(variant ? (variant==2 ? 2.0 : 0.65)*i : 0.0);
                    if (score<price) { price=score; next=std::move(plan); }
                }
                if (next.empty()) break;
                graph.insert(graph.end(),next.begin(),next.end());
                pending.erase(std::remove_if(pending.begin(),pending.end(),[&](Value t) {
                    return std::any_of(next.begin(),next.end(),[&](const Recipe& r) {return r.v==t;});
                }),pending.end());
            }
            if (!pending.empty()) continue;
            completed_cut=true;
            ++stats.completed;
            if (novel(graph,old)<opt.novelty || graph.size()>p.original.size()+12) continue;
            ++stats.material_rebuilds;
            Graph final=reconcile(p,graph,opt,old,rng,stats,opt.shifts>2800);
            if (novel(final,old)>=opt.novelty)
                stats.best_gap=std::min(stats.best_gap,static_cast<int>(final.size())-static_cast<int>(p.original.size()));
            if (final.size()<p.original.size() && novel(final,old)>=opt.novelty &&
                reachable(final,p.starts,p.targets)) {
                winners.push_back(std::move(final));
                std::stable_sort(winners.begin(),winners.end(),[](const Graph& a,const Graph& b) {
                    return a.size()<b.size();
                });
                if (winners.size()>16) winners.pop_back();
            }
        }
        stats.cuts_searched+=completed_cut;
    }
    return winners;
}

Graph read_graph(std::istream& input) {
    int count;
    if (!(input>>count) || count<0 || count>4096) throw std::runtime_error("invalid graph length");
    Graph graph;
    for (int i=0;i<count;++i) {
        Recipe r;
        if (!(input>>r.op>>r.a>>r.b>>r.v)) throw std::runtime_error("incomplete graph recipe");
        graph.push_back(r);
    }
    return graph;
}

int main() {
    Puzzle p;
    Options opt;
    std::size_t starts, targets, donors, trials;
    if (!(std::cin>>p.limit>>p.seed>>starts>>targets>>donors>>trials>>opt.shifts>>
          opt.factors>>opt.exposure>>opt.passes>>opt.rewrites>>opt.budget>>opt.novelty)) return 2;
    p.starts.resize(starts);
    p.targets.resize(targets);
    for (auto& v:p.starts) if (!(std::cin>>v)) return 2;
    for (auto& v:p.targets) if (!(std::cin>>v)) return 2;
    p.original=read_graph(std::cin);
    for (std::size_t i=0;i<donors;++i) {
        p.donors.emplace_back();
        for (const auto& r:read_graph(std::cin)) p.donors.back().emplace(r.v,r);
    }
    for (std::size_t i=0;i<trials;++i) {
        Trial trial;
        std::size_t n;
        if (!(std::cin>>n)) return 2;
        trial.targets.resize(n);
        for (auto& v:trial.targets) if (!(std::cin>>v)) return 2;
        trial.retained=read_graph(std::cin);
        if (!reachable(trial.retained,p.starts,{})) return 2;
        p.trials.push_back(std::move(trial));
    }
    Totals stats;
    const auto wins=search(p,opt,stats);
    std::cout<<stats.groups<<' '<<stats.stages<<' '<<stats.exposed<<' '<<stats.shifts<<' '
             <<stats.probes<<' '<<stats.candidates<<' '<<stats.completed<<' '<<stats.rewired<<' '
             <<wins.size()<<' '<<stats.material_rebuilds<<' '<<stats.cuts_searched<<' '
             <<(stats.best_gap==std::numeric_limits<int>::max()?999:stats.best_gap)<<'\n';
    for (const auto& graph:wins) {
        std::cout<<graph.size()<<'\n';
        for (const auto& r:graph) std::cout<<r.op<<' '<<r.a<<' '<<r.b<<' '<<r.v<<'\n';
    }
}
