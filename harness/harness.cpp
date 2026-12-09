// Compiles the real ClickHouse src/Common/HyperLogLogCounter.h (shipped or patched; only I/O and exception headers are stubbed),
// reads a large uniqCombined state exported by the real clickhouse binary (RowBinary), and prints size().
#include <Common/HyperLogLogCounter.h>
#include <AggregateFunctions/UniqCombinedBiasData.h>
#include <cstdio>
#include <memory>
#include <vector>
#include <fstream>
#include <iterator>
#include <chrono>
#include <cstring>
#include <string>
using namespace DB;
/// The HyperLogLogCounter that uniqCombined(K) uses: HashValueType = UInt32 for numeric arguments, UInt64 for String and for
/// uniqCombined64 (AggregateFunctionUniqCombined.h, CombinedCardinalityEstimator.h).
template <UInt8 K, typename H>
using UC = HyperLogLogCounter<K, H, TrivialHash, H, double,
    std::conditional_t<K == 17, HyperLogLogBiasEstimator<UniqCombinedBiasData>, TrivialBiasEstimator>, HyperLogLogMode::FullFeatured>;
template <UInt8 K, typename H> unsigned long long est(const std::vector<char> & b, long repeat)
{
    ReadBuffer in{b.data() + 1, b.data() + b.size()};   // first byte: CombinedCardinalityEstimator container type
    auto c = std::make_unique<UC<K, H>>();
    c->read(in);
    if (in.p != in.end) throw std::runtime_error("trailing bytes");
    unsigned long long r = 0;
    for (long i = 0; i < repeat; ++i)   // repeat > 1: benchmark of size()
    {
        r = c->size();
        asm volatile("" : : "r"(r) : "memory");
    }
    return r;
}
template <typename H> unsigned long long estK(int k, const std::vector<char> & b, long repeat)
{
    switch (k)
    {
        case 12: return est<12, H>(b, repeat); case 13: return est<13, H>(b, repeat); case 14: return est<14, H>(b, repeat);
        case 15: return est<15, H>(b, repeat); case 16: return est<16, H>(b, repeat); case 17: return est<17, H>(b, repeat);
        case 18: return est<18, H>(b, repeat); case 19: return est<19, H>(b, repeat); case 20: return est<20, H>(b, repeat);
        default: throw std::runtime_error("bad K");
    }
}
int main(int argc, char ** argv)
{
    /// Usage: h_shipped K[/64] [--repeat N] state.bin ...   (/64: 64-bit hash state, i.e. String argument or uniqCombined64)
    int k = atoi(argv[1]);
    bool wide = std::strchr(argv[1], '/') != nullptr;
    long repeat = 1;
    int first = 2;
    if (argc > 3 && std::string(argv[2]) == "--repeat") { repeat = atol(argv[3]); first = 4; }
    for (int i = first; i < argc; ++i)
    {
        std::ifstream f(argv[i], std::ios::binary);
        std::vector<char> b((std::istreambuf_iterator<char>(f)), {});
        auto t0 = std::chrono::steady_clock::now();
        unsigned long long r = wide ? estK<UInt64>(k, b, repeat) : estK<UInt32>(k, b, repeat);
        double ns = std::chrono::duration<double, std::nano>(std::chrono::steady_clock::now() - t0).count() / repeat;
        if (repeat > 1)
            printf("%s %llu %.1f ns/size()\n", argv[i], r, ns);
        else
            printf("%s %llu\n", argv[i], r);
    }
}
