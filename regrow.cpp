// Reconstruct large groups of targets using shared arithmetic recipes.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <mutex>
#include <numeric>
#include <optional>
#include <random>
#include <string>
#include <thread>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "factor_forest.hpp"

using Int = uint64_t;
using Random = std::mt19937_64;

struct Recipe {
    Int value, left, right;
    char op;
};

struct Instruction {
    char op;
    int left, right, dest;
};

using Program = std::vector<Recipe>;

struct Puzzle {
    std::string id;
    Int limit;
    int registers;
    std::vector<Int> starts, targets;
    std::vector<Program> donors;
};

template <class Callback>
void pair_results(Int a, Int b, Int limit, Callback callback) {
    if (a <= limit - b) callback(Recipe{a + b, a, b, '+'});
    if (a > 1 && b > 1 && a <= limit / b) callback(Recipe{a * b, a, b, '*'});
    if (a > b) callback(Recipe{a - b, a, b, '-'});
    if (b > a) callback(Recipe{b - a, b, a, '-'});
    if (b > 1 && a % b == 0) callback(Recipe{a / b, a, b, '/'});
    if (a > 1 && b > a && b % a == 0) callback(Recipe{b / a, b, a, '/'});
    if (a == b && a == 1) callback(Recipe{1, a, b, '*'});
}

// Enumerate possible partners of a when the desired output is target.
template <class Callback>
void invert(Int target, Int a, Int limit, Callback callback) {
    if (target > a) callback(Recipe{target, a, target - a, '+'});
    if (a > target) callback(Recipe{target, a, a - target, '-'});
    if (target <= limit - a) callback(Recipe{target, target + a, a, '-'});
    if (target % a == 0) callback(Recipe{target, a, target / a, '*'});
    if (target > 1 && a <= limit / target) callback(Recipe{target, target * a, a, '/'});
    if (a % target == 0) callback(Recipe{target, a, a / target, '/'});
}

struct Hash {
    size_t operator()(Int x) const {
        x ^= x >> 30;
        x *= 0xbf58476d1ce4e5b9ULL;
        x ^= x >> 27;
        return static_cast<size_t>(x);
    }
};

using Values = std::unordered_set<Int, Hash>;
using Recipes = std::unordered_map<Int, Recipe, Hash>;

std::vector<Instruction> schedule(const Puzzle& puzzle, const Program& program) {
    std::unordered_map<Int, int, Hash> uses, registers;
    std::vector<int> free_registers;
    for (const auto& step : program) {
        ++uses[step.left];
        ++uses[step.right];
    }
    for (int r = 0; r < puzzle.registers; ++r) {
        if (static_cast<size_t>(r) < puzzle.starts.size() && uses[puzzle.starts[r]]) {
            registers.emplace(puzzle.starts[r], r);
        } else {
            free_registers.push_back(r);
        }
    }
    std::vector<Instruction> result;
    for (const auto& [value, a, b, op] : program) {
        const auto left = registers.find(a);
        const auto right = registers.find(b);
        if (left == registers.end() || right == registers.end()) return {};
        const int ra = left->second;
        const int rb = right->second;
        if (!--uses[a]) free_registers.push_back(ra);
        if (!--uses[b]) free_registers.push_back(rb);
        if (free_registers.empty()) return {};
        const int dest = free_registers.back();
        if (uses[value]) {
            free_registers.pop_back();
            registers[value] = dest;
        }
        result.push_back({op, ra, rb, dest});
    }
    return result;
}

Program prune(const Puzzle& puzzle, const Program& full) {
    Program result;
    Values demand(puzzle.targets.begin(), puzzle.targets.end());
    for (auto it = full.rbegin(); it != full.rend(); ++it) {
        if (!demand.erase(it->value)) continue;
        result.push_back(*it);
        demand.insert(it->left);
        demand.insert(it->right);
    }
    std::reverse(result.begin(), result.end());
    return result;
}

std::vector<Program> reorder(const Puzzle& puzzle, const Program& original, Random& random) {
    // Try full-graph schedules with different priorities for retiring operands.
    const size_t n = original.size();
    std::unordered_map<Int, int, Hash> producers;
    for (size_t i = 0; i < n; ++i) producers.emplace(original[i].value, i);
    std::vector<std::vector<int>> users(n);
    std::vector<int> predecessors(n);
    for (size_t i = 0; i < n; ++i) {
        const auto& step = original[i];
        for (Int value : {step.left, step.right}) {
            if (auto producer = producers.find(value); producer != producers.end()) {
                users[producer->second].push_back(i);
                ++predecessors[i];
            }
        }
    }

    std::vector<Program> solutions;
    for (int attempt = 0; attempt < 40; ++attempt) {
        auto remaining = predecessors;
        std::unordered_map<Int, int, Hash> uses;
        for (const auto& step : original) {
            ++uses[step.left];
            ++uses[step.right];
        }
        std::vector<int> available, priority(n);
        int live = 0;
        for (Int start : puzzle.starts) live += uses[start] > 0;
        for (size_t i = 0; i < n; ++i) {
            if (!remaining[i]) available.push_back(i);
            priority[i] = attempt < 2 ? -static_cast<int>(i) : static_cast<int>(random() % 4096);
        }
        Program result;
        while (!available.empty()) {
            const auto rank = [&](int i) {
                const auto& r = original[i];
                const int dies = r.left == r.right ? uses[r.left] == 2
                    : (uses[r.left] == 1) + (uses[r.right] == 1);
                const int delta = (uses[r.value] > 0) - dies;
                const int blocked = live >= puzzle.registers && dies == 0;
                return std::make_tuple(blocked, attempt == 0 ? 0 : delta, -priority[i]);
            };
            auto next = std::min_element(available.begin(), available.end(),
                                         [&](int a, int b) { return rank(a) < rank(b); });
            const int node = *next;
            if (std::get<0>(rank(node))) break;
            *next = available.back();
            available.pop_back();
            const auto& step = original[node];
            live -= !--uses[step.left];
            live -= !--uses[step.right];
            live += uses[step.value] > 0;
            result.push_back(step);
            for (int user : users[node]) if (!--remaining[user]) available.push_back(user);
        }
        if (result.size() == n) {
            solutions.push_back(std::move(result));
            break;
        }
    }
    return solutions;
}

