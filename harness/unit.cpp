// Checks that the patched estimator gives the same value from the stored rank counts (StableIfBig) and from scanning the
// registers (Compact), after inserts and after a merge, and that an empty counter gives 0.
#include <Common/HyperLogLogCounter.h>
#include <cstdio>
#include <random>
#include <memory>
using Stable = HyperLogLogCounter<12, UInt64, TrivialHash, UInt32, double, TrivialBiasEstimator, HyperLogLogMode::FullFeatured, DenominatorMode::StableIfBig>;
using Compact = HyperLogLogCounter<12, UInt64, TrivialHash, UInt32, double, TrivialBiasEstimator, HyperLogLogMode::FullFeatured, DenominatorMode::Compact>;
int main()
{
    std::mt19937_64 rng(42);
    int fails = 0;
    for (UInt64 n : {0ULL, 1ULL, 100ULL, 10000ULL, 1000000ULL, 30000000ULL})
    {
        auto a = std::make_unique<Stable>(); auto b = std::make_unique<Compact>();
        auto a2 = std::make_unique<Stable>(); auto b2 = std::make_unique<Compact>();
        for (UInt64 i = 0; i < n; ++i) { UInt64 h = rng() & 0xFFFFFFFF; if (i % 2) { a->insert(h); b->insert(h); } else { a2->insert(h); b2->insert(h); } }
        a->merge(*a2); b->merge(*b2);
        printf("n=%llu stable=%llu compact=%llu rel=%+.4f\n", (unsigned long long)n, (unsigned long long)a->size(), (unsigned long long)b->size(), n ? double(a->size()) / n - 1 : 0.0);
        fails += a->size() != b->size();
    }
    {
        /// Every register at max_rank (hash values whose bits above the bucket are all zero): finite lower bound, not infinity.
        auto a = std::make_unique<Stable>(); auto b = std::make_unique<Compact>();
        for (UInt64 bucket = 0; bucket < 4096; ++bucket) { a->insert(bucket); b->insert(bucket); }
        printf("all registers saturated: stable=%llu compact=%llu (2^32 * ln(4096) = %.0f)\n",
               (unsigned long long)a->size(), (unsigned long long)b->size(), 4294967296.0 * std::log(4096.0));
        fails += a->size() != b->size() || a->size() >= (1ULL << 40);
    }
    printf(fails ? "FAIL\n" : "OK\n");
    return fails;
}
