// Compiles the real ClickHouse src/Common/HyperLogLogCounter.h (shipped or patched; only I/O and exception headers are stubbed),
// reads a large uniqCombined state exported by the real clickhouse binary (RowBinary), and prints size().
#include <Common/HyperLogLogCounter.h>
#include <AggregateFunctions/UniqCombinedBiasData.h>
#include <cstdio>
#include <memory>
#include <vector>
#include <fstream>
#include <iterator>
using namespace DB;
template <UInt8 K>
using UC = HyperLogLogCounter<K, UInt32, TrivialHash, UInt32, double,
    std::conditional_t<K == 17, HyperLogLogBiasEstimator<UniqCombinedBiasData>, TrivialBiasEstimator>, HyperLogLogMode::FullFeatured>;
template <UInt8 K> unsigned long long est(const std::vector<char> & b)
{
    ReadBuffer in{b.data() + 1, b.data() + b.size()};   // first byte: CombinedCardinalityEstimator container type
    auto c = std::make_unique<UC<K>>();
    c->read(in);
    if (in.p != in.end) throw std::runtime_error("trailing bytes");
    return c->size();
}
int main(int argc, char ** argv)
{
    int k = atoi(argv[1]);
    for (int i = 2; i < argc; ++i)
    {
        std::ifstream f(argv[i], std::ios::binary);
        std::vector<char> b((std::istreambuf_iterator<char>(f)), {});
        unsigned long long r = 0;
        switch (k) { case 12: r = est<12>(b); break; case 14: r = est<14>(b); break; case 16: r = est<16>(b); break;
                     case 17: r = est<17>(b); break; case 18: r = est<18>(b); break; case 20: r = est<20>(b); break; default: return 1; }
        printf("%s %llu\n", argv[i], r);
    }
}