struct Route {
    Program steps;
    int target_count;
    bool joint_hub = false;
};

struct RebuildMetrics {
    size_t hub_searches = 0;
    size_t hub_bundles = 0;
    size_t hub_selections = 0;
};

struct Affine {
    Int multiplier;
    Recipe finishing;
};

class Regrow {
public:
    RebuildMetrics metrics;

    Regrow(const Puzzle& puzzle, size_t budget, Random& random, bool joint_hubs,
           bool force_hub, const factor_forest::Library* factor_library)
        : puzzle(puzzle), budget(budget), random(random),
          targets(puzzle.targets.begin(), puzzle.targets.end()), joint_hubs(joint_hubs),
          force_hub(force_hub), factor_library(factor_library) {
        for (const auto& program : puzzle.donors) {
            Recipes index;
            for (const auto& step : program) index.emplace(step.value, step);
            donor_recipes.push_back(std::move(index));
        }
    }

    Program build(int trial) {
        seen.clear();
        built.clear();
        result.clear();
        one_step.clear();
        for (Int value : puzzle.starts) add_value(value);

        std::vector<Int> preserve = puzzle.targets;
        std::shuffle(preserve.begin(), preserve.end(), random);
        const auto& parent = donor_recipes[trial % donor_recipes.size()];
        const size_t proportion = joint_hubs ? 18 + random() % 47 : 25 + random() % 48;
        const size_t held_count = trial % 13 == 0 ? 0 : preserve.size() * proportion / 100;
        if (joint_hubs && held_count && trial % 3 == 0) {
            order_by_affine_distance(preserve);
        } else if (trial % 2 == 0 && held_count) {
            order_by_cone(preserve, parent);
        }
        Values included = seen;
        for (size_t i = 0; i < held_count; ++i) {
            Program cone;
            if (!collect(preserve[i], parent, included, cone)) return {};
            for (const auto& step : cone) append(step);
        }
        const size_t initial_size = result.size();
        const size_t min_cut = std::min<size_t>(joint_hubs ? 24 : 10, budget / 3);
        if (initial_size + min_cut >= budget) return {};

        Values remaining;
        for (Int target : puzzle.targets) if (!seen.count(target)) remaining.insert(target);
        if (remaining.size() < std::min<size_t>(4, puzzle.targets.size() / 2)) return {};
        if (factor_library && trial % 2 == 0 && remaining.size() >= 5) {
            auto combined = select_factored_block(remaining);
            if (!combined.empty()) return combined;
        }
        bool searched_hubs = false;
        while (!remaining.empty() && result.size() + remaining.size() < budget) {
            std::vector<Route> routes;
            make_natural_routes(remaining, routes, trial % 3 != 1);
            bool require_hub = false;
            if (joint_hubs && !searched_hubs && remaining.size() >= 5 && built.size() >= 12 &&
                std::none_of(routes.begin(), routes.end(), [](const auto& route) {
                    return route.steps.size() == static_cast<size_t>(route.target_count);
                })) {
                ++metrics.hub_searches;
                const auto before = routes.size();
                if (factor_library) search_factored_hubs(remaining, routes);
                else search_joint_hubs(remaining, routes);
                metrics.hub_bundles += routes.size() - before;
                require_hub = force_hub && routes.size() > before;
                searched_hubs = true;
            }
            if (routes.empty()) return {};
            if (trial % 4 != 3) combine_routes(remaining, routes);
            size_t chosen = 0;
            double best = std::numeric_limits<double>::infinity();
            std::unordered_map<Int, int, Hash> reuse;
            for (const auto& route : routes) {
                for (const auto& step : route.steps) {
                    if (!remaining.count(step.value)) ++reuse[step.value];
                }
            }
            for (size_t i = 0; i < routes.size(); ++i) {
                auto& route = routes[i];
                if (require_hub && !route.joint_hub) continue;
                double savings = 0;
                for (const auto& step : route.steps) {
                    if (!remaining.count(step.value) && reuse[step.value] > 1) savings += 0.10;
                }
                const double merit = (route.steps.size() - savings) / route.target_count
                                     + 0.21 * static_cast<double>(random() % 1024) / 1024;
                if (merit < best) {
                    best = merit;
                    chosen = i;
                }
            }
            for (const auto& step : routes[chosen].steps) {
                append(step);
                remaining.erase(step.value);
            }
            metrics.hub_selections += routes[chosen].joint_hub;
        }
        if (!remaining.empty()) return {};
        return prune(puzzle, result);
    }

private:
    const Puzzle& puzzle;
    const size_t budget;
    Random& random;
    const Values targets;
    const bool joint_hubs;
    const bool force_hub;
    const factor_forest::Library* const factor_library;
    Values seen;
    std::vector<Int> built;
    Program result;
    Recipes one_step;
    std::vector<Recipes> donor_recipes;

