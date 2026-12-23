// Search for smaller constructible sets of values, then schedule them on the calculator.
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <queue>
#include <random>
#include <string>
#include <thread>
#include <unordered_map>
#include <vector>

using Value = uint64_t;

struct Puzzle {
    std::string id;
    Value limit;
    int registers, baseline, original_count;
    std::vector<Value> seeds, targets, values;
};

struct Recipe {
    char op;
    int a, b, result;
};

struct Instruction {
    char op;
    int a, b, dest;
};

template <class Visit>
void operations(Value a, Value b, Value limit, Visit visit) {
    if (a <= limit - b) visit(a + b, '+', false);
    if (a <= limit / b) visit(a * b, '*', false);
    if (a > b) visit(a - b, '-', false);
    if (b > a) visit(b - a, '-', true);
    if (a % b == 0) visit(a / b, '/', false);
    if (b > a && b % a == 0) visit(b / a, '/', true);
}

struct Hub {
    Value value;
    int score;
};

std::vector<Hub> discover_hubs(const Puzzle& puzzle, int count) {
    if (count == 0) return {};
    struct Support {
        int sinks = 0;
        int last_sink = -1;
        int best_origin_penalty = 2;
        bool buildable = false;
    };

    std::unordered_map<Value, Support> supports;
    const auto& values = puzzle.values;
    const int size = static_cast<int>(values.size());
    for (int a = 0; a < size; ++a) {
        for (int b = 0; b <= a; ++b) {
            operations(values[a], values[b], puzzle.limit, [&](Value result, char, bool) {
                auto& support = supports[result];
                support.buildable = true;
                const int penalty = (a >= puzzle.original_count) + (b >= puzzle.original_count);
                support.best_origin_penalty = std::min(support.best_origin_penalty, penalty);
            });
        }
    }
    for (Value value : values) supports.erase(value);
    for (int target = 0; target < size; ++target) {
        for (Value other : values) {
            operations(values[target], other, puzzle.limit, [&](Value value, char, bool) {
                auto it = supports.find(value);
                if (it == supports.end() || it->second.last_sink == target) return;
                it->second.last_sink = target;
                it->second.sinks += 1;
            });
        }
    }
    std::vector<Hub> hubs;
    for (const auto& [value, support] : supports) {
        if (support.buildable && support.sinks >= 3) {
            int score = support.sinks * 4 - support.best_origin_penalty;
            hubs.push_back({value, score});
        }
    }
    const auto by_support = [](const Hub& a, const Hub& b) {
        if (a.score != b.score) return a.score > b.score;
        return a.value < b.value;
    };
    if (static_cast<int>(hubs.size()) > count) {
        std::nth_element(hubs.begin(), hubs.begin() + count, hubs.end(), by_support);
        hubs.resize(count);
    }
    std::sort(hubs.begin(), hubs.end(), by_support);
    return hubs;
}

class Search {
public:
    Search(const Puzzle& puzzle, int hub_count)
        : puzzle(puzzle), base_count(static_cast<int>(puzzle.values.size())) {
        auto values = puzzle.values;
        for (const auto& hub : discover_hubs(puzzle, hub_count)) values.push_back(hub.value);
        const int size = static_cast<int>(values.size());
        std::unordered_map<Value, int> index;
        for (int i = 0; i < size; ++i) index.emplace(values[i], i);
        for (Value seed : puzzle.seeds) seeds.push_back(index.at(seed));
        for (Value target : puzzle.targets) targets.push_back(index.at(target));
        required.resize(size);
        for (int seed : seeds) required[seed] = true;
        for (int target : targets) required[target] = true;
        seen.resize(size);
        chosen.resize(size);
        incident.resize(size);

        for (int a = 0; a < size; ++a) {
            for (int b = 0; b <= a; ++b) {
                operations(values[a], values[b], puzzle.limit, [&](Value value, char op, bool swap) {
                    auto it = index.find(value);
                    if (it == index.end() || it->second == a || it->second == b) return;
                    const int result = it->second;
                    incident[a].push_back({op, a, b, result});
                    if (a != b) incident[b].push_back({op, b, a, result});
                    if (swap) {
                        std::swap(incident[a].back().a, incident[a].back().b);
                        if (a != b) std::swap(incident[b].back().a, incident[b].back().b);
                    }
                });
            }
        }
        for (int i = 0; i < size; ++i) {
            for (const auto& recipe : incident[i]) {
                const int other = recipe.a == i ? recipe.b : recipe.a;
                edges.emplace_back(other, recipe.result);
            }
            offsets.push_back(static_cast<int>(edges.size()));
        }
    }

