#include <map>
#include <random>
#include <stdexcept>
#include "../../src/solver/table.h"

// Probe same-home, adjacent-home and equal-low-tag keys. A miss after
// replacement is allowed; a hit must have that exact key's record.
void check_storage_identity() {
    static_assert(sizeof(Entry) == 8);
    constexpr int width = BOARD_WIDTH * (BOARD_HEIGHT + 1);
    constexpr board max_key = ~board{0} >> (sizeof(board) * 8 - width);
    constexpr int tag_bits = 64 - (1 + const_log2(2 * Position::MAX_SCORE))
                                 - (1 + const_log2(BOARD_WIDTH)) - 2 - 5;
    Table table;
    std::mt19937_64 rng(20261203);
    struct Record { int move, score; NodeType type; };
    std::map<board, Record> records;
    auto check = [&](board k, bool required) {
        Entry entry = table.get(k);
        if (entry.is_empty() && !required) return;
        const auto it = records.find(k);
        if (entry.is_empty() || it == records.end()) throw std::logic_error("lookup identity");
        auto [move, score, type] = it->second;
        if (entry.get_type() != type || entry.get_score() != score ||
            entry.get_move(false) != move || entry.get_move(true) != BOARD_WIDTH - 1 - move)
            throw std::logic_error("wrong record");
    };
    for (uint64_t m : {NUM_TABLE_ENTRIES, uint64_t{262139}, NUM_TABLE_ENTRIES - 262140}) {
        for (int i = 0; i < 2048; ++i) {
            board q = ((board{rng()} << 32) << 32) | rng();
            uint64_t residue = i % 3 == 0 ? 0 : m - (1 + i % 2);
            if (residue > max_key) continue;
            board k = (q % ((max_key - residue) / m + 1)) * m + residue;
            if (!k || records.contains(k)) continue;
            int move = i % BOARD_WIDTH, score = i % (2 * Position::MAX_SCORE + 1) + Position::MIN_SCORE;
            auto type = static_cast<NodeType>(1 + i % 3);
            records.emplace(k, Record{move, score, type});
            table.put(k, true, BOARD_WIDTH - 1 - move, type, score, 1 + i);
            check(k, true);
            if constexpr (width > tag_bits) {
                board alias = k ^ (board{1} << tag_bits);
                if (alias) check(alias, false);
            }
            if (type == NodeType::EXACT) {
                table.put(k, false, (move + 1) % BOARD_WIDTH, NodeType::UPPER, score, 1);
                check(k, true);
            }
        }
    }
    for (auto [key, record] : records) check(key, false);
}