    void add_value(Int value) {
        if (seen.count(value)) return;
        seen.insert(value);
        one_step.erase(value);
        for (Int existing : built) {
            pair_results(value, existing, puzzle.limit, [&](Recipe candidate) {
                if (!seen.count(candidate.value)) one_step.emplace(candidate.value, candidate);
            });
        }
        pair_results(value, value, puzzle.limit, [&](Recipe candidate) {
            if (!seen.count(candidate.value)) one_step.emplace(candidate.value, candidate);
        });
        built.push_back(value);
    }

    void append(const Recipe& step) {
        if (seen.count(step.value)) return;
        result.push_back(step);
        add_value(step.value);
    }

    bool collect(Int value, const Recipes& recipes, Values& included, Program& cone) const {
        if (included.count(value)) return true;
        const auto it = recipes.find(value);
        if (it == recipes.end()) return false;
        const Recipe& step = it->second;
        if (!collect(step.left, recipes, included, cone)
            || !collect(step.right, recipes, included, cone)) return false;
        included.insert(step.value);
        cone.push_back(step);
        return true;
    }

    void order_by_cone(std::vector<Int>& order, const Recipes& parent) const {
        const Int pivot = order.back();
        Values base(puzzle.starts.begin(), puzzle.starts.end());
        Values pivot_values = base;
        Program ignored;
        if (!collect(pivot, parent, pivot_values, ignored)) return;
        std::unordered_map<Int, int, Hash> distance;
        for (Int target : order) {
            Values included = base;
            Program cone;
            if (!collect(target, parent, included, cone)) continue;
            const int overlap = std::count_if(cone.begin(), cone.end(),
                [&](const Recipe& step) { return pivot_values.count(step.value); });
            distance[target] = 256 * overlap / std::max<int>(1, cone.size());
        }
        std::stable_sort(order.begin(), order.end(),
                         [&](Int a, Int b) { return distance.at(a) < distance.at(b); });
    }

    void order_by_affine_distance(std::vector<Int>& order) const {
        using Wide = __uint128_t;
        const Int pivot = order.back();
        std::unordered_map<Int, double, Hash> strengths;
        for (Int target : order) {
            if (target == pivot) {
                strengths[target] = 64;
                continue;
            }
            const Int high = std::max(pivot,target);
            const Int low = std::min(pivot,target);
            Int a=high, b=low, p0=0, p1=1, q0=1, q1=0;
            double best = 0;
            while (b) {
                const Int coefficient = a/b;
                const Wide next_p=Wide(coefficient)*p1+p0, next_q=Wide(coefficient)*q1+q0;
                if (next_p > 4096 || next_q > 4096 || !next_q) break;
                const Int p=next_p, q=next_q;
                const Wide left=Wide(high)*q, right=Wide(low)*p;
                const long double error = static_cast<long double>(left>right ? left-right : right-left);
                // Penalize long coefficients so arbitrary rational approximations do not
                // outrank genuinely close values or near-multiples with small ratios.
                const double strength = std::log2(static_cast<long double>(left)/(1+error))
                                      - 1.4*std::log2(static_cast<double>(p+q));
                best = std::max(best,strength);
                p0=p1; p1=p; q0=q1; q1=q;
                const Int remainder=a%b;
                a=b; b=remainder;
            }
            strengths[target] = best;
        }
        // Targets furthest from the pivot stay in the retained graph first.
        std::stable_sort(order.begin(), order.end(),
                         [&](Int a, Int b) { return strengths.at(a) < strengths.at(b); });
    }

    void combine_routes(const Values& remaining, std::vector<Route>& routes) {
        if (std::any_of(routes.begin(), routes.end(),
            [](const Route& r) { return r.steps.size() == static_cast<size_t>(r.target_count); })) return;
        const auto compare = [](const Route& a, const Route& b) {
            return a.steps.size() * b.target_count < b.steps.size() * a.target_count;
        };
        constexpr size_t width = 45;
        const size_t count = std::min(routes.size(), width);
        if (count < routes.size()) {
            std::partial_sort(routes.begin(), routes.begin() + count, routes.end(), compare);
        }
        const size_t seeds = std::min<size_t>(count, 13);
        std::vector<Route> bundles;
        for (size_t seed = 0; seed < seeds; ++seed) {
            Route bundle = routes[seed];
            Values used;
            for (const auto& step : bundle.steps) used.insert(step.value);
            for (int extension = 0; extension < 4; ++extension) {
                size_t best = count;
                double cost = 10;
                for (size_t i = 0; i < count; ++i) {
                    if (i == seed) continue;
                    size_t added = 0;
                    int covered = 0;
                    for (const auto& step : routes[i].steps) {
                        if (used.count(step.value)) continue;
                        ++added;
                        covered += remaining.count(step.value);
                    }
                    if (!covered || added == routes[i].steps.size()) continue;
                    const double merit = static_cast<double>(added) / covered;
                    if (merit < cost && merit * bundle.target_count <= bundle.steps.size()) {
                        best = i;
                        cost = merit;
                    }
                }
                if (best == count) break;
                for (const auto& step : routes[best].steps) {
                    if (!used.insert(step.value).second) continue;
                    bundle.steps.push_back(step);
                    bundle.target_count += remaining.count(step.value);
                }
                bundle.joint_hub = bundle.joint_hub || routes[best].joint_hub;
                bundles.push_back(bundle);
            }
        }
        for (auto& route : bundles) routes.push_back(std::move(route));
    }

