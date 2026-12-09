// Cross-check: patched ClickHouse improvedEstimate() vs Otmar Ertl's reference ImprovedRawEstimator
// (oertl/hyperloglog-sketch-estimation-paper, c++/cardinality_estimation.hpp, copied verbatim) and Redis hllCount()
// (redis/src/hyperloglog.c hllSigma/hllTau, copied verbatim), on identical register histograms from real states.
#include <vector>
#include <cassert>
#include <cmath>
#include <limits>
#include <algorithm>
#include <iostream>
#include <cstdlib>
#include <functional>
#include <numeric>
#include <memory>
#include <fstream>
#include <iterator>
#include <cstring>
#include <random>
#include <string>
#include <numbers>
#include <span>
#include <array>
#include <bit>
#include <type_traits>
#include <stdexcept>
#include <tuple>
#include <cstdio>
#include <AggregateFunctions/UniqCombinedBiasData.h>
#define private public
#include <Common/HyperLogLogCounter.h>
#undef private
using namespace DB;
extern "C" {
#include "redis_sigma_tau.inc"
}
#include "ertl_reference_ImprovedRawEstimator.inc"

static double redisCount(const std::vector<int> & reghisto, int p, int q)
{
    double m = 1 << p;
    double z = m * hllTau((m - reghisto[q + 1]) / (double)m);
    for (int j = q; j >= 1; --j) { z += reghisto[j]; z *= 0.5; }
    z += m * hllSigma(reghisto[0] / (double)m);
    return HLL_ALPHA_INF_D * m * m / z;   // Redis then applies llroundl
}

template <UInt8 K> using UC = HyperLogLogCounter<K, UInt32, TrivialHash, UInt32, double,
    std::conditional_t<K == 17, HyperLogLogBiasEstimator<UniqCombinedBiasData>, TrivialBiasEstimator>, HyperLogLogMode::FullFeatured>;

struct Stats { long n = 0, eq_ref = 0, eq_ref_pre = 0, eq_redis = 0, eq_rounded = 0; double max_rel = 0; };

template <UInt8 K> void check(const std::vector<char> & b, Stats & st)
{
    DB::ReadBuffer in{b.data() + 1, b.data() + b.size()};
    auto c = std::make_unique<UC<K>>(); c->read(in);
    constexpr int q = 32 - K;
    std::vector<int> h(q + 2, 0);
    for (UInt32 i = 0; i < (1u << K); ++i) ++h[c->rank_store[i]];
    double ch = c->improvedEstimate();
    static const ImprovedRawEstimator ref(K, q);
    int a, bb; double r = ref.estimate_on_demand(h, a, bb); double rp = ref.estimate_precalculated(h);
    double rd = redisCount(h, K, q);
    ++st.n; st.eq_ref += (ch == r); st.eq_ref_pre += (ch == rp); st.eq_redis += (ch == rd);
    st.eq_rounded += (c->size() == (unsigned long long)llroundl(rd));
    if (r > 0) st.max_rel = std::max(st.max_rel, std::abs(ch / r - 1));
}

int main(int argc, char ** argv)
{
    Stats st;
    for (int i = 1; i < argc; ++i)
    {
        std::string f = argv[i]; int K = std::stoi(f.substr(f.find("/K") + 2));
        std::ifstream s(f, std::ios::binary); std::vector<char> b((std::istreambuf_iterator<char>(s)), {});
        switch (K) { case 12: check<12>(b, st); break; case 14: check<14>(b, st); break; case 16: check<16>(b, st); break;
                     case 17: check<17>(b, st); break; case 18: check<18>(b, st); break; case 20: check<20>(b, st); break; }
    }
    printf("states %ld | bit-identical: vs Ertl reference %ld, vs Ertl precalculated %ld, vs Redis %ld | rounded UInt64 equal to Redis llroundl %ld | max rel diff vs reference %.3g\n",
           st.n, st.eq_ref, st.eq_ref_pre, st.eq_redis, st.eq_rounded, st.max_rel);
}
