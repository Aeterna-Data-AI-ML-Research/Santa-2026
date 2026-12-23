#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <random>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

using Number = uint64_t;
using Wide = __uint128_t;

struct Step {
    Number out, left, right;
    char op;
};
using Plan = std::vector<Step>;
using Numbers = std::unordered_set<Number>;
using Catalogue = std::unordered_map<Number, Step>;

struct Puzzle {
    Number limit;
    int registers;
    std::vector<Number> starts, targets;
};

struct Profile {
    Number radix;
    bool expand, shared;
    int size;
    double signed_weight = 0.65;
    double band_weight = 0;
    double overshoot_cost = 0;
    double reuse = 0.12;
    double pressure = 0;
    double quotient_weight = 0.72;
};

using Features = std::array<double, 10>;

struct ValueModel {
    std::array<Features, 16> input{};
    std::array<double, 16> bias{}, output{};
    double intercept = 0;
    double scale = 0;
    int beam = 1;

    double predict(const Features& features) const {
        double total = intercept;
        for (size_t j = 0; j < input.size(); ++j) {
            double v = bias[j];
            for (size_t k = 0; k < features.size(); ++k) v += input[j][k] * features[k];
            total += std::max(0.0, v) * output[j];
        }
        return total;
    }

    void load(const std::string& path, double strength, int width) {
        std::ifstream stream(path);
        for (auto& row : input) for (double& value : row) stream >> value;
        for (double& value : bias) stream >> value;
        for (double& value : output) stream >> value;
        if (!(stream >> intercept)) throw std::runtime_error("invalid learned value model");
        scale = strength;
        beam = width;
    }
};

struct Instruction {
    char op;
    int left, right, dest;
};

struct Result {
    std::vector<Instruction> program;
    int basis_size, basis_ops, residual_max, spills;
    int scenarios_completed, scenarios_planned;
};

struct Option {
    Plan steps;
    std::vector<Number> inputs;
};

int bits(Number x) {
    return x ? 64 - __builtin_clzll(x) : 0;
}

template<class Visit>
void calculate(Number a, Number b, Number limit, Visit visit) {
    if (a + b <= limit) visit(Step{a + b, a, b, '+'});
    if (a > 1 && b > 1 && Wide(a) * b <= limit) visit(Step{a * b, a, b, '*'});
    if (a > b) visit(Step{a - b, a, b, '-'});
    if (b > a) visit(Step{b - a, b, a, '-'});
    if (b > 1 && a % b == 0) visit(Step{a / b, a, b, '/'});
    if (a > 1 && b > a && b % a == 0) visit(Step{b / a, b, a, '/'});
}

template<class Visit>
void partners(Number target, Number a, Number limit, Visit visit) {
    if (target > a) visit(target - a, Step{target, a, target - a, '+'});
    if (a > target) visit(a - target, Step{target, a, a - target, '-'});
    if (target + a <= limit) visit(target + a, Step{target, target + a, a, '-'});
    if (a > 1 && target % a == 0) visit(target / a, Step{target, a, target / a, '*'});
    if (target > 1 && Wide(target) * a <= limit) {
        visit(target * a, Step{target, target * a, a, '/'});
    }
    if (target > 1 && a % target == 0) visit(a / target, Step{target, a, a / target, '/'});
}

void combine(Plan& into, const Plan& from, Numbers& seen) {
    for (const Step& step : from) if (seen.insert(step.out).second) into.push_back(step);
}

struct Basis {
    std::vector<Number> values;
    Numbers contains;
    Plan setup;
    Catalogue one;
    Catalogue two;
    std::vector<Number> dictionary;
    std::vector<Number> expanded;
    Number radix = 2;
};

void add(Basis& basis, const Step& step) {
    if (basis.contains.insert(step.out).second) {
        basis.setup.push_back(step);
        basis.values.push_back(step.out);
    }
}

