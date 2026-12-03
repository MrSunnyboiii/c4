#include "solver.h"
#include <chrono>
#include <iostream>
#include <stdexcept>
#include <vector>
#ifndef __EMSCRIPTEN__
#include <sys/resource.h>
#endif
#ifdef ORDER_PROFILE
#include "profile.h"
#endif

#if defined(C4_CAPPED_PAIRING) || defined(C4_HORIZON_WINDOWS) || defined(C4_PROFILE_PAIRING)
#error Mixed experiment settings
#endif
static_assert(!ODD_HEIGHT_PAIRING && STRONG_SOLVES_ENABLED && !LOAD_BOOK_FILE &&
              !LOAD_TABLE_FILE && !UPDATE_TABLE_FILE && NUM_TABLE_ENTRIES == 8388617);
using Clock = std::chrono::steady_clock;
static long long ns(Clock::duration d) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(d).count();
}

int main(int argc, char **argv) {
    if (argc != 2) throw std::invalid_argument("expected root, best or children");
    const std::string mode = argv[1];
    if (mode != "root" && mode != "best" && mode != "children")
        throw std::invalid_argument("unknown workload");
    auto init = Clock::now();
    Solver solver;
    std::cout << "init " << ns(Clock::now() - init) << ' ' << BOARD_WIDTH << ' ' << BOARD_HEIGHT
              << ' ' << NUM_THREADS << " 8388617 OFF OFF absent\n";
    auto nodes = [&] { return solver.get_merged_stats().get_num_nodes(); };
    for (std::string history; std::cin >> history;) {
        Position pos;
        if (history != "-") for (char c : history) {
            int col = c >= 'A' ? c - 'A' + 10 : c - '0';
            if (col < 0 || col >= BOARD_WIDTH || pos.is_game_over() || !pos.is_move_valid(col))
                throw std::invalid_argument("illegal history " + history);
            pos.move(col);
        }
        int move = -1, score = Position::MIN_SCORE - 1;
        std::vector<std::pair<int, int>> values;
        values.reserve(BOARD_WIDTH);
        auto before = nodes();
        auto start = Clock::now(), split = start;
        if (mode == "children" && !pos.is_game_over()) {
            for (int c = 0; c < BOARD_WIDTH; ++c) if (pos.is_move_valid(c)) {
                board undo = pos.move(c);
                int v = -solver.solve(pos);
                pos.unmove(undo);
                values.emplace_back(c, v);
                score = std::max(score, v);
            }
        } else {
            score = solver.solve(pos);
        }
        split = Clock::now();
        auto mid = nodes();
        if (mode == "best" && !pos.is_game_over()) move = solver.get_best_move(pos, score);
        auto end = Clock::now();
        std::cout << history << ' ' << score << ' ' << move << ' ' << mid - before << ' '
                  << nodes() - mid << ' ' << ns(split - start) << ' ' << ns(end - split);
        for (auto [col, v] : values) std::cout << ' ' << col << ':' << v;
        long rss = 0;
#ifndef __EMSCRIPTEN__
        rusage usage{};
        if (getrusage(RUSAGE_SELF, &usage)) throw std::runtime_error("getrusage failed");
        rss = usage.ru_maxrss;
#ifdef __APPLE__
        rss /= 1024;
#endif
#endif
        std::cout << " rss:" << rss;
        std::cout << '\n' << std::flush;
#ifdef ORDER_PROFILE
        ordering::flush(history);
#endif
    }
}
