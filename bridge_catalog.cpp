// Find arithmetic values that can connect several existing graph regions.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using Value = std::uint64_t;

template <typename Visit>
void arithmetic(Value high, Value low, Value limit, Visit visit) {
    if (high <= limit - low) visit(high + low, high, low, '+');
    if (high <= limit / low) visit(high * low, high, low, '*');
    if (high != low) visit(high - low, high, low, '-');
    if (high % low == 0) visit(high / low, high, low, '/');
}

struct Bridge {
    int use_count = 0;
    int weight = 0;
    Value last_output = 0;
};

int main() {
    Value limit;
    std::size_t n, target_count, width;
    if (!(std::cin >> limit >> n >> target_count >> width)) return 1;
    std::vector<Value> values(n);
    for (auto& v : values) if (!(std::cin >> v) || v == 0 || v > limit) return 1;
    std::unordered_set<Value> targets;
    for (std::size_t i = 0; i < target_count; ++i) {
        Value v;
        if (!(std::cin >> v)) return 1;
        targets.insert(v);
    }
    std::sort(values.begin(), values.end());
    std::unordered_set<Value> pool(values.begin(), values.end());

    for (int wave = 0; wave < 2; ++wave) {
        // Scan inverse recipes, then keep only candidates reachable in one forward operation.
        std::unordered_map<Value, Bridge> proposals;
        for (Value output : values) {
            const auto propose = [&](Value v, Value, Value, char) {
                if (pool.count(v)) return;
                Bridge& bridge = proposals[v];
                if (bridge.last_output == output) return;
                ++bridge.use_count;
                bridge.weight += targets.count(output) ? 4 : 1;
                bridge.last_output = output;
            };
            for (Value operand : values) {
                if (operand != output)
                    arithmetic(std::max(operand, output), std::min(operand, output), limit, propose);
            }
        }

        std::unordered_set<Value> reachable;
        for (std::size_t i = 0; i < values.size(); ++i) {
            for (std::size_t j = 0; j <= i; ++j) {
                arithmetic(values[i], values[j], limit, [&](Value v, Value, Value, char) {
                    auto candidate = proposals.find(v);
                    if (candidate == proposals.end()) return;
                    // A new value must have a use beyond closing the inverse of its own recipe.
                    const int self_outputs = values[i] == values[j] ? 1 : 2;
                    if (candidate->second.use_count > self_outputs) reachable.insert(v);
                });
            }
        }
        std::vector<Value> ranked(reachable.begin(), reachable.end());
        std::sort(ranked.begin(), ranked.end(), [&](Value a, Value b) {
            const auto& ra = proposals.at(a);
            const auto& rb = proposals.at(b);
            if (ra.weight != rb.weight) return ra.weight > rb.weight;
            if (ra.use_count != rb.use_count) return ra.use_count > rb.use_count;
            return a < b;
        });
        ranked.resize(std::min(ranked.size(), width));
        pool.insert(ranked.begin(), ranked.end());
        values.insert(values.end(), ranked.begin(), ranked.end());
        std::sort(values.begin(), values.end());
    }
    for (std::size_t i = 0; i < values.size(); ++i) {
        for (std::size_t j = 0; j <= i; ++j) {
            arithmetic(values[i], values[j], limit, [&](Value v, Value a, Value b, char op) {
                if (v != a && v != b && pool.count(v)) std::cout << op << ' ' << a << ' ' << b << ' ' << v << '\n';
            });
        }
    }
}