Basis make_basis(const Puzzle& puzzle, const Profile& profile, const ValueModel& model,
                 int beam_branch) {
    Basis basis;
    basis.values = puzzle.starts;
    basis.contains.insert(puzzle.starts.begin(), puzzle.starts.end());
    const Number one = puzzle.starts.front();
    add(basis, {1, one, one, '/'});
    const Number requested_radix = std::min(profile.radix, puzzle.limit);
    Number prefix = 1;
    for (int i = bits(requested_radix) - 2; i >= 0; --i) {
        const Number twice = 2 * prefix;
        add(basis, {twice, prefix, prefix, '+'});
        prefix = twice;
        if ((requested_radix >> i) & 1) {
            add(basis, {prefix + 1, prefix, 1, '+'});
            ++prefix;
        }
    }
    basis.radix = std::max<Number>(2, prefix);
    for (Number v = basis.radix; Wide(v) * basis.radix <= puzzle.limit; ) {
        add(basis, {v * basis.radix, v, basis.radix, '*'});
        v *= basis.radix;
    }

    // Charge once for each added value. Reward direct hits and useful operands
    // across every target's signed digits and quotient/remainder split points.
    std::unordered_map<Number, double> demand;
    for (Number target : puzzle.targets) {
        std::unordered_map<Number, double> per_target;
        auto want = [&](Number value, double weight) {
            if (value > 0 && value <= puzzle.limit) {
                per_target[value] = std::max(per_target[value], weight);
            }
        };
        for (Number v = target; v; v /= basis.radix) {
            const Number r = v % basis.radix;
            want(r, 1.0);
            want(basis.radix - r, profile.signed_weight);
        }
        for (int e = std::max(2, bits(target) / 4); e < bits(target) * 3 / 4; e += 2) {
            for (Number scale : {Number(1) << e, (Number(3) << (e - 1)), (Number(5) << (e - 2))}) {
                const Number q = target / scale;
                const Number r = target % scale;
                want(q, 1.2);
                want(q + 1, profile.signed_weight);
                want(r, 1.2);
                want(scale - r, profile.signed_weight);
                want(scale, 0.24);
            }
        }
        for (const auto& [v, weight] : per_target) demand[v] += weight;
    }

    const double max_bits = bits(puzzle.limit);
    while (basis.values.size() < static_cast<size_t>(std::min(profile.size, puzzle.registers - 10))) {
        Catalogue options;
        Numbers covered;
        for (size_t i = 0; i < basis.values.size(); ++i) {
            for (size_t j = 0; j <= i; ++j) {
                calculate(basis.values[i], basis.values[j], puzzle.limit, [&](Step s) {
                    if (!basis.contains.count(s.out)) options.emplace(s.out, s);
                    covered.insert(s.out);
                });
            }
        }
        const Step* chosen = nullptr;
        double highest = 0;
        std::vector<std::pair<double, const Step*>> shortlisted;
        std::array<int, 6> bands{};
        for (Number v : basis.values) ++bands[std::min(5, bits(v) / 10)];
        std::vector<Number> remaining_targets;
        if (model.scale) {
            for (Number target : puzzle.targets) {
                if (!basis.contains.count(target)) remaining_targets.push_back(target);
            }
            if (remaining_targets.empty()) break;
        }
        for (const auto& [v, recipe] : options) {
            double merit = demand.count(v) ? demand.at(v) : 0;
            Numbers unlocked;
            unsigned divides = 0;
            for (Number b : basis.values) {
                if (model.scale && (b % v == 0 || v % b == 0)) ++divides;
                calculate(v, b, puzzle.limit, [&](Step s) {
                    if (!basis.contains.count(s.out) && !covered.count(s.out) &&
                        demand.count(s.out) && unlocked.insert(s.out).second) {
                        merit += profile.quotient_weight * demand.at(s.out);
                    }
                });
            }
            if (v < basis.radix && !basis.contains.count(v)) {
                merit += 0.3 / (1.0 + bits(v) / 6.0);
            }
            merit += profile.band_weight / (1 + bands[std::min(5, bits(v) / 10)]);
            if (model.scale) {
                // Match the training features in the synthetic register simulator.
                const size_t limit = std::min<size_t>(8, remaining_targets.size());
                double residual = 0, nearby = 0, gaps = 0;
                for (size_t i = 0; i < limit; ++i) {
                    const Number t = remaining_targets[(i * remaining_targets.size()) / limit];
                    const Number r = t % v;
                    residual += bits(std::min(r, v - r)) / max_bits;
                    nearby += std::abs(bits(t) - bits(v)) <= 8;
                    gaps += std::abs(bits(t) - bits(v)) / max_bits;
                }
                int smooth = 0;
                Number reduced = v;
                for (Number p : {2,3,5,7,11,13}) {
                    if (reduced % p == 0) ++smooth;
                    while (reduced % p == 0) reduced /= p;
                }
                const Features features {
                    bits(v)/max_bits, bits(recipe.left)/max_bits, bits(recipe.right)/max_bits,
                    residual/limit, nearby/limit, gaps/limit, smooth/6.0,
                    double(divides)/basis.values.size(), double(basis.values.size())/puzzle.registers,
                    double(remaining_targets.size())/48.0
                };
                merit -= model.scale * model.predict(features);
            }
            if (model.scale || model.beam > 1) shortlisted.emplace_back(merit, &recipe);
            if (merit > highest || (chosen && merit == highest && v < chosen->out)) {
                chosen = &recipe;
                highest = merit;
            }
        }
        if (!shortlisted.empty()) {
            const size_t rank = std::min<size_t>(basis.setup.size() < 19 ? beam_branch : 0,
                                                shortlisted.size() - 1);
            const auto better = [](const auto& a, const auto& b) {
                return std::make_tuple(-a.first, a.second->out) <
                       std::make_tuple(-b.first, b.second->out);
            };
            std::nth_element(shortlisted.begin(), shortlisted.begin() + rank, shortlisted.end(), better);
            chosen = shortlisted[rank].second;
        }
        if (!chosen) break;
        add(basis, *chosen);
    }

    for (size_t i = 0; i < basis.values.size(); ++i) {
        const Number a = basis.values[i];
        for (size_t j = 0; j <= i; ++j) {
            calculate(a, basis.values[j], puzzle.limit, [&](Step s) {
                if (!basis.contains.count(s.out)) basis.one.emplace(s.out, s);
            });
        }
    }
    basis.dictionary = basis.values;
    for (const auto& [v, _] : basis.one) basis.dictionary.push_back(v);
    std::sort(basis.dictionary.begin(), basis.dictionary.end());
    if (profile.expand) {
        basis.two.reserve(basis.one.size() * basis.values.size());
        for (Number a : basis.dictionary) {
            if (basis.contains.count(a)) continue;
            for (Number b : basis.values) {
                calculate(a, b, puzzle.limit, [&](Step s) {
                    if (!basis.contains.count(s.out) && !basis.one.count(s.out)) {
                        basis.two.emplace(s.out, s);
                    }
                });
            }
        }
        basis.expanded = basis.dictionary;
        for (const auto& [v, _] : basis.two) basis.expanded.push_back(v);
        std::sort(basis.expanded.begin(), basis.expanded.end());
    }
    return basis;
}