    std::vector<Instruction> run(int trials, uint64_t seed) {
        std::mt19937_64 random(seed);
        std::vector<Instruction> best;
        auto best_size = static_cast<size_t>(puzzle.baseline);
        const int size = static_cast<int>(seen.size());
        std::vector<int> order;
        for (int i = 0; i < size; ++i) {
            if (!required[i]) order.push_back(i);
        }
        std::vector<unsigned char> enabled(size);
        for (int trial = 0; trial <= trials; ++trial) {
            std::fill(enabled.begin(), enabled.end(), 1);
            if (trial == 0) {
                std::fill(enabled.begin() + puzzle.original_count, enabled.end(), 0);
                std::reverse(order.begin(), order.end());
            } else {
                std::shuffle(order.begin(), order.end(), random);
                if (trial % 4 == 1) {
                    std::fill(enabled.begin() + base_count, enabled.end(), 0);
                } else if (trial % 4 == 2) {
                    // Keep a few new values through the first round of deletions.
                    std::stable_partition(order.begin(), order.end(), [&](int i) { return i < base_count; });
                    for (int i = base_count; i < size; ++i) enabled[i] = random() % 4 == 0;
                } else if (trial % 4 == 3) {
                    std::stable_partition(order.begin(), order.end(), [&](int i) {
                        return i >= puzzle.original_count && i < base_count;
                    });
                }
            }
            for (int node : order) {
                if (!enabled[node]) continue;
                enabled[node] = 0;
                if (!reachable(enabled)) enabled[node] = 1;
            }
            const int active = static_cast<int>(std::count(enabled.begin(), enabled.end(), 1));
            if (active - static_cast<int>(seeds.size()) >= static_cast<int>(best_size)) continue;
            select_recipes(enabled);
            auto candidate = schedule(random);
            if (!candidate.empty() && candidate.size() < best_size) {
                best_size = candidate.size();
                best = std::move(candidate);
            }
        }
        auto mutated = rebuild(trials, random, best_size);
        if (!mutated.empty()) return mutated;
        return best;
    }

private:
    const Puzzle& puzzle;
    const int base_count;
    std::vector<int> seeds, targets, offsets{0}, queue;
    std::vector<std::vector<Recipe>> incident;
    std::vector<std::pair<int, int>> edges;
    std::vector<unsigned char> required;
    std::vector<uint32_t> seen;
    uint32_t generation = 0;
    std::vector<Recipe> chosen;

    std::vector<Instruction> rebuild(int trials, std::mt19937_64& random, size_t best_size) {
        const int size = static_cast<int>(seen.size());
        std::vector<Instruction> best;
        std::vector<unsigned char> incumbent(size), state(size), forbidden(size), needed(size);
        std::fill(incumbent.begin(), incumbent.begin() + puzzle.original_count, 1);
        state = incumbent;
        auto state_size = static_cast<size_t>(puzzle.original_count - seeds.size());
        std::vector<int> optional;
        std::vector<int> cost(size), penalty(size);
        for (int trial = 0; trial < trials; ++trial) {
            if (trial % 24 == 0) {
                state = incumbent;
                state_size = std::count(state.begin(), state.end(), 1) - seeds.size();
            }
            optional.clear();
            for (int i = 0; i < size; ++i) {
                if (state[i] && !required[i]) optional.push_back(i);
                penalty[i] = state[i] ? 1 : 100 + static_cast<int>(random() % 24);
            }
            if (optional.empty()) break;
            std::fill(forbidden.begin(), forbidden.end(), 0);
            const int cuts = std::min<int>(optional.size(), 1 + random() % (trial % 3 == 0 ? 4 : 2));
            for (int i = 0; i < cuts; ++i) {
                const int selected = i + random() % (optional.size() - i);
                std::swap(optional[i], optional[selected]);
                forbidden[optional[i]] = 1;
            }
            std::fill(needed.begin(), needed.end(), 0);
            if (!repair(forbidden, penalty, cost, needed)) continue;
            const auto estimate = std::count(needed.begin(), needed.end(), 1) - seeds.size();
            if (estimate < best_size) {
                auto candidate = schedule(random);
                if (!candidate.empty() && candidate.size() < best_size) {
                    best_size = candidate.size();
                    best = std::move(candidate);
                    incumbent = needed;
                }
            }
            const size_t slack = trial % 24 < 15 ? 2 : 0;
            if (estimate <= state_size + 1 && estimate <= best_size + slack) {
                state = needed;
                state_size = estimate;
            }
        }
        return best;
    }

