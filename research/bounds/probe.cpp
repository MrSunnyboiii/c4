#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string>
#include <sys/resource.h>

#include "solver.h"

using Clock = std::chrono::steady_clock;

// Model either the browser callback or play.cpp's all-optimal-columns display.
static unsigned analyze(Solver &solver, Position p, int score, bool columns) {
    if (p.is_game_over()) return 0;
    if (!columns) {
        int move = solver.get_best_move(p, score);
        if (move < 0 || move >= BOARD_WIDTH || !p.is_move_valid(move))
            throw std::logic_error("illegal move");
        return 1U << move;
    }
    unsigned mask = 0;
    for (int c = 0; c < BOARD_WIDTH; ++c) {
        if (!p.is_move_valid(c)) continue;
        auto undo = p.move(c);
        if (-solver.solve(p, -score, 1 - score) >= score) mask |= 1U << c;
        p.unmove(undo);
    }
    return mask;
}

int main(int argc, char **argv) {
    if (argc != 4) throw std::invalid_argument("probe cold|parent|trace|values best|columns history");
    const std::string cache = argv[1], mode = argv[2], history = argv[3];
    if (mode != "best" && mode != "columns") throw std::invalid_argument("invalid analysis");
    bool columns = mode == "columns";
    Solver solver;
    Position p;
    for (size_t i = 0; i < history.size(); ++i) {
        int c = history[i] - '0';
        if (c < 0 || c >= BOARD_WIDTH || p.is_game_over() || !p.is_move_valid(c))
            throw std::invalid_argument("illegal history");
        if (cache == "parent" && i + 1 == history.size())
            analyze(solver, p, solver.solve(p), columns);
        p.move(c);
    }
    if (cache == "values") {
        for (int c = 0; !p.is_game_over() && c < BOARD_WIDTH; ++c) {
            if (!p.is_move_valid(c)) continue;
            auto undo = p.move(c);
            std::cout << c << ':' << -solver.solve(p) << ' ';
            p.unmove(undo);
        }
        std::cout << '\n';
        return 0;
    }
    if (cache == "trace") solver.print_progress();
    else if (cache != "parent" && cache != "cold") throw std::invalid_argument("invalid cache mode");
    auto n0 = solver.get_merged_stats().get_num_nodes();
    auto t0 = Clock::now();
    int score = solver.solve(p);
    auto t1 = Clock::now();
    auto n1 = solver.get_merged_stats().get_num_nodes();
    unsigned moves = analyze(solver, p, score, columns);
    auto t2 = Clock::now();
    auto n2 = solver.get_merged_stats().get_num_nodes();
    rusage usage{};
    if (getrusage(RUSAGE_SELF, &usage)) throw std::runtime_error("getrusage failed");
    using Ns = std::chrono::nanoseconds;
    std::cout << score << ',' << moves << ',' << n1 - n0 << ',' << n2 - n0 << ','
              << std::chrono::duration_cast<Ns>(t1 - t0).count() << ','
              << std::chrono::duration_cast<Ns>(t2 - t0).count() << ',' << usage.ru_maxrss << '\n';
}