class Decomposer {
public:
    Decomposer(const Puzzle& puzzle, const Basis& basis, bool focused, double overshoot = 0)
        : puzzle(puzzle), basis(basis), focused(focused), overshoot(overshoot) {}

    std::vector<Plan> routes(Number target) {
        if (basis.contains.count(target)) return {Plan{}};
        std::vector<Plan> proposed;
        proposed.push_back(focused ? radix(target) : component(target));
        if (auto straight = lookup(target); straight) proposed.push_back(*straight);

        struct Split {
            double rank;
            Number a, q, r;
            bool excess;
        };
        std::vector<Split> splits;
        auto evaluate = [&](Number a, Number q) {
            if (q < 2 || a < 2 || Wide(a) * q > puzzle.limit) return;
            const Number p = a * q;
            const Number r = p > target ? p - target : target - p;
            if (r == target || r == p) return;
            const double rank = estimated(a) + estimated(q) + estimated(r) + 1 + (r != 0)
                              + overshoot * (p > target);
            splits.push_back({rank, a, q, r, p > target});
        };

        const int stride = std::max<int>(1, basis.dictionary.size() / 340);
        for (size_t i = 0; i < basis.dictionary.size(); ++i) {
            const Number a = basis.dictionary[i];
            if (a > target / 2) break;
            if (a < 2 || (i % stride && !basis.contains.count(a))) continue;
            const Number q = target / a;
            evaluate(a, q);
            if (target % a) evaluate(a, q + 1);
            auto pos = std::lower_bound(basis.dictionary.begin(), basis.dictionary.end(), q);
            for (int offset = -2; offset <= 2; ++offset) {
                const int index = static_cast<int>(pos - basis.dictionary.begin()) + offset;
                if (index >= 0 && index < static_cast<int>(basis.dictionary.size())) {
                    evaluate(a, basis.dictionary[index]);
                }
            }
        }
        if (!basis.expanded.empty()) {
            const Number low = Number(1) << std::max(1, bits(target) / 5);
            const Number high = Number(1) << std::min(60, bits(target) * 4 / 5);
            const auto first = std::lower_bound(basis.expanded.begin(), basis.expanded.end(), low);
            const auto last = std::upper_bound(basis.expanded.begin(), basis.expanded.end(), high);
            const size_t increment = std::max<ptrdiff_t>(1, (last - first) / 7600);
            for (size_t i = first - basis.expanded.begin(); i < static_cast<size_t>(last-basis.expanded.begin());
                 i += increment) {
                const Number a = basis.expanded[i];
                const Number q = target / a;
                for (const auto* values : {&basis.dictionary, &basis.expanded}) {
                    const auto close = std::lower_bound(values->begin(), values->end(), q);
                    if (close != values->end()) evaluate(a, *close);
                    if (close != values->begin()) evaluate(a, *std::prev(close));
                }
            }
            // Exact residuals often survive sparsity better than approximate nearest products.
            for (Number r : basis.dictionary) {
                if (r >= target / 4) break;
                for (Number p : {target-r, target+r}) {
                    if (p > puzzle.limit) continue;
                    for (Number a : basis.values) {
                        if (a >= 2 && p % a == 0) evaluate(a, p/a);
                    }
                }
            }
        }
        const auto order = [](const Split& a, const Split& b) {
            return std::tie(a.rank, a.r, a.a, a.q) < std::tie(b.rank, b.r, b.a, b.q);
        };
        const size_t keep = std::min<size_t>(focused ? 42 : 120, splits.size());
        std::partial_sort(splits.begin(), splits.begin() + keep, splits.end(), order);
        std::map<std::pair<Number,Number>, int> variations;
        Numbers products;
        int distinct = 0;
        for (size_t i = 0; i < keep; ++i) {
            const auto [rank, a, q, r, excess] = splits[i];
            const Number product = a * q;
            if (focused) {
                if (!products.insert(product).second && i >= 14) continue;
            } else {
                if (++variations[std::minmax(a,q)] > 1) continue;
                if (++distinct > 53) break;
            }
            Plan plan;
            Numbers known = basis.contains;
            for (Number part : {a, q, r}) if (part) combine(plan, component(part), known);
            if (known.insert(product).second) plan.push_back({product, a, q, '*'});
            if (r && known.insert(target).second) {
                plan.push_back({target, product, r, excess ? '-' : '+'});
            }
            proposed.push_back(std::move(plan));
        }

        std::stable_sort(proposed.begin(), proposed.end(),
                         [](const Plan& a, const Plan& b) { return a.size() < b.size(); });
        std::vector<Plan> retained;
        std::vector<std::vector<Number>> signatures;
        for (auto& plan : proposed) {
            if (retained.size() >= 14 || (!retained.empty() && plan.size() > retained.front().size() + 2)) break;
            std::vector<Number> signature;
            for (const auto& step : plan) signature.push_back(step.out);
            std::sort(signature.begin(), signature.end());
            if (std::find(signatures.begin(), signatures.end(), signature) != signatures.end()) continue;
            signatures.push_back(std::move(signature));
            retained.push_back(std::move(plan));
        }
        return retained;
    }