    void make_natural_routes(const Values& remaining, std::vector<Route>& routes, bool affine) {
        std::unordered_map<Int, std::vector<Recipe>, Hash> via;
        for (Int target : remaining) {
            if (const auto it = one_step.find(target); it != one_step.end()) {
                routes.push_back({{it->second}, 1});
            }
            for (Int a : built) {
                invert(target, a, puzzle.limit, [&](Recipe closing) {
                    const Int helper = closing.left == a ? closing.right : closing.left;
                    if (helper != target && one_step.count(helper)) via[helper].push_back(closing);
                });
            }
        }
        for (const auto& [helper, steps] : via) {
            Route route{{one_step.at(helper)}, static_cast<int>(remaining.count(helper))};
            Values produced;
            produced.insert(helper);
            for (const auto& step : steps) {
                if (produced.insert(step.value).second) {
                    route.steps.push_back(step);
                    ++route.target_count;
                }
            }
            routes.push_back(std::move(route));
        }

        bool all_cheap = false;
        for (const auto& r : routes) {
            if (r.steps.size() <= static_cast<size_t>(r.target_count)) {
                all_cheap = true;
                break;
            }
        }
        if (all_cheap) return;

        if (affine && remaining.size() >= 3) affine_routes(remaining, routes);

        int lowest = 8;
        for (const auto& r : routes) {
            if (r.steps.size() == 2) lowest = 2;
        }
        if (lowest == 2 && random() % 5 != 0) return;
        std::vector<Int> order(remaining.begin(), remaining.end());
        std::shuffle(order.begin(), order.end(), random);
        int shallow_target_count = 0;
        for (Int target : order) {
            int added = synthesize_three(target, routes);
            if (added) ++shallow_target_count;
            for (const auto& donor : donor_recipes) {
                Program cone;
                Values included = seen;
                if (!collect(target, donor, included, cone)
                    || cone.empty() || cone.size() > 20) continue;
                int covered = 0;
                for (const auto& step : cone) covered += remaining.count(step.value);
                routes.push_back({std::move(cone), covered});
            }
            if (shallow_target_count >= 6) break;
        }
        if (!routes.empty()) return;

        // A cold start may require one substantial seed cone before cross-target reuse can start.
        for (Int target : order) {
            for (const auto& donor : donor_recipes) {
                Program cone;
                Values included = seen;
                if (!collect(target, donor, included, cone) || cone.empty()) continue;
                int covered = 0;
                for (const auto& step : cone) covered += remaining.count(step.value);
                routes.push_back({std::move(cone), covered});
            }
        }
    }

    void affine_routes(const Values& remaining, std::vector<Route>& routes) {
        // For each possible product target +/- residual, infer its missing common factor.
        std::vector<Int> small = built;
        std::sort(small.begin(), small.end());
        if (small.size() > 42) small.resize(42);
        std::unordered_map<Int, std::vector<Affine>, Hash> group;
        for (Int target : remaining) {
            for (Int residue : small) {
                if (residue >= target / 8) break;
                for (Int product : {target - residue, target + residue}) {
                    if (product > puzzle.limit) continue;
                    const char op = product > target ? '-' : '+';
                    for (Int multiplier : small) {
                        if (multiplier <= 1) continue;
                        if (multiplier > product / 2) break;
                        if (product % multiplier) continue;
                        const Int anchor = product / multiplier;
                        if (anchor == target || !one_step.count(anchor)) continue;
                        group[anchor].push_back({multiplier, {target, product, residue, op}});
                    }
                }
            }
        }
        for (auto& [anchor, expressions] : group) {
            if (expressions.size() < 2) continue;
            std::sort(expressions.begin(), expressions.end(), [](const Affine& a, const Affine& b) {
                return std::tie(a.finishing.left, a.finishing.value)
                     < std::tie(b.finishing.left, b.finishing.value);
            });
            Route route{{one_step.at(anchor)}, static_cast<int>(remaining.count(anchor))};
            Values generated{anchor};
            for (const auto& [multiplier, last] : expressions) {
                if (generated.count(last.value)) continue;
                if (!seen.count(last.left) && generated.insert(last.left).second) {
                    route.steps.push_back({last.left, anchor, multiplier, '*'});
                    route.target_count += remaining.count(last.left);
                }
                generated.insert(last.value);
                route.steps.push_back(last);
                ++route.target_count;
            }
            if (route.target_count >= 2) routes.push_back(std::move(route));
        }
    }

    std::optional<Program> build_hub_value(Int value) const {
        if (seen.count(value)) return Program{};
        if (auto direct = one_step.find(value); direct != one_step.end()) return Program{direct->second};
        std::optional<Program> plan;
        for (Int a : built) {
            invert(value, a, puzzle.limit, [&](Recipe output) {
                const Int b = output.left == a ? output.right : output.left;
                if (plan || b == value) return;
                if (const auto it = one_step.find(b); it != one_step.end()) {
                    plan = Program{it->second, output};
                }
            });
            if (plan) break;
        }
        return plan;
    }

    std::optional<Program> recover_factor_value(Int value) const {
        if (!value) return Program{};
        if (auto direct=build_hub_value(value); direct) return direct;
        std::optional<Program> best;
        for (const auto& donor : donor_recipes) {
            if (!donor.count(value)) continue;
            Values known=seen;
            Program plan;
            if (collect(value,donor,known,plan) && plan.size()<=5 &&
                (!best || plan.size()<best->size())) best=std::move(plan);
        }
        return best;
    }

