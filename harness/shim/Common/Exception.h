#pragma once
#include <stdexcept>
#include <string>
#include <base/defines.h>
namespace DB { struct Exception : std::runtime_error {
  template <typename... Args> Exception(int, const char * fmt, Args &&...) : std::runtime_error(fmt) {} }; }
namespace Poco { struct Exception : std::runtime_error { Exception(const char * m, int) : std::runtime_error(m) {} }; }