    std::vector<Option> shared_target_routes(Number target) {
        struct Anchor {
            Number value, a, b, remainder;
            char op;
            bool excess;
            std::vector<Number> inputs;
        };
        std::vector<Anchor> matches;
        auto collect = [&](Number p, Number a, Number b, char op, std::vector<Number> inputs) {
            if (!p || p > puzzle.limit) return;
            const Number r = p > target ? p - target : target - p;
            if (r > target / 11 || r == target) return;
            matches.push_back({p, a, b, r, op, p > target, std::move(inputs)});
        };
        for (size_t i = 0; i < puzzle.targets.size(); ++i) {
            const Number a = puzzle.targets[i];
            if (a == target) continue;
            collect(a, a, 0, 0, {a});
            for (Number b : basis.values) {
                if (b > 1 && Wide(a) * b <= puzzle.limit) collect(a*b, a,b,'*',{a});
            }
            for (size_t j = 0; j < i; ++j) {
                const Number b = puzzle.targets[j];
                if (b == target) continue;
                calculate(a, b, puzzle.limit, [&](Step step) {
                    if (step.op == '+' || step.op == '-') {
                        collect(step.out, step.left, step.right, step.op, {a,b});
                    }
                });
            }
        }
        std::stable_sort(matches.begin(), matches.end(), [&](const Anchor& a, const Anchor& b) {
            const double first = estimated(a.remainder) + (a.op != 0) + 0.55 * a.inputs.size();
            const double second = estimated(b.remainder) + (b.op != 0) + 0.55 * b.inputs.size();
            return std::make_tuple(first, a.remainder, a.value) <
                   std::make_tuple(second, b.remainder, b.value);
        });
        std::vector<Option> result;
        Numbers seen_products;
        for (const auto& anchor : matches) {
            if (result.size() >= 15) break;
            if (!seen_products.insert(anchor.value).second) continue;
            Plan work;
            if (anchor.remainder) work = component(anchor.remainder);
            Numbers known = basis.contains;
            known.insert(anchor.inputs.begin(), anchor.inputs.end());
            for (const auto& step : work) known.insert(step.out);
            if (anchor.op && known.insert(anchor.value).second) {
                work.push_back({anchor.value, anchor.a, anchor.b, anchor.op});
            }
            if (anchor.remainder && known.insert(target).second) {
                work.push_back({target, anchor.value, anchor.remainder, anchor.excess ? '-' : '+'});
            }
            result.push_back({std::move(work), anchor.inputs});
        }
        return result;
    }

private:
    const Puzzle& puzzle;
    const Basis& basis;
    const bool focused;
    const double overshoot;
    std::unordered_map<Number, std::optional<Plan>> cache;
    std::unordered_map<Number, Plan> components;

