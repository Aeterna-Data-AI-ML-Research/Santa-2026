#pragma once

#include <array>

namespace factor_forest {

using U64 = uint64_t;
using U128 = __uint128_t;

inline U64 multiply(U64 a, U64 b, U64 n) {
    return static_cast<U64>(U128(a)*b % n);
}

inline U64 power(U64 a, U64 e, U64 n) {
    U64 result = 1;
    while (e) {
        if (e & 1) result = multiply(result,a,n);
        a = multiply(a,a,n);
        e >>= 1;
    }
    return result;
}

inline bool prime(U64 n) {
    if (n < 2) return false;
    for (U64 p : {2,3,5,7,11,13,17,19,23,29,31,37}) {
        if (n%p == 0) return n == p;
    }
    const int shift = __builtin_ctzll(n-1);
    const U64 odd = (n-1) >> shift;
    // Deterministic Miller-Rabin bases for unsigned 64-bit inputs.
    for (U64 base : {2ULL,325ULL,9375ULL,28178ULL,450775ULL,9780504ULL,1795265022ULL}) {
        if (base%n == 0) continue;
        U64 z = power(base%n, odd, n);
        if (z == 1 || z == n-1) continue;
        int exponent = 1;
        for (; exponent < shift; ++exponent) {
            z = multiply(z,z,n);
            if (z == n-1) break;
        }
        if (exponent == shift) return false;
    }
    return true;
}

template<class Rng>
U64 split(U64 n, Rng& rng, int& budget) {
    if (!(n&1)) return 2;
    for (int trial = 0; trial < 3 && budget > 0; ++trial) {
        const U64 c = 1 + rng()%(n-1);
        U64 y = 1 + rng()%(n-1);
        U64 x = 0, last = y, g = 1;
        size_t run = 1;
        auto next = [&](U64 v) { return (multiply(v,v,n) + c)%n; };
        while (g == 1 && budget > 0) {
            x = y;
            const size_t count = std::min(run, static_cast<size_t>(budget));
            budget -= static_cast<int>(count);
            for (size_t i = 0; i < count; ++i) y = next(y);
            for (size_t i = 0; i < run && g == 1 && budget > 0; i += 48) {
                const size_t chunk = std::min({size_t(48), run-i, static_cast<size_t>(budget)});
                budget -= static_cast<int>(chunk);
                last = y;
                U64 product = 1;
                for (size_t j = 0; j < chunk; ++j) {
                    y = next(y);
                    product = multiply(product, x>y ? x-y : y-x, n);
                }
                g = std::gcd(product,n);
            }
            run *= 2;
        }
        if (g == n) {
            do {
                last = next(last);
                g = std::gcd(x>last ? x-last : last-x,n);
                --budget;
            } while (g == 1 && budget > 0);
        }
        if (1 < g && g < n) return g;
    }
    return 0;
}

template<class Rng>
bool factor(U64 n, Rng& rng, int& budget, std::vector<U64>& result) {
    if (n == 1) return true;
    if (prime(n)) {
        result.push_back(n);
        return true;
    }
    const U64 divisor = split(n, rng, budget);
    if (!divisor) {
        // An unresolved composite is still an exact factor of the original number.
        result.push_back(n);
        return false;
    }
    const bool left = factor(divisor,rng,budget,result);
    const bool right = factor(n/divisor,rng,budget,result);
    return left && right;
}

template<class Rng>
std::vector<U64> divisors(U64 n, Rng& rng, bool& complete) {
    std::vector<U64> factors;
    U64 remainder=n;
    for (U64 p : {2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97}) {
        while (remainder%p == 0) {
            remainder/=p;
            factors.push_back(p);
        }
    }
    int budget=2300;
    complete=factor(remainder,rng,budget,factors);
    std::sort(factors.begin(),factors.end());
    std::vector<U64> values{1};
    for (size_t i=0; i<factors.size(); ) {
        size_t next=i+1;
        while (next<factors.size() && factors[next]==factors[i]) ++next;
        const size_t existing=values.size();
        U64 coefficient=1;
        for (size_t j=i; j<next; ++j) {
            coefficient*=factors[i];
            for (size_t k=0; k<existing; ++k) values.push_back(values[k]*coefficient);
        }
        i=next;
    }
    std::sort(values.begin(),values.end());
    values.erase(std::unique(values.begin(),values.end()),values.end());
    return values;
}

struct Hit {
    U64 target, cofactor, residual, product;
};

struct Hub {
    U64 anchor;
    std::vector<Hit> hits;
    int coverage;
    int repeated_residual;
};

struct Library {
    std::vector<Hub> hubs;
    size_t products = 0;
    size_t completely_factored = 0;
    size_t paired_probes = 0;
};

// Derive repeated factors from shifted targets before selecting the retained graph.
// Neither endpoint of a proposed divisor pair has to occur in the reference.
template<class Puzzle, class Rng>
Library make_library(const Puzzle& puzzle, Rng& rng) {
    Library library;
    if (puzzle.targets.empty()) return library;
    const U64 upper = *std::max_element(puzzle.targets.begin(),puzzle.targets.end());
    std::unordered_set<U64> established(puzzle.starts.begin(),puzzle.starts.end());
    std::unordered_map<U64,int> use_count;
    for (const auto& recipe : puzzle.donors.front()) {
        established.insert(recipe.value);
        ++use_count[recipe.left];
        ++use_count[recipe.right];
    }
    std::vector<U64> offsets{0,1,2,3,4,5,6,7,8};
    offsets.insert(offsets.end(),puzzle.starts.begin(),puzzle.starts.end());
    std::array<std::vector<std::pair<int,U64>>,24> bands;
    for (U64 v : established) {
        if (v < 2 || v >= std::min<U64>(upper/24,1ULL<<24)) continue;
        bands[63-__builtin_clzll(v)].emplace_back(use_count[v],v);
    }
    for (auto& band : bands) {
        std::sort(band.begin(),band.end(),std::greater<>());
        if (!band.empty()) offsets.push_back(band[0].second);
        if (band.size()>1 && band[1].first>=2) offsets.push_back(band[1].second);
    }
    std::sort(offsets.begin(),offsets.end());
    offsets.erase(std::unique(offsets.begin(),offsets.end()),offsets.end());

    std::unordered_map<U64,std::vector<Hit>> hits;
    for (U64 t : puzzle.targets) {
        for (U64 r : offsets) {
            if (r>t/10) break;
            for (U64 product : {t-r,t+r}) {
                if (product<64 || product>puzzle.limit) continue;
                bool complete=false;
                const auto factors=divisors(product,rng,complete);
                ++library.products;
                library.completely_factored += complete;
                for (U64 h : factors) {
                    if (h<64 || h>product/2) continue;
                    hits[h].push_back({t,product/h,r,product});
                }
                if (!r) break;
            }
        }
    }

    // Equal offsets make a factor divide a target difference. Opposite
    // offsets make it divide their sum. Neither offset must be in the input
    // dictionary, which is how this pass discovers new cohort residuals.
    const auto lift = [&](U64 t,U64 h) {
        const U64 low=t%h;
        U64 q=t/h, r=low;
        if (low>h-low && U128(q+1)*h<=puzzle.limit) {
            ++q;
            r=h-low;
        }
        return Hit{t,q,r,q*h};
    };
    for (size_t i=0; i<puzzle.targets.size(); ++i) {
        for (size_t j=0; j<i; ++j) {
            const U64 high=std::max(puzzle.targets[i],puzzle.targets[j]);
            const U64 low=std::min(puzzle.targets[i],puzzle.targets[j]);
            for (U64 witness : {high-low,high+low}) {
                if (witness<64) continue;
                bool complete=false;
                const auto factors=divisors(witness,rng,complete);
                ++library.paired_probes;
                for (U64 h : factors) {
                    if (h<64 || h>low/2) continue;
                    const auto a=lift(high,h), b=lift(low,h);
                    if (a.residual!=b.residual || a.residual>low/9) continue;
                    auto& group=hits[h];
                    group.push_back(a);
                    group.push_back(b);
                }
            }
        }
    }
    for (auto& [h, group] : hits) {
        std::unordered_set<U64> distinct;
        std::unordered_map<U64,std::unordered_set<U64>> by_residual;
        for (const auto& hit : group) {
            distinct.insert(hit.target);
            by_residual[hit.residual].insert(hit.target);
        }
        if (distinct.size()<2) continue;
        int repeated=0;
        for (const auto& [r,targets] : by_residual) {
            if (r) repeated=std::max(repeated,static_cast<int>(targets.size()));
        }
        const auto prefer = [&](const Hit& hit) {
            const int known=(established.count(hit.cofactor)>0)+(!hit.residual || established.count(hit.residual));
            return std::make_tuple(hit.target,-known,hit.residual,hit.cofactor,hit.product);
        };
        std::sort(group.begin(),group.end(),[&](const Hit& a,const Hit& b) {return prefer(a)<prefer(b);});
        group.erase(std::unique(group.begin(),group.end(),[](const Hit& a,const Hit& b) {
            return a.target==b.target && a.product==b.product;
        }),group.end());
        std::vector<Hit> retained;
        size_t count=0;
        U64 previous=0;
        for (const auto& hit : group) {
            if (hit.target!=previous) {previous=hit.target;count=0;}
            if (count++<5) retained.push_back(hit);
        }
        library.hubs.push_back({h,std::move(retained),static_cast<int>(distinct.size()),repeated});
    }
    const auto better=[](const Hub& a,const Hub& b) {
        const int sa=8*a.coverage + 3*a.repeated_residual
                     + std::min<int>(3,static_cast<int>(a.hits.size())-a.coverage)
                     - (a.anchor<1024 ? 6 : 0);
        const int sb=8*b.coverage + 3*b.repeated_residual
                     + std::min<int>(3,static_cast<int>(b.hits.size())-b.coverage)
                     - (b.anchor<1024 ? 6 : 0);
        return std::tie(sa,a.anchor) > std::tie(sb,b.anchor);
    };
    const size_t keep=std::min<size_t>(260,library.hubs.size());
    std::partial_sort(library.hubs.begin(),library.hubs.begin()+keep,library.hubs.end(),better);
    library.hubs.resize(keep);
    return library;
}

}  // namespace factor_forest
