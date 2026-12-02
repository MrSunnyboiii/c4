#ifndef BITS_H_
#define BITS_H_

#include <bit>
#include <cstdint>

template <typename T>
constexpr int count_bits(T value) noexcept {
    int result = std::popcount(static_cast<uint64_t>(value));
    if constexpr (sizeof(T) > sizeof(uint64_t)) {
        result += std::popcount(static_cast<uint64_t>(value >> 64));
    }
    return result;
}

#endif