    std::optional<Plan> lookup(Number target) {
        if (basis.contains.count(target)) return Plan{};
        if (auto it = basis.one.find(target); it != basis.one.end()) return Plan{it->second};
        if (auto it = basis.two.find(target); it != basis.two.end()) {
            const Step spare = it->second;
            Number parent = basis.contains.count(spare.left) ? spare.right : spare.left;
            return Plan{basis.one.at(parent), spare};
        }
        if (auto it = cache.find(target); it != cache.end()) return it->second;
        std::optional<Plan> result;
        for (Number a : basis.values) {
            partners(target, a, puzzle.limit, [&](Number b, Step last) {
                if (result || b == target) return;
                if (auto it = basis.one.find(b); it != basis.one.end()) {
                    result = Plan{it->second, last};
                }
            });
            if (result) break;
        }
        if (!result) {
            const Number root = static_cast<Number>(std::sqrt(static_cast<long double>(target)));
            if (Wide(root) * root == target) {
                if (auto it = basis.one.find(root); it != basis.one.end()) {
                    result = Plan{it->second, {target, root, root, '*'}};
                }
            }
        }
        cache.emplace(target, result);
        return result;
    }

    double estimated(Number x) {
        if (!x || basis.contains.count(x)) return 0;
        if (basis.one.count(x)) return 1;
        if (basis.two.count(x)) return 2;
        // Avoid expanding every split. Exact costs are measured on the retained shortlist.
        const double levels = static_cast<double>(bits(x)) / std::max(1, bits(basis.radix) - 1);
        if (auto it = cache.find(x); it != cache.end() && it->second) return it->second->size();
        return 2.1 + std::max(0.0, levels - 1.0) * 0.86;
    }

    Plan binary(Number x) {
        if (auto exact = lookup(x); exact) return *exact;
        Number half = x / 2;
        Plan plan = binary(half);
        if (x % 2 == 0) {
            plan.push_back({x, half, half, '+'});
        } else {
            Numbers seen = basis.contains;
            for (const auto& step : plan) seen.insert(step.out);
            if (!seen.count(x - 1)) plan.push_back({x - 1, half, half, '+'});
            plan.push_back({x, x - 1, 1, '+'});
        }
        return plan;
    }

    Plan radix(Number x) {
        if (auto exact = lookup(x); exact) return *exact;
        if (x < basis.radix || basis.radix <= 1) return binary(x);
        Plan best;
        const Number quotient = x / basis.radix;
        for (Number q : {quotient, quotient + 1}) {
            if (q >= x || Wide(q) * basis.radix > puzzle.limit) continue;
            const Number product = q * basis.radix;
            const Number r = product > x ? product - x : x - product;
            // The rounded-up variant can re-enter the calculation of x through its carry.
            if (q != quotient && (q >= basis.radix || r >= x)) continue;
            Plan plan;
            Numbers seen = basis.contains;
            combine(plan, radix(q), seen);
            if (r) combine(plan, r < basis.radix ? binary(r) : radix(r), seen);
            if (seen.insert(product).second) plan.push_back({product, q, basis.radix, '*'});
            if (r && seen.insert(x).second) plan.push_back({x, product, r, product > x ? '-' : '+'});
            if (best.empty() || plan.size() < best.size()) best = std::move(plan);
        }
        if (best.empty()) return binary(x);
        return best;
    }