    void search_factored_hubs(const Values& remaining, std::vector<Route>& routes) {
        std::unordered_map<Int,std::optional<Program>,Hash> cache;
        auto lookup = [&](Int value) -> const std::optional<Program>& {
            const auto it=cache.find(value);
            if (it != cache.end()) return it->second;
            return cache.emplace(value,recover_factor_value(value)).first->second;
        };
        const auto add_plan=[](Program& into,const Program& from,Values& known) {
            for (const auto& step : from) if (known.insert(step.value).second) into.push_back(step);
        };
        for (const auto& hub : factor_library->hubs) {
            const Int h=hub.anchor;
            auto possible=lookup(h);
            if (!possible) {
                for (Int divisor : built) {
                    if (divisor<=1 || divisor>=h || h%divisor) continue;
                    const Int q=h/divisor;
                    auto direct=lookup(q);
                    if (!direct) continue;
                    direct->push_back({h,divisor,q,'*'});
                    possible=std::move(direct);
                    break;
                }
            }
            if (!possible) continue;

            std::vector<factor_forest::Hit> options;
            std::optional<factor_forest::Hit> winner;
            Int target=0;
            int cost=0;
            const auto flush=[&]() {
                if (winner) options.push_back(*winner);
                winner.reset();
            };
            for (const auto& hit : hub.hits) {
                if (!remaining.count(hit.target)) continue;
                if (hit.target!=target) {flush();target=hit.target;}
                auto q=lookup(hit.cofactor);
                auto r=lookup(hit.residual);
                if (!q || !r) continue;
                const int score=q->size()+r->size()+(hit.residual>0);
                if (!winner || score<cost) {
                    winner=hit;
                    cost=score;
                }
            }
            flush();
            if (options.size()<2 || (possible->size()==3 && options.size()<3)) continue;
            Route route{std::move(*possible),0,true};
            Values known=seen;
            for (const auto& step : route.steps) known.insert(step.value);
            for (const auto& hit : options) {
                add_plan(route.steps, *lookup(hit.cofactor), known);
                add_plan(route.steps, *lookup(hit.residual), known);
                if (known.insert(hit.product).second) {
                    route.steps.push_back({hit.product,h,hit.cofactor,'*'});
                }
                if (hit.residual && known.insert(hit.target).second) {
                    route.steps.push_back({hit.target,hit.product,hit.residual,
                                            hit.product>hit.target?'-':'+'});
                }
            }
            for (Int value : remaining) route.target_count += known.count(value);
            if (route.target_count>=2) routes.push_back(std::move(route));
        }
    }

    Program select_factored_block(const Values& remaining) {
        // Price the union of all target plans against the same retained computation.
        // Candidate factors can be paid for once even when used by separate outputs.
        std::vector<Int> goals(remaining.begin(),remaining.end());
        std::sort(goals.begin(),goals.end());
        std::unordered_map<Int,size_t,Hash> index;
        for (size_t i=0; i<goals.size(); ++i) index.emplace(goals[i],i);
        std::vector<std::vector<Program>> choices(goals.size());
        for (size_t i=0; i<goals.size(); ++i) {
            for (const auto& donor : donor_recipes) {
                Values available=seen;
                Program cone;
                if (collect(goals[i],donor,available,cone) && !cone.empty()) {
                    choices[i].push_back(std::move(cone));
                }
            }
        }
        std::unordered_map<Int,std::optional<Program>,Hash> cache;
        auto lookup = [&](Int value) {
            if (auto it=cache.find(value); it!=cache.end()) return it->second;
            auto plan=recover_factor_value(value);
            return cache.emplace(value,std::move(plan)).first->second;
        };
        const auto include=[](Program& into,const Program& from,Values& known) {
            for (const auto& step : from) if (known.insert(step.value).second) into.push_back(step);
        };
        ++metrics.hub_searches;
        for (const auto& hub : factor_library->hubs) {
            const auto center=lookup(hub.anchor);
            if (!center) continue;
            std::map<size_t,Program> covered;
            for (const auto& hit : hub.hits) {
                const auto where=index.find(hit.target);
                if (where==index.end()) continue;
                const auto cofactor=lookup(hit.cofactor), residue=lookup(hit.residual);
                if (!cofactor || !residue) continue;
                Values known=seen;
                Program candidate;
                include(candidate,*center,known);
                include(candidate,*cofactor,known);
                include(candidate,*residue,known);
                if (known.insert(hit.product).second) {
                    candidate.push_back({hit.product,hub.anchor,hit.cofactor,'*'});
                }
                if (hit.residual && known.insert(hit.target).second) {
                    candidate.push_back({hit.target,hit.product,hit.residual,hit.product>hit.target?'-':'+'});
                }
                const auto prior=covered.find(where->second);
                if (prior==covered.end() || candidate.size()<prior->second.size()) {
                    covered[where->second]=std::move(candidate);
                }
            }
            if (covered.size()<2) continue;
            ++metrics.hub_bundles;
            for (auto& entry : covered) choices[entry.first].push_back(std::move(entry.second));
        }

        struct Encoded {
            std::vector<size_t> values;
            Program steps;
        };
        std::vector<std::vector<Encoded>> catalog(goals.size());
        std::unordered_map<Int,size_t,Hash> ids;
        for (size_t i=0; i<goals.size(); ++i) {
            auto& options=choices[i];
            if (options.empty()) return {};
            std::stable_sort(options.begin(),options.end(),[](const Program& a,const Program& b){
                return a.size()<b.size();
            });
            const size_t depth_limit=options.front().size()+4;
            std::vector<std::vector<size_t>> signatures;
            for (auto& option : options) {
                if (catalog[i].size()>=32 || option.size()>depth_limit) break;
                std::vector<size_t> values;
                for (const Recipe& step : option) {
                    values.push_back(ids.emplace(step.value,ids.size()).first->second);
                }
                std::sort(values.begin(),values.end());
                values.erase(std::unique(values.begin(),values.end()),values.end());
                if (std::find(signatures.begin(),signatures.end(),values)!=signatures.end()) continue;
                signatures.push_back(values);
                catalog[i].push_back({std::move(values),std::move(option)});
            }
        }
        std::vector<int> demand(ids.size());
        for (const auto& options : catalog) {
            std::unordered_set<size_t> covered;
            for (const auto& option : options) covered.insert(option.values.begin(),option.values.end());
            for (size_t v : covered) ++demand[v];
        }
        std::vector<size_t> order(goals.size()), best_choice(goals.size()), incumbent(goals.size());
        std::iota(order.begin(),order.end(),0);
        size_t cheapest=budget;
        size_t current=budget;
        bool found=false;
        for (int attempt=0; attempt<75; ++attempt) {
            std::shuffle(order.begin(),order.end(),random);
            const size_t begin=attempt%5==0 ? 0 : random()%(order.size()-3);
            std::vector<size_t> selected=incumbent;
            std::vector<int> used(ids.size());
            size_t cost=result.size();
            const auto pay=[&](size_t t,size_t i) {
                for (size_t value : catalog[t][i].values) if (used[value]++==0) ++cost;
            };
            for (size_t i=0; i<begin; ++i) pay(order[i],selected[order[i]]);
            for (size_t i=begin; i<order.size(); ++i) {
                const size_t t=order[i];
                double best=1e9;
                for (size_t which=0; which<catalog[t].size(); ++which) {
                    double price=0;
                    for (size_t value : catalog[t][which].values) {
                        if (!used[value]) price += 1.0 - 0.05 * std::min(6,demand[value]-1);
                    }
                    price += 0.35 * static_cast<double>(random()%1000) / 1000;
                    if (price<best) {best=price;selected[t]=which;}
                }
                pay(t,selected[t]);
            }
            if (cost<cheapest) {
                cheapest=cost;
                best_choice=selected;
                found=true;
            }
            if (cost<=current || (cost<=current+2 && random()%7==0)) {
                current=cost;
                incumbent=std::move(selected);
            }
        }
        if (!found) return {};
        Program combined=result;
        Values known=seen;
        for (size_t i=0; i<goals.size(); ++i) include(combined,catalog[i][best_choice[i]].steps,known);
        ++metrics.hub_selections;
        return prune(puzzle,combined);
    }

