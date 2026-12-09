#pragma once
#include <IO/ReadBuffer.h>
namespace DB { inline void assertChar(char, ReadBuffer &) {} template <typename T> void readIntText(T &, ReadBuffer &) {} }