    Plan component(Number x) {
        if (auto direct = lookup(x); direct) return *direct;
        if (auto it = components.find(x); it != components.end()) return it->second;
        Plan best = radix(x);
        if (best.size() > 3 && !basis.two.empty()) {
            for (Number a : basis.values) {
                partners(x, a, puzzle.limit, [&](Number b, Step last) {
                    if (best.size() <= 3 || b == x || !basis.two.count(b)) return;
                    best = *lookup(b);
                    best.push_back(last);
                });
                if (best.size() <= 3) break;
            }
        }
        if (best.size() > 3) {
            for (Number a : basis.dictionary) {
                const auto left = basis.one.find(a);
                if (left == basis.one.end()) continue;
                partners(x, a, puzzle.limit, [&](Number b, Step last) {
                    if (best.size() <= 3 || b == x) return;
                    if (auto right = basis.one.find(b); right != basis.one.end()) {
                        best = Plan{left->second, right->second, last};
                    }
                });
                if (best.size() <= 3) break;
            }
        }
        if (best.size() > 5 && !basis.expanded.empty()) {
            const Number low = Number(1) << std::max(1, bits(x) / 4);
            auto first = std::lower_bound(basis.dictionary.begin(), basis.dictionary.end(), low);
            const size_t start = first - basis.dictionary.begin();
            const size_t stride = std::max<size_t>(1, (basis.dictionary.size() - start) / 120);
            for (size_t i = start; i < basis.dictionary.size(); i += stride) {
                Number a = basis.dictionary[i];
                if (a > x/2) break;
                const Number nominal = x / a;
                const auto closest = std::lower_bound(basis.expanded.begin(), basis.expanded.end(), nominal);
                std::array<Number,4> quotients{nominal, nominal+1, nominal, nominal};
                if (closest != basis.expanded.end()) quotients[2] = *closest;
                if (closest != basis.expanded.begin()) quotients[3] = *std::prev(closest);
                for (Number q : quotients) {
                    if (q < 2 || Wide(a)*q > puzzle.limit) continue;
                    const auto quotient = lookup(q);
                    if (!quotient) continue;
                    const Number p = a*q;
                    const Number r = p > x ? p-x : x-p;
                    if (r == x) continue;
                    const auto residue = r ? lookup(r) : std::optional<Plan>(Plan{});
                    if (!residue) continue;
                    Numbers known = basis.contains;
                    Plan option;
                    combine(option, *lookup(a), known);
                    combine(option, *quotient, known);
                    combine(option, *residue, known);
                    if (known.insert(p).second) option.push_back({p,a,q,'*'});
                    if (r && known.insert(x).second) option.push_back({x,p,r,p>x ? '-' : '+'});
                    if (option.size() < best.size()) best = std::move(option);
                }
                if (best.size() <= 4) break;
            }
        }
        components.emplace(x, best);
        return best;
    }
};

Plan select_joint(const Puzzle& puzzle, const Basis& basis,
                  const std::vector<std::vector<Option>>& plans, uint64_t seed,
                  double residual_bias) {
    std::mt19937_64 random(seed);
    std::vector<unsigned char> finished(plans.size());
    Plan result = basis.setup;
    Numbers known = basis.contains;
    for (size_t round = 0; round < plans.size(); ++round) {
        std::unordered_map<Number, int> support;
        std::unordered_map<Number, double> unlock;
        for (size_t t = 0; t < plans.size(); ++t) {
            if (finished[t] || known.count(puzzle.targets[t])) continue;
            Numbers helpful;
            std::unordered_map<Number, double> improvement;
            const size_t reference = plans[t].front().steps.size();
            for (const auto& [plan, external] : plans[t]) {
                if (external.empty()) {
                    for (const auto& step : plan) if (!known.count(step.out)) helpful.insert(step.out);
                    continue;
                }
                const size_t unresolved = std::count_if(external.begin(), external.end(),
                    [&](Number v) { return !known.count(v); });
                if (!unresolved) {
                    for (const auto& step : plan) if (!known.count(step.out)) helpful.insert(step.out);
                } else if (plan.size() < reference) {
                    for (Number v : external) {
                        if (!known.count(v)) improvement[v] = std::max(improvement[v],
                            static_cast<double>(reference - plan.size()) / unresolved);
                    }
                }
            }
            for (Number value : helpful) ++support[value];
            for (const auto& [v, score] : improvement) unlock[v] += score;
        }
        size_t chosen = plans.size();
        const Plan* route = nullptr;
        double best = std::numeric_limits<double>::infinity();
        for (size_t t = 0; t < plans.size(); ++t) {
            if (finished[t] || known.count(puzzle.targets[t])) continue;
            for (const auto& [plan, external] : plans[t]) {
                if (std::any_of(external.begin(), external.end(), [&](Number v) { return !known.count(v); })) {
                    continue;
                }
                double charge = 0;
                for (const auto& step : plan) {
                    if (!known.count(step.out)) {
                        charge += 1.0 - residual_bias * std::min(4, support.at(step.out) - 1);
                    }
                }
                charge -= 0.18 * std::min(8.0, unlock[puzzle.targets[t]]);
                charge += 0.13 * double(random() % 1024) / 1024;
                if (charge < best) {
                    best = charge;
                    chosen = t;
                    route = &plan;
                }
            }
        }
        if (!route) break;
        combine(result, *route, known);
        finished[chosen] = true;
    }
    Plan pruned;
    Numbers demand(puzzle.targets.begin(), puzzle.targets.end());
    for (auto it = result.rbegin(); it != result.rend(); ++it) {
        if (demand.erase(it->out)) {
            pruned.push_back(*it);
            demand.insert(it->left);
            demand.insert(it->right);
        }
    }
    std::reverse(pruned.begin(), pruned.end());
    return pruned;
}

