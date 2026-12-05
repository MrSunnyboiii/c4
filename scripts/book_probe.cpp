#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

#include "../src/solver/solver.h"

using Clock = std::chrono::steady_clock;
static auto elapsed(Clock::time_point start) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - start).count();
}

static long memory_kib(const char *field) {
    std::ifstream status("/proc/self/status");
    std::string name;
    while (status >> name) {
        long value;
        if (name == field && status >> value) return value;
        std::getline(status, name);
    }
    return -1;
}

static Position replay(const std::string &s) {
    Position pos;
    if (s != "-") for (char c : s) {
        if (c < '0' || c > '9' || c - '0' >= BOARD_WIDTH ||
            pos.is_game_over() || !pos.is_move_valid(c - '0'))
            throw std::invalid_argument("invalid history: " + s);
        pos.move(c - '0');
    }
    return pos;
}

static void print_key(board key) {
    std::cout << std::hex << std::setfill('0');
    if constexpr (IS_128_BIT_BOARD)
        std::cout << std::setw(16) << static_cast<uint64_t>(key >> 64);
    std::cout << std::setw(16) << static_cast<uint64_t>(key) << std::dec;
}

int main(int argc, char **argv) try {
    if (argc > 2 || BOARD_WIDTH > 10 || !STRONG_SOLVES_ENABLED || LOAD_BOOK_FILE ||
        LOAD_TABLE_FILE || UPDATE_TABLE_FILE)
        throw std::invalid_argument("usage: book_probe [book]; requires strong solves, width <= 10, CSV disabled");
    auto start = Clock::now();
    Solver solver;
    auto init_ns = elapsed(start);
    auto before = memory_kib("VmRSS:");
    start = Clock::now();
    bool loaded = argc == 2 && solver.load_opening_book(argv[1]);
    auto load_ns = elapsed(start);
    if (argc == 2 && !loaded) std::cerr << "Rejected book: " << argv[1] << "; using search\n";
    auto after = memory_kib("VmRSS:");
    char cmd;
    std::string history;
    while (std::cin >> cmd >> history) {
        Position pos = replay(history);
        if (cmd == 'i') {
            std::cout << BOARD_WIDTH << ' ' << BOARD_HEIGHT << ' ' << NUM_THREADS << ' ' << NUM_TABLE_ENTRIES
                      << ' ' << init_ns << ' ' << load_ns << ' ' << loaded << ' ' << solver.book_bytes()
                      << ' ' << before << ' ' << after << ' ' << memory_kib("VmHWM:");
        } else if (cmd == 'r') {
            solver.clear_state();
            std::cout << "ok";
        } else if (cmd == 'l') {
            int score, move, hits = 0;
            start = Clock::now();
            for (int i = 0; i < 1000; ++i) hits += solver.probe_opening_book(pos, score, move);
            std::cout << hits << ' ' << elapsed(start);
        } else if (cmd == 'q' || cmd == 'c' || cmd == 'k') {
            if (cmd != 'k') {
                if (cmd == 'c') solver.clear_state();
                auto nodes = solver.get_merged_stats().get_num_nodes();
                start = Clock::now();
                auto result = solver.score_move(pos);
                auto ns = elapsed(start);
                nodes = solver.get_merged_stats().get_num_nodes() - nodes;
                if (cmd == 'c') {
                    if (result.hit || result.move < 0 || result.move >= BOARD_WIDTH || !pos.is_move_valid(result.move))
                        throw std::logic_error("incomplete candidate");
                    Position child = pos;
                    child.move(result.move);
                    if (-solver.solve(child) != result.score) throw std::logic_error("nonoptimal candidate move");
                }
                std::cout << result.score << ' ' << result.move << ' ' << result.hit << ' ' << nodes << ' ' << ns << ' ';
            }
            bool mirrored;
            print_key(pos.hash(mirrored));
            std::cout << ' ' << mirrored;
            if (cmd == 'k') std::cout << ' ' << pos.is_game_over();
        } else {
            throw std::invalid_argument("unknown probe command");
        }
        std::cout << std::endl;
    }
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
