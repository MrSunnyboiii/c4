// For even H only: Allis supplies the other half of the empty-board proof.
#include "../../src/solver/solver.h"
#include <chrono>
#include <iostream>

int main() {
    static_assert(BOARD_WIDTH == 5 && BOARD_HEIGHT % 2 == 0);
    Solver solver;
    solver.clear_state();
    auto start = std::chrono::steady_clock::now();
    int bound = solver.solve(Position{}, -1, 0);
    auto elapsed = std::chrono::steady_clock::now() - start;
    std::cout << BOARD_HEIGHT << ',' << bound << ',' << solver.get_merged_stats().get_num_nodes()
              << ',' << std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count() << '\n';
}
