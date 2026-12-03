#include "solver.h"
#include <emscripten/bind.h>
#include <thread>

extern "C" void win_callback(int score);

// Keep the site's normal binding for best-move calls. Child evaluations need
// the exact score only, including terminal children; don't extract a move.
static void exact_async(Solver &solver, const Position &pos) {
    std::thread([&solver, pos] { win_callback(solver.solve(pos)); }).detach();
}

EMSCRIPTEN_BINDINGS(ordering_experiment) {
    emscripten::function("exact_async", &exact_async);
}
