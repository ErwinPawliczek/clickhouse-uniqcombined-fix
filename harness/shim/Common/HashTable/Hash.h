#pragma once
#include <base/types.h>
struct TrivialHash { template <typename T> size_t operator()(T key) const { return key; } };
template <typename T> struct IntHash32 { size_t operator()(T key) const { return key; } };