    bool repair(const std::vector<unsigned char>& forbidden, const std::vector<int>& penalty,
                std::vector<int>& cost, std::vector<unsigned char>& needed) {
        constexpr int infinity = std::numeric_limits<int>::max() / 4;
        ++generation;
        queue.clear();
        std::fill(cost.begin(), cost.end(), infinity);
        using Entry = std::pair<int, int>;
        std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> work;
        for (int seed : seeds) {
            cost[seed] = 0;
            work.emplace(0, seed);
        }
        while (!work.empty()) {
            const auto [distance, node] = work.top();
            work.pop();
            if (distance != cost[node]) continue;
            seen[node] = generation;
            queue.push_back(node);
            for (const auto& recipe : incident[node]) {
                const int other = recipe.a == node ? recipe.b : recipe.a;
                const int result = recipe.result;
                if (!forbidden[result] && seen[other] == generation && seen[result] != generation) {
                    const int shared = node == other ? 0 : cost[other];
                    const int price = distance + shared + penalty[result];
                    if (price >= cost[result]) continue;
                    cost[result] = price;
                    chosen[result] = recipe;
                    work.emplace(price, result);
                }
            }
        }
        for (int target : targets) {
            if (seen[target] != generation) return false;
            needed[target] = 1;
        }
        for (auto it = queue.rbegin(); it != queue.rend(); ++it) {
            int node = *it;
            if (!needed[node] || cost[node] == 0) continue;
            needed[chosen[node].a] = 1;
            needed[chosen[node].b] = 1;
        }
        for (int seed : seeds) needed[seed] = 1;
        return true;
    }

    bool reachable(const std::vector<unsigned char>& enabled) {
        ++generation;
        queue = seeds;
        for (int seed : seeds) seen[seed] = generation;
        for (size_t head = 0; head < queue.size(); ++head) {
            int node = queue[head];
            for (int i = offsets[node]; i < offsets[node + 1]; ++i) {
                auto [other, result] = edges[i];
                if (enabled[result] && seen[result] != generation && seen[other] == generation) {
                    seen[result] = generation;
                    queue.push_back(result);
                }
            }
        }
        return std::all_of(targets.begin(), targets.end(), [&](int target) {
            return seen[target] == generation;
        });
    }

    void select_recipes(const std::vector<unsigned char>& enabled) {
        ++generation;
        queue = seeds;
        for (int seed : seeds) seen[seed] = generation;
        for (size_t head = 0; head < queue.size(); ++head) {
            int node = queue[head];
            for (const auto& recipe : incident[node]) {
                const int other = recipe.a == node ? recipe.b : recipe.a;
                const int result = recipe.result;
                if (enabled[result] && seen[result] != generation && seen[other] == generation) {
                    chosen[result] = recipe;
                    seen[result] = generation;
                    queue.push_back(result);
                }
            }
        }
    }

