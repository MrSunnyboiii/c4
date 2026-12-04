#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string>
#ifdef __linux__
#include <sys/resource.h>
#endif
#include "../../src/solver/solver.h"

using Clock = std::chrono::steady_clock;
void check_storage_identity();
static long long elapsed(Clock::time_point start) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - start).count();
}

static Position replay(const std::string &history) {
    Position p;
    if (history == "-") return p;
    for (char c : history) {
        int col = c >= 'A' ? c - 'A' + 10 : c - '0';
        if (c < '0' || (c > '9' && c < 'A') || c > 'Z' ||
            col >= BOARD_WIDTH || p.is_game_over() || !p.is_move_valid(col))
            throw std::invalid_argument("illegal history " + history);
        p.move(col);
    }
    return p;
}

static int run(const std::string &mode) {
    if (mode == "init") {
        auto start = Clock::now();
        Table table;
        auto init = elapsed(start);
        start = Clock::now();
        table.clear();
        std::cout << init << ',' << elapsed(start) << '\n';
        return 0;
    }
    if (mode == "identity") {
        check_storage_identity();
        return 0;
    }
    std::string h;
    if (mode == "keys") {
        while (std::cin >> h) {
            bool mirror;
            board key = replay(h).hash(mirror);
            std::cout << h << ',' << uint64_t((key >> 32) >> 32) << ',' << uint64_t(key)
                      << ',' << mirror << '\n';
        }
        return 0;
    }
    if (!(std::cin >> h)) throw std::invalid_argument("missing history");
    Position p = replay(h);
    auto start = Clock::now();
    Solver solver;
    std::cout << "init," << elapsed(start) << '\n';
    auto run = [&](const char *phase, bool best) {
        auto before = solver.get_merged_stats().get_num_nodes();
        auto t = Clock::now();
        int score = solver.solve(p);
        int move = best && !p.is_game_over() ? solver.get_best_move(p, score) : -1;
        auto ns = elapsed(t);
        if (best && !p.is_game_over() && (move < 0 || move >= BOARD_WIDTH || !p.is_move_valid(move)))
            throw std::logic_error("illegal move");
        std::cout << phase << ',' << score << ',' << move << ','
                  << solver.get_merged_stats().get_num_nodes() - before << ',' << ns << '\n';
        return move;
    };
    if (mode == "cold") {
        run("cold", false);
        run("warm", false);
    } else if (mode == "move") {
        run("move", true);
    } else if (mode == "turns") {
        for (int ply = 0; ply < 4 && !p.is_game_over(); ++ply)
            p.move(run("turn", true));
    } else if (mode == "children") {
        if (p.is_game_over()) throw std::invalid_argument("terminal parent");
        for (int col = 0; col < BOARD_WIDTH; ++col) {
            if (!p.is_move_valid(col)) continue;
            board undo = p.move(col);
            std::string phase = "child" + std::to_string(col);
            run(phase.c_str(), false);
            p.unmove(undo);
        }
    } else throw std::invalid_argument("unknown mode " + mode);
#ifdef __linux__
    rusage usage{};
    if (getrusage(RUSAGE_SELF, &usage)) throw std::runtime_error("getrusage failed");
    std::cout << "rss_kib," << usage.ru_maxrss << '\n';
#endif
    return 0;
}

#ifdef __EMSCRIPTEN__
int main() {
    std::string mode;
    std::cin >> mode;
    return run(mode);
}
#else
int main(int argc, char **argv) {
    if (argc != 2) throw std::invalid_argument("expected one probe mode");
    return run(argv[1]);
}
#endif