    struct HubFit {
        int target;
        Int multiplier;
        Int residue;
        Int product;
    };

    void search_joint_hubs(const Values& remaining, std::vector<Route>& routes) {
        using Wide = __uint128_t;
        std::vector<Int> goals(remaining.begin(), remaining.end());
        std::sort(goals.begin(), goals.end());
        if (goals.size() > 64) return;
        std::vector<Int> atoms;
        for (const auto& [v, recipe] : one_step) {
            if (v < goals.back() / 5) atoms.push_back(v);
        }
        std::sort(atoms.begin(), atoms.end());
        std::vector<Int> coefficients = built;
        std::vector<Int> residues = built;
        residues.push_back(0);
        if (!atoms.empty()) {
            // Sample each magnitude band so large and small residues both get represented.
            for (int e = 1; e <= 57; ++e) {
                auto first = std::lower_bound(atoms.begin(), atoms.end(), Int(1) << (e-1));
                auto last = std::lower_bound(first, atoms.end(), Int(1) << e);
                const size_t count = last-first;
                if (!count) continue;
                for (size_t i = 0; i < std::min<size_t>(7, count); ++i) {
                    const Int atom = *(first+(count*i/7+random()%count)%count);
                    residues.push_back(atom);
                    if (e <= 27 && i < 3 && atom > 1) coefficients.push_back(atom);
                }
            }
        }
        auto unique = [](std::vector<Int>& values) {
            std::sort(values.begin(), values.end());
            values.erase(std::unique(values.begin(), values.end()), values.end());
        };
        unique(residues);
        unique(coefficients);

        std::unordered_map<Int, uint64_t, Hash> evidence;
        for (int i = 0; i < static_cast<int>(goals.size()); ++i) {
            const Int goal = goals[i];
            for (Int residue : residues) {
                if (residue > goal/11) break;
                for (Int product : {goal-residue, goal+residue}) {
                    if (product > puzzle.limit) continue;
                    for (Int q : coefficients) {
                        if (q < 2) continue;
                        if (q > std::min<Int>(product/8, 1ULL << 29)) break;
                        if (product%q == 0) evidence[product/q] |= uint64_t(1) << i;
                    }
                }
            }
        }

        // A convergent of x/y proposes x ≈ p*h and y ≈ q*h simultaneously.
        // Only integer h values and exactly replayable residuals enter the construction.
        for (size_t i = 0; i < goals.size(); ++i) {
            for (size_t j = 0; j < i; ++j) {
                Int a = goals[i], b = goals[j], p0=0, p1=1, q0=1, q1=0;
                while (b) {
                    const Int k = a/b;
                    const Wide next_p=Wide(k)*p1+p0, next_q=Wide(k)*q1+q0;
                    if (next_p > (Int(1)<<24) || next_q > (Int(1)<<24)) break;
                    const Int p=next_p, q=next_q;
                    if (p>=2 && q>=2) {
                        const Int h = (goals[i]+p/2)/p;
                        if (h > 8 && (one_step.count(h) || seen.count(h))) {
                            evidence[h] |= (uint64_t(1)<<i) | (uint64_t(1)<<j);
                        }
                    }
                    p0=p1; p1=p; q0=q1; q1=q;
                    const Int r=a%b;
                    a=b; b=r;
                }
            }
        }
        std::vector<std::pair<int, Int>> anchors;
        for (const auto& [v, hits] : evidence) {
            const int coverage = __builtin_popcountll(hits);
            if (coverage < 2 || v > puzzle.limit) continue;
            const int known = seen.count(v) ? 3 : (one_step.count(v) ? 2 : 0);
            if (known || coverage >= 3) anchors.emplace_back(4*coverage+known, v);
        }
        const size_t shortlist = std::min<size_t>(72, anchors.size());
        std::partial_sort(anchors.begin(), anchors.begin()+shortlist, anchors.end(), std::greater<>());
        auto support_cost = [&](Int v) { return !v || seen.count(v) ? 0 : 1; };
        for (size_t i = 0; i < shortlist; ++i) {
            const Int h = anchors[i].second;
            auto trunk = build_hub_value(h);
            if (!trunk) continue;
            std::vector<HubFit> fits;
            for (int t = 0; t < static_cast<int>(goals.size()); ++t) {
                const Int goal = goals[t];
                int best_cost = 6;
                std::optional<HubFit> fit;
                auto offer = [&](Int m) {
                    if (!m || Wide(h)*m > puzzle.limit || (!seen.count(m) && !one_step.count(m))) return;
                    const Int product = h*m;
                    const Int residue = product > goal ? product-goal : goal-product;
                    if (residue == goal || (residue && !seen.count(residue) && !one_step.count(residue))) return;
                    const int cost = support_cost(m)+support_cost(residue)+(m>1)+(residue>0);
                    if (cost < best_cost) {
                        best_cost = cost;
                        fit = HubFit{t,m,residue,product};
                    }
                };
                const Int q = goal/h;
                for (Int candidate : {q,q+1}) offer(candidate);
                for (Int residue : residues) {
                    if (residue > goal/16 || best_cost <= 2) break;
                    for (Int p : {goal-residue,goal+residue}) if (p%h == 0) offer(p/h);
                }
                if (fit) fits.push_back(*fit);
            }
            if (fits.size() < 2 || (trunk->size() == 2 && fits.size() < 3)) continue;

            Route route{std::move(*trunk),0,true};
            Values ready = seen;
            for (const auto& step : route.steps) ready.insert(step.value);
            const auto append_atom = [&](Int value) {
                if (value && ready.insert(value).second) route.steps.push_back(one_step.at(value));
            };
            for (const auto& fit : fits) {
                append_atom(fit.multiplier);
                append_atom(fit.residue);
                if (fit.multiplier > 1 && ready.insert(fit.product).second) {
                    route.steps.push_back({fit.product,h,fit.multiplier,'*'});
                }
                const Int goal=goals[fit.target];
                if (fit.residue && ready.insert(goal).second) {
                    route.steps.push_back({goal,fit.product,fit.residue,fit.product>goal?'-':'+'});
                }
            }
            for (Int goal : goals) route.target_count += ready.count(goal);
            if (route.target_count >= 2) routes.push_back(std::move(route));
        }
    }

