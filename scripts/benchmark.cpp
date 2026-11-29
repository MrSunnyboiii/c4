#include <chrono>
#include <iostream>
#include <stdexcept>
#include <string>

#include "../src/solver/position.h"
#include "../src/solver/solver.h"

int main(int argc, char **argv) {
    if (argc != 3 || BOARD_WIDTH > 10) {
        std::cerr << "Usage: benchmark <zero-based move digits> <expected strong score> (width <= 10)\n";
        return 2;
    }
    if constexpr (!STRONG_SOLVES_ENABLED) {
        std::cerr << "Benchmark requires strong solves\n";
        return 2;
    }

    int expected;
    try {
        std::string score_arg(argv[2]);
        size_t parsed = 0;
        expected = std::stoi(score_arg, &parsed);
        if (parsed != score_arg.size()) {
            std::cerr << "Invalid expected score: " << score_arg << '\n';
            return 2;
        }
    } catch (const std::invalid_argument &) {
        std::cerr << "Invalid expected score: " << argv[2] << '\n';
        return 2;
    } catch (const std::out_of_range &) {
        std::cerr << "Expected score out of range: " << argv[2] << '\n';
        return 2;
    }

    Position pos;
    for (char c : std::string(argv[1])) {
        int col = c - '0';
        if (col < 0 || col >= BOARD_WIDTH || pos.is_game_over() || !pos.is_move_valid(col)) {
            std::cerr << "Invalid move sequence\n";
            return 2;
        }
        pos.move(col);
    }

    Solver solver;
    for (int pass = 0; pass < 2; pass++) {
        auto before_nodes = solver.get_merged_stats().get_num_nodes();
        auto start = std::chrono::steady_clock::now();
        int score = solver.solve(pos);
        auto elapsed = std::chrono::steady_clock::now() - start;
        auto nodes = solver.get_merged_stats().get_num_nodes() - before_nodes;
        std::cout << (pass == 0 ? "cold" : "warm") << " score=" << score << " nodes=" << nodes
                  << " ms=" << std::chrono::duration<double, std::milli>(elapsed).count() << '\n';
        if (score != expected) {
            std::cerr << "Expected score " << expected << '\n';
            return 1;
        }
    }

    if (!pos.is_game_over()) {
        auto before_nodes = solver.get_merged_stats().get_num_nodes();
        auto start = std::chrono::steady_clock::now();
        int move = solver.get_best_move(pos, expected);
        auto elapsed = std::chrono::steady_clock::now() - start;
        auto nodes = solver.get_merged_stats().get_num_nodes() - before_nodes;
        if (move < 0 || move >= BOARD_WIDTH || !pos.is_move_valid(move)) {
            std::cerr << "Solver returned an illegal move: " << move << '\n';
            return 1;
        }
        pos.move(move);
        int child_score = solver.solve(pos);
        std::cout << "move=" << move << " child_score=" << child_score << " move_nodes=" << nodes
                  << " move_ms=" << std::chrono::duration<double, std::milli>(elapsed).count() << '\n';
        if (-child_score != expected) {
            std::cerr << "Returned move does not achieve the expected score\n";
            return 1;
        }
    }
}
