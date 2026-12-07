#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <future>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef __linux__
#include <sys/resource.h>
#endif

#include "../../src/solver/solver.h"

#ifdef C4_REPLY_COUNTS
static unsigned long long attempts[BOARD_WIDTH * BOARD_HEIGHT + 1], cuts[BOARD_WIDTH * BOARD_HEIGHT + 1];
bool record_local_reply(const Position &p, bool cut) {
    static const bool observe_only = std::getenv("C4_OBSERVE_ONLY") != nullptr;
    static const bool trace = std::getenv("C4_REPLY_TRACE") != nullptr;
    int ply = p.num_moves();
    ++attempts[ply];
    cuts[ply] += cut;
    if (trace) {
        Position copy = p;
        uint64_t a = 0, b = 0;
        for (int y = 0; y < BOARD_HEIGHT; ++y)
            for (int x = 0; x < BOARD_WIDTH; ++x) {
                auto bit = uint64_t{1} << (y*BOARD_WIDTH+x);
                int color = copy.get_player(y,x);
                if (color == -1) a |= bit;
                if (color == 1) b |= bit;
            }
        if (ply & 1) std::swap(a,b);
        std::cerr << a << ',' << b << ',' << cut << '\n';
    }
    return cut && !observe_only;
}
#endif

// One zero-based history per line; A = column 10, "-" = empty.
static Position replay(const std::string &history) {
    Position p;
    if (history == "-") return p;
    if (history.empty()) throw std::invalid_argument("missing history");
    for (char c : history) {
        int col = c >= 'A' && c <= 'Z' ? c - 'A' + 10 : c - '0';
        if ((c < '0' || (c > '9' && c < 'A') || c > 'Z') ||
                col >= BOARD_WIDTH || p.is_game_over() || !p.is_move_valid(col))
            throw std::invalid_argument("illegal history: " + history);
        p.move(col);
    }
    return p;
}

static void measure_cost(bool cap, bool four) {
    std::vector<Position> positions;
#ifdef C4_CAPPED_PAIRING
    std::vector<board> threats;
#else
    if (cap) throw std::invalid_argument("cost-cap requires CAPPED_PAIRING");
#endif
    std::string history;
    while (std::getline(std::cin, history)) {
        Position p = replay(history);
        if (!p.is_game_over() && (four || ((BOARD_WIDTH * BOARD_HEIGHT - p.num_moves()) & 1) == cap)) {
#ifdef C4_CAPPED_PAIRING
            if (cap) {
                board t = p.find_opponent_threats();
                if (!t) continue;
                threats.push_back(t);
            }
#endif
            positions.push_back(p);
        }
    }
    if (positions.empty()) throw std::invalid_argument("no eligible positions");
    size_t passes = 1 + 10000000 / positions.size();
    for (bool evaluate : {false, true}) {
        long long checksum = 0;
        auto start = std::chrono::steady_clock::now();
        for (size_t i = 0; i < passes; ++i) {
#ifdef C4_FOUR_REPLY
            if (four && evaluate) {
                for (const auto &p : positions) checksum += p.four_reply_nonloss();
                continue;
            }
#endif
#ifdef C4_CAPPED_PAIRING
            if (cap && evaluate) {
                for (size_t j = 0; j < positions.size(); ++j)
                    checksum += positions[j].upper_bound_from_cap(threats[j]);
                continue;
            }
#endif
            for (const auto &p : positions)
                checksum += evaluate ? p.upper_bound_from_pairs() : p.num_moves();
        }
        auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now() - start).count();
        std::cout << (evaluate ? "bound" : "scan") << ',' << positions.size() << ','
                  << positions.size() * passes << ',' << ns << ',' << checksum << '\n';
    }
}

int main(int argc, char **argv) {
    std::string mode = argc == 2 ? argv[1] : "";
#ifdef C4_LOCAL_REPLY
    if (mode == "ready-bench") {
        Position::init_local_reply();
        mode = "bench";
    }
    if (mode == "init-local") {
        auto start = std::chrono::steady_clock::now();
        auto bytes = Position::init_local_reply();
        std::cout << bytes << ',' << std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now()-start).count() << '\n';
        return 0;
    }
