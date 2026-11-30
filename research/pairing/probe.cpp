#include <chrono>
#include <future>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef __linux__
#include <sys/resource.h>
#endif

#include "../../src/solver/solver.h"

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

static void measure_cost() {
    std::vector<Position> positions;
    std::string history;
    while (std::getline(std::cin, history)) {
        Position p = replay(history);
        if (!p.is_game_over() && ((BOARD_WIDTH * BOARD_HEIGHT - p.num_moves()) & 1) == 0)
            positions.push_back(p);
    }
    if (positions.empty()) throw std::invalid_argument("no eligible positions");
    size_t passes = 1 + 10000000 / positions.size();
    for (bool evaluate : {false, true}) {
        long long checksum = 0;
        auto start = std::chrono::steady_clock::now();
        for (size_t i = 0; i < passes; ++i)
            for (const Position &p : positions)
                checksum += evaluate ? p.upper_bound_from_pairs() : p.num_moves();
        auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now() - start).count();
        std::cout << (evaluate ? "bound" : "scan") << ',' << positions.size() << ','
                  << positions.size() * passes << ',' << ns << ',' << checksum << '\n';
    }
}

int main(int argc, char **argv) {
    std::string mode = argc == 2 ? argv[1] : "";
    if (mode == "cost") {
        measure_cost();
        return 0;
    }
    if (mode != "bench" && mode != "verify" && mode != "bounds" && mode != "cancel")
        throw std::invalid_argument("expected bench, verify, bounds, cancel or cost");
    Solver solver;
    std::string history;
    while (std::getline(std::cin, history)) {
        Position p = replay(history);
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
            if (p.is_game_over() || ((BOARD_WIDTH * BOARD_HEIGHT - p.num_moves()) & 1))
                std::cout << "NA\n";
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
