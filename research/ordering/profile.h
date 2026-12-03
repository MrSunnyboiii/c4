#pragma once
#include "search.h"
#include <array>
#include <chrono>
#include <iostream>
#include <vector>

namespace ordering {
static_assert(NUM_THREADS == 1);
using Clock = std::chrono::steady_clock;
struct Move {
    int col, near, far, total, chain;
    float score;
    unsigned long long work = 0;
};
struct Sample {
    int pass, ply, a, b, effective_a, effective_b, hint, type, count, tried = 0;
    bool cutoff = false, stopped = false;
    long long ns = 0, clock_ns = 0;
    std::array<Move, BOARD_WIDTH> moves{};
};
inline std::vector<Sample> samples;
inline unsigned long long branches, singles, visited, omitted;
inline int pass;
inline bool sample(int count) {
    if (count < 2) {
        ++singles;
        return false;
    }
    // Multiplicative permutation of the visit index; no shared solver RNG.
    if ((++branches * 11400714819323198485ull >> 53) != 0) return false;
    if (samples.size() < 32768) return true;
    ++omitted;
    return false;
}
inline void flush(const std::string &history) {
    std::cerr << "counts," << history << ',' << visited << ',' << singles << ',' << branches
              << ',' << omitted << '\n';
    for (const auto &s : samples) {
        std::cerr << "sample," << history << ',' << s.pass << ',' << s.ply << ',' << s.a << ','
                  << s.b << ',' << s.effective_a << ',' << s.effective_b << ',' << s.hint << ','
                  << s.type << ',' << s.count << ',' << s.tried << ',' << s.cutoff << ','
                  << s.stopped << ',' << s.ns << ',' << s.clock_ns;
        for (int i = 0; i < s.count; ++i) {
            const auto &m = s.moves[i];
            std::cerr << ',' << m.col << ':' << m.score << ':' << m.near << ':' << m.far << ':'
                      << m.total << ':' << m.chain << ':' << m.work;
        }
        std::cerr << '\n';
    }
    samples.clear();
    pass = 0;
    branches = singles = visited = omitted = 0;
}
}
