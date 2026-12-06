// GNU ld research-only interposition; uninstrumented binaries have no trace branch.
#include "../../src/solver/position.h"
#include <cstdio>
#include <cstdlib>

extern "C" board __real__ZNK8Position4hashERb(const Position *, bool &);
extern "C" board __wrap__ZNK8Position4hashERb(const Position *p, bool &mirror) {
    board k = __real__ZNK8Position4hashERb(p, mirror);
    static const bool trace = std::getenv("FOUR_TRACE") != nullptr;
    if (trace) {
        Position copy = *p;
        unsigned long long a = 0, b = 0;
        for (int r = 0; r < BOARD_HEIGHT; ++r)
            for (int c = 0; c < 4; ++c) {
                int player = copy.get_player(r, c);
                auto bit = 1ULL << (4 * r + c);
                if (player == -1) a |= bit;
                if (player == 1) b |= bit;
            }
        if (p->num_moves() & 1) std::swap(a, b);
        std::fprintf(stderr, "%llu,%llu,%llu\n", a, b, (unsigned long long)k);
    }
    return k;
}