std::optional<std::vector<Instruction>> allocate(const Puzzle& puzzle, const Plan& plan,
                                                 uint64_t seed, int attempt, int& peak) {
    const size_t n = plan.size();
    std::unordered_map<Number, int> uses, locations, producers;
    std::vector<std::vector<int>> consumers(n);
    std::vector<int> waiting(n), available, order(n), free;
    std::mt19937_64 random(seed);
    for (size_t i = 0; i < n; ++i) producers.emplace(plan[i].out, i);
    for (size_t i = 0; i < n; ++i) {
        order[i] = attempt > 1 ? static_cast<int>(random() % 4096) : static_cast<int>(i);
        for (Number source : {plan[i].left, plan[i].right}) {
            ++uses[source];
            if (auto it = producers.find(source); it != producers.end()) {
                consumers[it->second].push_back(i);
                ++waiting[i];
            }
        }
        if (!waiting[i]) available.push_back(i);
    }
    for (int reg = 0; reg < puzzle.registers; ++reg) {
        if (static_cast<size_t>(reg) < puzzle.starts.size() && uses[puzzle.starts[reg]]) {
            locations[puzzle.starts[reg]] = reg;
        } else {
            free.push_back(reg);
        }
    }
    peak = puzzle.registers - free.size();
    std::vector<Instruction> program;
    while (!available.empty()) {
        auto priority = [&](int node) {
            const auto& [value,a,b,op] = plan[node];
            const int dies = a == b ? uses[a] == 2 : (uses[a] == 1) + (uses[b] == 1);
            const int delta = (uses[value] > 0) - dies;
            return std::make_tuple(free.empty() && dies == 0, attempt == 0 ? 0 : delta, order[node]);
        };
        auto pick = std::min_element(available.begin(), available.end(),
            [&](int a, int b) { return priority(a) < priority(b); });
        if (std::get<0>(priority(*pick))) return std::nullopt;
        const int node = *pick;
        *pick = available.back();
        available.pop_back();
        const auto [value,a,b,op] = plan[node];
        const int ra = locations.at(a), rb = locations.at(b);
        for (Number source : {a,b}) if (--uses[source] == 0) free.push_back(locations.at(source));
        const int dest = free.back();
        program.push_back({op,ra,rb,dest});
        if (uses[value]) {
            free.pop_back();
            locations[value] = dest;
        }
        peak = std::max(peak, puzzle.registers - static_cast<int>(free.size()));
        for (int user : consumers[node]) if (--waiting[user] == 0) available.push_back(user);
    }
    if (program.size() != n) throw std::runtime_error("dependency graph is cyclic or incomplete");
    return program;
}

