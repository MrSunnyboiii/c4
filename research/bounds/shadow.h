// Diagnostic only: replay the 7x6 baseline's actual search accesses against an
// equal-budget two-bound table. Never supply these results to the search.
#pragma once

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <vector>

#include "entry.h"

struct ShadowTable {
    struct Slot {
        uint64_t key = 0;
        int16_t lo = Position::MIN_SCORE - 1, hi = Position::MAX_SCORE + 1;
        int16_t work = 0, move = 0;
    };
    static_assert(BOARD_WIDTH == 7 && BOARD_HEIGHT == 6 && NUM_THREADS == 1);
    static_assert(sizeof(Slot) == 16 && sizeof(Entry) == 8);
    // Two adjacent slots per probe, largest odd index modulus within budget.
    static_assert(NUM_TABLE_ENTRIES == 8388617);
    static constexpr unsigned size = 4194307;
    std::vector<Slot> slots = std::vector<Slot>(size + 1);
    unsigned long long probes = 0, both = 0, base_only = 0, dual_only = 0;
    unsigned long long parents = 0, symmetric = 0, mirror_pairs = 0;

    void children(Position &p, board moves) {
        ++parents;
        for (int c = 0; c < BOARD_WIDTH / 2; ++c)
            for (int r = 0; r < BOARD_HEIGHT; ++r)
                if (p.get_player(r, c) != p.get_player(r, BOARD_WIDTH - 1 - c)) return;
        ++symmetric;
        for (int c = 0; c < BOARD_WIDTH / 2; ++c)
            mirror_pairs += p.is_non_losing_move(moves, c);
    }

    void read(board h, int a, int b, Entry base) {
        ++probes;
        auto i = h % size;
        const auto &s = slots[i].key == h ? slots[i] : slots[i + 1];
        bool dual_cut = s.key == h && (s.lo >= b || s.hi <= a || s.lo == s.hi);
        auto t = base.get_type();
        bool base_cut = t == NodeType::EXACT || (t == NodeType::LOWER && base.get_score() >= b)
            || (t == NodeType::UPPER && base.get_score() <= a);
        both += base_cut && dual_cut;
        base_only += base_cut && !dual_cut;
        dual_only += !base_cut && dual_cut;
    }

    void put(board h, NodeType t, int v, unsigned long long nodes) {
        auto i = h % size;
        auto &left = slots[i], &right = slots[i + 1];
        auto &s = left.key != h && (right.key == h || right.work < left.work) ? right : left;
        if (s.key != h) s = Slot{h};
        if (s.lo == s.hi) return;
        if (t != NodeType::UPPER) s.lo = std::max<int>(v, s.lo);
        if (t != NodeType::LOWER) s.hi = std::min<int>(v, s.hi);
        if (s.lo > s.hi) std::abort();
        s.work = Entry(h, 0, t, v, nodes).get_work();
    }

    ~ShadowTable() {
        std::fprintf(stderr, "probes=%llu both=%llu base_only=%llu dual_only=%llu\n",
                     probes, both, base_only, dual_only);
        std::fprintf(stderr, "parents=%llu symmetric=%llu mirror_pairs=%llu\n", parents, symmetric, mirror_pairs);
    }
};

inline ShadowTable shadow;