#endif
    if (mode == "cost" || mode == "cost-cap"
#ifdef C4_FOUR_REPLY
            || mode == "cost-four"
#endif
            ) {
        measure_cost(mode == "cost-cap", mode == "cost-four");
        return 0;
    }
    if (mode != "bench" && mode != "verify" && mode != "bounds" && mode != "cancel"
            && mode != "keys" && mode != "cold"
#ifdef C4_LOCAL_REPLY
            && mode != "local"
#endif
#ifdef C4_FOUR_REPLY
            && mode != "reply"
#endif
            )
        throw std::invalid_argument("unknown probe mode: " + mode);
    Solver solver;
    std::string history;
    while (std::getline(std::cin, history)) {
        Position p = replay(history);
#ifdef C4_LOCAL_REPLY
        if (mode == "local") {
            if (p.is_game_over()) std::cout << "NA\n";
            else std::cout << p.local_reply_nonloss() << '\n';
            continue;
        }
#endif
        if (mode == "keys") {
            bool mirrored;
            board key = p.hash(mirrored);
            if constexpr (IS_128_BIT_BOARD)
                std::cout << static_cast<uint64_t>((key >> 32) >> 32) << ':';
            std::cout << static_cast<uint64_t>(key) << '\n';
            continue;
        }
#ifdef C4_FOUR_REPLY
        if (mode == "reply") {
            if (p.is_game_over()) std::cout << "NA\n";
            else std::cout << p.four_reply_nonloss() << '\n';
            continue;
        }
#endif
        if (mode == "cold") {
            solver.clear_state();
#ifdef C4_REPLY_COUNTS
            std::fill(std::begin(attempts), std::end(attempts), 0);
            std::fill(std::begin(cuts), std::end(cuts), 0);
#endif
            auto start = std::chrono::steady_clock::now();
            int value = solver.solve(p);
            auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::steady_clock::now() - start).count();
            std::cout << value << ',' << solver.get_merged_stats().get_num_nodes() << ',' << ns << '\n';
#ifdef C4_REPLY_COUNTS
            for (int i = 0; i <= BOARD_HEIGHT*BOARD_WIDTH; ++i)
                if (attempts[i]) std::cout << i << ',' << attempts[i] << ',' << cuts[i] << '\n';
#endif
            continue;
        }
        if (mode == "cancel") {
            auto result = std::async(std::launch::async, [&] { return solver.solve(p); });
            while (result.wait_for(std::chrono::milliseconds(2)) != std::future_status::ready)
                solver.cancel();
            if (result.get() <= Position::MAX_SCORE) throw std::logic_error("solve was not cancelled");
            std::cout << history << ",resumed," << solver.solve(p) << '\n';
            continue;
        }
        if (mode == "bounds") {
            std::cout << history << ',';
            if (p.is_game_over())
                std::cout << "NA\n";
            else if ((BOARD_WIDTH * BOARD_HEIGHT - p.num_moves()) & 1) {
#ifdef C4_CAPPED_PAIRING
                std::cout << p.upper_bound_from_cap(p.find_opponent_threats()) << '\n';
#else
                std::cout << "NA\n";
#endif
            }
            else
                std::cout << p.upper_bound_from_pairs() << '\n';
            continue;
        }
        int score = 0;
        if (mode == "bench") {
            solver.clear_state();
            for (const char *cache : {"cold", "warm"}) {
                auto before = solver.get_merged_stats();
                auto start = std::chrono::steady_clock::now();
                int next = solver.solve(p);
                auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
                    std::chrono::steady_clock::now() - start).count();
                if (cache[0] == 'w' && next != score) throw std::logic_error("warm score changed");
                score = next;
                auto after = solver.get_merged_stats();
                std::cout << history << ',' << cache << ',' << score << ','
                          << after.get_num_nodes() - before.get_num_nodes() << ',' << ns;
#ifdef C4_PROFILE_PAIRING
                std::cout << ',' << after.pair_calls - before.pair_calls << ','
                          << after.pair_cuts - before.pair_cuts << ',' << after.pair_ns - before.pair_ns;
                for (size_t i = 0; i < after.pair_events.size(); ++i)
                    std::cout << ',' << after.pair_events[i] - before.pair_events[i];
                for (size_t i = 0; i < after.pair_events.size(); ++i)
                    std::cout << ',' << after.pair_subtree_nodes[i] - before.pair_subtree_nodes[i];
                std::cout << ',' << after.cap_calls - before.cap_calls << ','
                          << after.cap_cuts - before.cap_cuts << ',' << after.cap_ns - before.cap_ns;
#endif
                std::cout << '\n';
            }
        } else {
            score = solver.solve(p);
        }
        int move = -1;
        if (!p.is_game_over()) {
            move = solver.get_best_move(p, score);
            if (move < 0 || move >= BOARD_WIDTH || !p.is_move_valid(move))
                throw std::logic_error("illegal best move: " + history);
            p.move(move);
            if (-solver.solve(p) != score) throw std::logic_error("suboptimal move: " + history);
        }
        std::cout << history << ",move," << score << ',' << move << '\n';
#ifdef __linux__
        if (mode == "bench") {
            rusage usage{};
            if (getrusage(RUSAGE_SELF, &usage)) throw std::runtime_error("getrusage failed");
            std::cout << history << ",rss_kib," << usage.ru_maxrss << '\n';
        }
#endif
    }
}
