#pragma once
#include <cstring>
#include <cstddef>
#include <stdexcept>
namespace DB { struct ReadBuffer { const char * p; const char * end;
  void readStrict(char * to, size_t n) { if (size_t(end - p) < n) throw std::runtime_error("short read"); memcpy(to, p, n); p += n; }
  void ignore(size_t n) { p += n; } }; }
