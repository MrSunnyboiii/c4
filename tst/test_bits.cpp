#include "test_bits.h"

#include <cstdint>
#include <iostream>

#include "../src/solver/util/bits.h"
#include "unit_test.h"

bool all_bit_tests() {
    expect_equal("empty bitboard", count_bits(uint64_t{0}), 0);
    expect_equal("full 64-bit bitboard", count_bits(~uint64_t{0}), 64);
    expect_equal("both ends of a 64-bit bitboard", count_bits((uint64_t{1} << 63) | 1), 2);

#ifdef __SIZEOF_INT128__
    using uint128 = __uint128_t;
    expect_equal("upper half of a 128-bit bitboard", count_bits(uint128{1} << 127), 1);
    expect_equal("bits on both sides of the 64-bit boundary",
                 count_bits((uint128{1} << 64) | (uint128{1} << 63)), 2);
    expect_equal("full 128-bit bitboard", count_bits(~uint128{0}), 128);
#endif

    return true;
}