    int synthesize_three(Int target, std::vector<Route>& routes) {
        int found = 0;
        // A depth-three chain with a one-step leaf and two already available values.
        for (size_t i = 0, offset = random() % built.size(); i < built.size() && found < 3; ++i) {
            const Int a = built[(i + offset) % built.size()];
            invert(target, a, puzzle.limit, [&](Recipe last) {
                const Int second = last.left == a ? last.right : last.left;
                if (second == target || seen.count(second) || found >= 3) return;
                for (Int b : built) {
                    invert(second, b, puzzle.limit, [&](Recipe middle) {
                        const Int first = middle.left == b ? middle.right : middle.left;
                        auto begin = one_step.find(first);
                        if (begin == one_step.end() || first == second || first == target || found >= 3) return;
                        routes.push_back({{begin->second, middle, last}, 1 + static_cast<int>(targets.count(first))
                                           + static_cast<int>(targets.count(second))});
                        ++found;
                    });
                    if (found >= 3) break;
                }
            });
        }

        // Meet in the middle across two independently buildable one-step expressions.
        size_t scanned = 0;
        const size_t stride = one_step.size() > 2500 ? (one_step.size() + 2499) / 2500 : 1;
        const size_t offset = random() % stride;
        for (const auto& entry : one_step) {
            const Int a = entry.first;
            const Recipe first = entry.second;
            if (found >= 5) break;
            if (scanned++ % stride != offset || a == target) continue;
            invert(target, a, puzzle.limit, [&](Recipe last) {
                const Int b = last.left == a ? last.right : last.left;
                if (const auto second = one_step.find(b);
                    second != one_step.end() && b != target && b != a && found < 5) {
                    routes.push_back({{first, second->second, last},
                                      1 + static_cast<int>(targets.count(a))
                                        + static_cast<int>(targets.count(b))});
                    ++found;
                }
            });
        }
        return found;
    }
};

bool read_puzzle(std::istream& input, Puzzle& puzzle) {
    int seeds, targets, donors;
    if (!(input >> puzzle.id >> puzzle.limit >> puzzle.registers >> seeds >> targets >> donors)) return false;
    puzzle.starts.resize(seeds);
    puzzle.targets.resize(targets);
    for (Int& v : puzzle.starts) input >> v;
    for (Int& v : puzzle.targets) input >> v;
    puzzle.donors.assign(donors, {});
    for (auto& program : puzzle.donors) {
        int count;
        if (!(input >> count)) return false;
        for (int i = 0; i < count; ++i) {
            Recipe step;
            if (!(input >> step.op >> step.left >> step.right >> step.value)) return false;
            program.push_back(step);
        }
    }
    return static_cast<bool>(input);
}

