#include <emscripten/bind.h>
#include <thread>

#include "../src/solver/position.h"
#include "../src/solver/solver.h"
#include "../src/solver/types.h"

using namespace emscripten;

// Functions implemented on JS side, and called by C++ side.
extern "C" {
    extern void solve_callback(int score, int best_move, int moves_left);

    extern void win_callback(int score);

    extern void cancelled_callback();
}

// We cannot block the UI thread with a solve, as this can take a long time.
// So spawn a separate thread that will wait for the result and then invoke
// the callback.
void solve_async(Solver &solver, const Position &pos) {
    std::thread([&solver, pos]() {
        auto result = solver.score_move(pos);

        // The score returned will indicate either a game over, a cancelled solve,
        // or a successfully solved position. Invoke the correct callback.
        if (pos.is_game_over()) {
            win_callback(result.score);
        } else if (result.move >= 0) {
            solve_callback(result.score, result.move, pos.moves_left(result.score));
        } else {
            cancelled_callback();
        }
    }).detach();
}

EMSCRIPTEN_BINDINGS(solver_module) {
    // 64 bit numbers should already be registered as a BitInt.
    if (IS_128_BIT_BOARD) {
        register_type<board>("BigInt");
    }

    // Expose the compile-time board shape so pages can verify they loaded
    // the module for the intended board size.
    constant("BOARD_WIDTH", BOARD_WIDTH);
    constant("BOARD_HEIGHT", BOARD_HEIGHT);

    function("solve_async", &solve_async);
    value_object<Solver::ScoreMove>("ScoreMove")
        .field("score", &Solver::ScoreMove::score)
        .field("move", &Solver::ScoreMove::move)
        .field("hit", &Solver::ScoreMove::hit);
    class_<Solver>("Solver")
        .constructor<>()
        .function("cancel", &Solver::cancel)
        .function("score_move", &Solver::score_move)
        .function("load_opening_book", &Solver::load_opening_book)
        .function("book_bytes", &Solver::book_bytes)
        .function("get_settings_string", &Solver::get_settings_string)
        ;

    class_<Position>("Position")
        .constructor<>()
        .function("move", select_overload<board(int)>(&Position::move))
        .function("unmove", select_overload<void(int)>(&Position::unmove))
        .function("num_moves", &Position::num_moves)
        .function("is_game_over", &Position::is_game_over)
        .function("is_move_valid", &Position::is_move_valid)
        .function("get_player", &Position::get_player)
        ;
}