    std::vector<Instruction> schedule(std::mt19937_64& random) {
        const size_t size = seen.size();
        std::vector<int> uses(size), pending(size), rank(size);
        std::vector<std::vector<int>> consumers(size);
        std::vector<unsigned char> seed_node(size), needed(size);
        for (int seed : seeds) seed_node[seed] = 1;
        for (int target : targets) needed[target] = 1;

        for (auto it = queue.rbegin(); it != queue.rend(); ++it) {
            int result = *it;
            if (!needed[result] || seed_node[result]) continue;
            auto [op, a, b, ignored] = chosen[result];
            for (int source : {a, b}) {
                ++uses[source];
                needed[source] = 1;
            }
            consumers[a].push_back(result);
            pending[result] = !seed_node[a];
            if (a != b) {
                consumers[b].push_back(result);
                pending[result] += !seed_node[b];
            }
        }
        std::vector<int> ready;
        std::vector<int> nodes;
        for (int node : queue) {
            if (!needed[node] || seed_node[node]) continue;
            if (pending[node] == 0) ready.push_back(node);
            nodes.push_back(node);
        }

        for (int attempt = 0; attempt < 18; ++attempt) {
            auto open = ready;
            auto remaining = uses;
            auto deps = pending;
            std::vector<int> reg(size, -1);
            std::vector<int> free_regs;
            std::vector<Instruction> program;
            for (int i = 0; i < puzzle.registers; ++i) {
                if (i < static_cast<int>(seeds.size()) && uses[seeds[i]]) reg[seeds[i]] = i;
                else free_regs.push_back(i);
            }
            for (int i : nodes) rank[i] = attempt < 2 ? -i : static_cast<int>(random() % 1000);
            while (!open.empty()) {
                const auto priority = [&](int node) {
                    auto [op, a, b, ignored] = chosen[node];
                    int freed = (remaining[a] == 1 && a != b)
                              + (remaining[b] == 1 && a != b)
                              + (a == b && remaining[a] == 2);
                    const int net = freed - (uses[node] > 0);
                    return std::pair(attempt == 0 ? 0 : net, rank[node]);
                };
                auto best = std::max_element(open.begin(), open.end(), [&](int a, int b) {
                    return priority(a) < priority(b);
                });
                const int node = *best;
                *best = open.back();
                open.pop_back();
                auto [op, a, b, ignored] = chosen[node];
                if (reg[a] < 0 || reg[b] < 0) break;
                const int ra = reg[a], rb = reg[b];
                for (int source : {a, b}) {
                    if (--remaining[source] == 0) free_regs.push_back(reg[source]);
                }
                if (free_regs.empty()) break;
                int dest = free_regs.back();
                program.push_back({op, ra, rb, dest});
                if (uses[node] > 0) {
                    free_regs.pop_back();
                    reg[node] = dest;
                }
                for (int consumer : consumers[node]) {
                    if (--deps[consumer] == 0) open.push_back(consumer);
                }
            }
            if (program.size() == nodes.size()) return program;
        }
        return {};
    }
};

int main(int argc, char** argv) {
    if (argc != 7) return 2;
    std::ifstream input(argv[1]);
    std::ofstream output(argv[2]);
    if (!input || !output) return 2;
    const int trials = std::stoi(argv[3]);
    const int workers = std::max(1, std::stoi(argv[4]));
    const int hubs = std::stoi(argv[5]);
    const uint64_t seed = std::stoull(argv[6]);

    std::vector<Puzzle> puzzles;
    Puzzle puzzle;
    int nseeds, ntargets, nvalues;
    while (input >> puzzle.id >> puzzle.limit >> puzzle.registers >> puzzle.baseline
                 >> nseeds >> ntargets >> puzzle.original_count >> nvalues) {
        puzzle.seeds.resize(nseeds);
        puzzle.targets.resize(ntargets);
        puzzle.values.resize(nvalues);
        for (auto* values : {&puzzle.seeds, &puzzle.targets, &puzzle.values}) {
            for (Value& value : *values) if (!(input >> value)) return 2;
        }
        puzzles.push_back(puzzle);
    }
    std::vector<std::vector<Instruction>> results(puzzles.size());
    std::atomic<size_t> next{0}, finished{0};
    std::atomic<int> saved{0};
    auto work = [&] {
        for (size_t i = next++; i < puzzles.size(); i = next++) {
            const auto& row = puzzles[i];
            Search search(row, hubs);
            results[i] = search.run(trials, seed + i * 1009);
            if (!results[i].empty()) saved += row.baseline - static_cast<int>(results[i].size());
            const size_t count = ++finished;
            if (count % 100 == 0) std::cerr << count << " puzzles searched, " << saved << " steps saved\n";
        }
    };
    std::vector<std::thread> threads;
    for (int i = 0; i < workers; ++i) threads.emplace_back(work);
    for (auto& thread : threads) thread.join();
    for (size_t i = 0; i < results.size(); ++i) {
        const auto& program = results[i];
        if (program.empty()) continue;
        output << puzzles[i].id << ' ' << program.size() << '\n';
        for (auto [op, a, b, dest] : program) output << op << ' ' << a << ' ' << b << ' ' << dest << '\n';
    }
    return output ? 0 : 2;
}
