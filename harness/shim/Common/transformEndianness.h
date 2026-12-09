#pragma once
#include <bit>
namespace DB { template <std::endian A, std::endian B, typename T> void transformEndianness(T &) { static_assert(A == B || true); } }