Result solve(Puzzle puzzle, uint64_t seed, bool quick, const std::optional<Profile>& tuned,
             const ValueModel& model) {
    using Clock = std::chrono::steady_clock;
    const auto deadline = Clock::now() + std::chrono::seconds(23);
    std::sort(puzzle.targets.begin(), puzzle.targets.end());
    std::optional<Result> best;
    const std::vector<Profile> scenarios = tuned ? std::vector<Profile>(model.beam, *tuned) : quick
        ? std::vector<Profile>{{128,false,false,24}}
        : std::vector<Profile>{
            {32,false,false,38}, {128,false,false,38}, {512,false,false,38}, {2048,false,false,38},
            {36,false,true,34}, {125,false,true,38}, {625,false,true,34}, {840,false,true,38},
            {128,true,true,36}, {512,true,true,38}, {1024,true,false,34}, {125,true,false,38},
        };
    int completed = 0;
    double best_reward_cost = std::numeric_limits<double>::infinity();
    for (const auto& parameters : scenarios) {
        if (Clock::now() >= deadline) break;
        const Basis basis = make_basis(puzzle, parameters, model, completed);
        Decomposer decomposer(puzzle, basis, !parameters.expand && !parameters.shared,
                              parameters.overshoot_cost);
        std::vector<std::vector<Option>> choices;
        int residual_max = 0;
        for (Number target : puzzle.targets) {
            if (Clock::now() >= deadline) break;
            auto base = decomposer.routes(target);
            residual_max = std::max(residual_max, static_cast<int>(base.front().size()));
            std::vector<Option> options;
            for (auto& plan : base) options.push_back({std::move(plan),{}});
            if (parameters.shared) {
                auto shared = decomposer.shared_target_routes(target);
                for (auto& option : shared) options.push_back(std::move(option));
            }
            choices.push_back(std::move(options));
        }
        if (choices.size() != puzzle.targets.size()) break;
        ++completed;
        for (int trial = 0; trial < (quick ? 2 : 10); ++trial) {
            const Plan chosen = select_joint(puzzle, basis, choices, seed + trial * 104729,
                                             (trial % 3) * parameters.reuse);
            if (chosen.size() >= best_reward_cost) continue;
            for (int attempt = 0; attempt < 16; ++attempt) {
                int peak = 0;
                auto placed = allocate(puzzle, chosen, seed + attempt * 1321, attempt, peak);
                if (placed) {
                    const double price = placed->size() + parameters.pressure *
                                         std::max(0, peak - (puzzle.registers - 8));
                    if (price >= best_reward_cost) continue;
                    const int basis_ops = std::count_if(chosen.begin(), chosen.end(),
                        [&](const Step& step) { return basis.contains.count(step.out); });
                    best = Result{std::move(*placed), static_cast<int>(basis.values.size()),
                                  basis_ops, residual_max, 0, 0, 0};
                    best_reward_cost = price;
                    if (!parameters.pressure) break;
                }
            }
        }
    }
    if (!best && completed < static_cast<int>(scenarios.size())) {
        throw std::runtime_error("search cutoff reached before a standalone program fit the register budget");
    }
    if (!best) throw std::runtime_error("all standalone constructions exceeded the register budget");
    best->scenarios_completed = completed;
    best->scenarios_planned = scenarios.size();
    return std::move(*best);
}

int main(int argc, char** argv) {
    bool quick = false;
    std::optional<Profile> tuned;
    ValueModel model;
    for (int arg = 1; arg < argc; ++arg) {
        const std::string option = argv[arg];
        if (option == "--quick") quick = true;
        else if (option == "--profile" && argc - arg > 10) {
            Profile profile{};
            profile.radix = std::stoull(argv[++arg]);
            profile.expand = std::stoi(argv[++arg]);
            profile.shared = std::stoi(argv[++arg]);
            profile.size = std::stoi(argv[++arg]);
            profile.signed_weight = std::stod(argv[++arg]);
            profile.band_weight = std::stod(argv[++arg]);
            profile.overshoot_cost = std::stod(argv[++arg]);
            profile.reuse = std::stod(argv[++arg]);
            profile.pressure = std::stod(argv[++arg]);
            profile.quotient_weight = std::stod(argv[++arg]);
            tuned = profile;
        } else if (option == "--learned" && argc - arg > 3) {
            model.load(argv[arg + 1], std::stod(argv[arg + 2]), std::stoi(argv[arg + 3]));
            arg += 3;
        } else {
            std::cerr << "Unknown or incomplete option " << option << '\n';
            return 2;
        }
    }
    if ((model.scale || model.beam != 1) && (!tuned || model.beam < 1 || model.beam > 8)) return 2;
    Puzzle puzzle;
    int starts, targets;
    uint64_t seed;
    if (!(std::cin >> puzzle.limit >> puzzle.registers >> starts >> targets >> seed)) return 2;
    for (int i = 0; i < starts; ++i) {
        Number value;
        if (!(std::cin >> value)) return 2;
        puzzle.starts.push_back(value);
    }
    for (int i = 0; i < targets; ++i) {
        Number value;
        if (!(std::cin >> value)) return 2;
        puzzle.targets.push_back(value);
    }
    Result result = solve(std::move(puzzle), seed, quick, tuned, model);
    std::cout << result.program.size() << ' ' << result.basis_size << ' ' << result.basis_ops
              << ' ' << result.residual_max << ' ' << result.spills << ' '
              << result.scenarios_completed << ' ' << result.scenarios_planned << '\n';
    for (const auto& step : result.program) {
        std::cout << step.op << ' ' << step.left << ' ' << step.right << ' ' << step.dest << '\n';
    }
}