int main(int argc, char** argv) {
    if (argc < 7 || argc > 9) return 2;
    const bool factoring = argc == 9 && std::string(argv[8]) == "--factor-hubs";
    const bool joint_hubs = factoring || (argc == 9 && std::string(argv[8]) == "--joint-hubs");
    if (argc == 9 && !joint_hubs) return 2;
    std::ifstream input(argv[1]);
    std::ofstream output(argv[2]);
    if (!input || !output) return 2;
    std::ofstream archive;
    if (argc >= 8 && std::string(argv[7]) != "-") {
        archive.open(argv[7]);
        if (!archive) return 2;
    }
    const int trials = std::stoi(argv[3]);
    const int workers = std::stoi(argv[4]);
    const int seed = std::stoi(argv[5]);
    const int min_novel = std::stoi(argv[6]);
    std::vector<Puzzle> batch;
    Puzzle puzzle;
    while (read_puzzle(input, puzzle)) batch.push_back(puzzle);
    if (batch.empty()) return 2;

    std::atomic<size_t> next{0}, completed{0}, gains{0}, near{0};
    std::atomic<size_t> searches{0}, bundles{0}, selections{0};
    std::atomic<size_t> products{0}, factored{0}, factor_hubs{0}, paired_probes{0};
    std::mutex result_lock;
    const auto run = [&] {
        for (size_t i = next++; i < batch.size(); i = next++) {
            auto& p = batch[i];
            Random random(seed + i * 9739);
            Random factor_random(seed ^ (i*10007 + 92821));
            const auto factor_library = factoring
                ? factor_forest::make_library(p,factor_random) : factor_forest::Library{};
            products += factor_library.products;
            factored += factor_library.completely_factored;
            factor_hubs += factor_library.hubs.size();
            paired_probes += factor_library.paired_probes;
            const size_t initial = p.donors.front().size();
            size_t best = initial;
            const size_t original_donors = p.donors.size();
            std::vector<std::pair<size_t, Values>> alternate_values;
            Values original;
            for (const auto& r : p.donors.front()) original.insert(r.value);
            for (int trial = 0; trial < trials; ++trial) {
                const size_t budget = archive.is_open() ? initial + 16 : best;
                Regrow regrow(p, budget, random, joint_hubs, archive.is_open() && trial % 3 != 0,
                              factoring ? &factor_library : nullptr);
                Program graph = regrow.build(trial);
                searches += regrow.metrics.hub_searches;
                bundles += regrow.metrics.hub_bundles;
                selections += regrow.metrics.hub_selections;
                if (graph.empty() || graph.size() >= budget) continue;
                const int changed = std::count_if(graph.begin(), graph.end(),
                    [&](const Recipe& step) { return !original.count(step.value); });
                if (changed < min_novel) continue;
                auto program = schedule(p, graph);
                if (program.empty()) {
                    for (const auto& ordered : reorder(p, graph, random)) program = schedule(p, ordered);
                }
                if (program.empty()) continue;
                std::lock_guard guard(result_lock);
                const auto write = [&](std::ostream& stream) {
                    stream << p.id << ' ' << program.size() << '\n';
                    for (auto [op, a, b, dest] : program) {
                        stream << op << ' ' << a << ' ' << b << ' ' << dest << '\n';
                    }
                    stream.flush();
                };
                if (program.size() < best) {
                    gains += best - program.size();
                    best = program.size();
                    write(output);
                    std::cerr << p.id << " -> " << best << " with " << changed << " new values\n";
                }
                if (archive.is_open()) {
                    Values signature;
                    for (const auto& step : graph) signature.insert(step.value);
                    const bool known = std::any_of(alternate_values.begin(), alternate_values.end(),
                        [&](const auto& state) { return state.second == signature; });
                    if (known) continue;
                    size_t slot = alternate_values.size();
                    if (slot >= 5) {
                        const auto worst = std::max_element(alternate_values.begin(), alternate_values.end(),
                            [](const auto& a, const auto& b) { return a.first < b.first; });
                        if (worst->first < graph.size()) continue;
                        slot = worst - alternate_values.begin();
                        *worst = {graph.size(), std::move(signature)};
                        p.donors[original_donors + slot] = std::move(graph);
                    } else {
                        alternate_values.emplace_back(graph.size(), std::move(signature));
                        p.donors.push_back(std::move(graph));
                    }
                    write(archive);
                    ++near;
                }
            }
            const size_t done = ++completed;
            if (done % 20 == 0 || done == batch.size()) {
                std::lock_guard guard(result_lock);
                std::cerr << done << '/' << batch.size() << " puzzles, " << gains << " steps saved; "
                          << near << " alternative constructions archived\n";
            }
        }
    };
    std::vector<std::thread> threads;
    for (int i = 0; i < workers; ++i) threads.emplace_back(run);
    for (auto& worker : threads) worker.join();
    if (joint_hubs) {
        std::cerr << "Joint hubs: " << searches << " searches, " << bundles
                  << " bundles generated, " << selections << " bundle selections\n";
    }
    if (factoring) {
        std::cerr << "Factored hubs: " << products << " shifted products, " << factored
                  << " fully factored, " << factor_hubs << " shared factor candidates, "
                  << paired_probes << " pair probes\n";
    }
}
