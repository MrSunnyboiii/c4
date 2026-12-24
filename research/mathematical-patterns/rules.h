// Included after position.cpp in the isolated research build.
#include <array>
#include <chrono>

namespace patterns {
enum Rule { tips = 1, brackets = 2, races = 4, debts = 8 };
inline int enabled;
using Clock = std::chrono::steady_clock;
struct Counter {
    long long calls{}, hits{}, ns{};
};
inline std::array<Counter, 4> counts;
inline long long lookups, hits, branches, cutoffs;

template <Rule rule, class F>
auto measure(F run) {
#ifdef PROFILE_RULES
    auto &c = counts[std::countr_zero(unsigned(rule))];
    auto t = Clock::now();
    auto result = run();
    ++c.calls;
    c.hits += result != 0;
    c.ns += std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - t).count();
    return result;
#else
    return run();
#endif
}

constexpr int N = BOARD_WIDTH * BOARD_HEIGHT;
constexpr int shifts[] = {1, BOARD_HEIGHT + 1, BOARD_HEIGHT, BOARD_HEIGHT + 2};

inline board ends(board mask, int d) {
    board pairs = mask & (mask << d);
    return pairs & (pairs << (2*d));
}

inline board line(board end, int d) {
    board pair = end | (end >> d);
    return pair | (pair >> (2*d));
}

// Any live four of either color using the skipped tip j also requires i.
inline bool dominates(board a, board b, board i, board j) {
    return !(find_winning_stones(VALID_CELLS & ~(b | i)) & j)
        && !(find_winning_stones(VALID_CELLS & ~(a | i)) & j);
}

inline board redundant(board a, board b, board moves) {
    board top = moves & (COLUMN_HEADERS >> 1), removed = 0;
    while (top) {
        board i = top & -top;
        top ^= i;
        for (board rest = top; rest; rest &= rest - 1) {
            board j = rest & -rest;
            if (dominates(a, b, i, j)) {
                removed |= j;
                top ^= j;
            } else if (dominates(a, b, j, i)) {
                removed |= i;
                break;
            }
        }
    }
    return removed;
}

// Follow above every A drop if possible, otherwise use any legal fallback.
// A needs all empty supports, and all but the final drop incur a reply.
inline bool bracket(board a, board b) {
    board possible = VALID_CELLS & ~b;
    board empty = possible & ~a;
    board shadow = (empty | b) << 1;
    for (int d : shifts) {
        board targets = ends(possible, d);
        if (d != 1) targets &= ~ends(shadow, d);
        for (; targets; targets &= targets - 1) {
            board holes = line(targets & -targets, d) & empty;
            if (d == 1) {
                if (!(holes & (holes - 1))) return false;
                continue;
            }
            board below = (holes >> 1) & empty;
            board earlier = b | below;
            if (has_won(earlier)) continue;
            if (!has_won(earlier | ((holes << 1) & VALID_CELLS))) return false;
            for (board m = holes; m; m &= m-1) {
                board replies = ((holes ^ (m & -m)) << 1) & VALID_CELLS;
                if (!has_won(earlier | replies)) return false;
            }
        }
    }
    return true;
}

// Top-aligned pairs, optionally stopping at the first eligible enemy gate.
struct Plan {
    board active, reserved;
    int discarded;
};

inline Plan plan(board a, board b, int holes, board threats) {
    board playable = (a | b) + BOTTOM_ROW;
    board active = VALID_CELLS, upper = UPPER_CELLS;
    if (holes & 1) {
        board gates = threats & ~upper & ~playable;
        if (!gates) return {};
        board cap = gates & -gates;
        board suffix = COLUMN_HEADERS ^ (COLUMN_HEADERS - (cap << 1));
        board header = suffix & COLUMN_HEADERS;
        active &= ~suffix;
        upper ^= header - (header >> BOARD_HEIGHT);
    }
    return {active, (active & upper & ~playable & ~a) | b, count_bits(VALID_CELLS ^ active)};
}

// Cells strictly below each attack hole. Each nonvertical target has
// at most one bit per column, so subtraction cannot borrow across digits.
inline board supports(board holes) {
    board occupied_columns = ((holes + VALID_CELLS) & COLUMN_HEADERS) >> BOARD_HEIGHT;
    return holes - occupied_columns;
}

inline bool beaten(board a, board b, const Plan &p) {
    board attack = p.active & ~p.reserved;
    if (ends(attack, 1)) return false;
    for (int d : shifts) {
        if (d == 1) continue;
        board candidates = ends(attack, d) & (ends(p.reserved, d) - (COLUMN_HEADERS + 1));
        for (; candidates; candidates &= candidates - 1) {
            board holes = line(candidates & -candidates, d) & ~a;
            board forced = supports(holes);
            // Include all old B stones, even outside the attack's columns.
            board earlier = b | (p.reserved & forced);
            if (has_won(earlier)) continue;
            // Each opening of a vertical pair except the last has already been answered.
            for (board m = holes; m; m &= m-1) {
                board replies = ((holes ^ (m & -m)) << 1) & p.reserved;
                if (!has_won(earlier | replies)) return false;
            }
        }
    }
    return true;
}

// Charge disjoint unopened pairs to still-incomplete promised lines.
inline int deadline(board b, const Plan &p) {
    board charged = 0;
    int packing = 0, deepest = 0;
    for (int d : shifts) {
        for (board m = ends(p.reserved, d); m; m &= m - 1) {
            board missing = line(m & -m, d) & ~b;
            if (!(missing & charged)) {
                charged |= missing;
                ++packing;
            }
            int min_pairs = 1;
            while (min_pairs < BOARD_HEIGHT / 2) {
                if (missing & (COLUMN_HEADERS >> (2 * min_pairs - 1))) break;
                ++min_pairs;
            }
            if (!p.discarded) deepest = std::max(deepest, min_pairs);
        }
    }
    return -(p.discarded / 2 + std::max(packing, deepest));
}

// Return an upper bound only on a fail-low. Nothing here proves a move.
inline int bound(const Position &pos, board threats, int alpha) {
    auto [a, b] = pos.pattern_stones();
    if ((enabled & brackets) && alpha >= 0 && measure<brackets>([&] { return bracket(a, b); }))
        return 0;
    if (enabled & (races | debts)) {
        Plan p = plan(a, b, N - pos.num_moves(), threats);
        if (!p.active) return Position::MAX_SCORE;
        if ((enabled & races) && alpha >= 0 && measure<races>([&] { return beaten(a, b, p); }))
            return 0;
        if ((enabled & debts) && alpha < 0) {
            int score = measure<debts>([&] {
                int v = deadline(b, p);
                return v <= alpha && beaten(a, b, p) ? v : 0;
            });
            if (score) return score;
        }
    }
    return Position::MAX_SCORE;
}
} // namespace patterns
