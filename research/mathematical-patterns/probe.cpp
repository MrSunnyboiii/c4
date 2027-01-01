#include <sys/resource.h>
#include <stdexcept>
#include "five.h"

static Position replay(const std::string &s) {
    Position p;
    if (s == "-") return p;
    for (char c : s) {
        int x = c - '0';
        if (x < 0 || x >= BOARD_WIDTH || p.is_game_over() || !p.is_move_valid(x))
            throw std::invalid_argument("illegal history: " + s);
        p.move(x);
    }
    return p;
}

#ifdef C4_CAPPED_PAIRING
static void applications(const Position &p) {
    using namespace patterns;
    auto [a,b] = p.pattern_stones();
    auto plan = patterns::plan(a, b, N-p.num_moves(), p.find_opponent_threats());
    bool pass = plan.active && beaten(a, b, plan);
    board moves = ((a | b) + BOTTOM_ROW) & VALID_CELLS;
    board removed = redundant(a, b, moves);
    unsigned mask = 0;
    for (int x = 0; x < BOARD_WIDTH; ++x)
        if (removed & (board{1} << (x * BOARD_HEIGHT_1 + BOARD_HEIGHT - 1))) mask |= 1u << x;
    std::cout << ',' << bracket(a,b) << ',' << (pass ? deadline(b,plan) : Position::MAX_SCORE)
              << ',' << mask;
}
#endif

int main(int argc, char **argv) {
    if (argc != 3) throw std::invalid_argument("usage: probe <check|bench|five> <mask>");
    std::string mode(argv[1]);
    int flags = std::stoi(argv[2]);
#ifdef C4_CAPPED_PAIRING
    patterns::enabled = flags;
#else
    if (flags) throw std::invalid_argument("master has no experimental options");
#endif
    using Clock = std::chrono::steady_clock;
    auto start = Clock::now();
    Solver solver;
    auto init = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
    std::string s;
    while (std::cin >> s) {
        auto p = replay(s);
        if (mode == "check") {
            auto result = solver.score_move(p);
            std::cout << s << ',' << result.score << ',' << result.move;
#ifdef C4_CAPPED_PAIRING
            if (!p.is_game_over()) applications(p);
#endif
            std::cout << '\n';
            continue;
        }
        if (mode != "bench" && mode != "five") throw std::invalid_argument(mode);
        if (mode == "five" && BOARD_WIDTH != 5) throw std::invalid_argument("five columns required");
        int expected = 0;
        for (int warm : {0,1}) {
#ifdef PROFILE_RULES
            using namespace patterns;
            counts = {};
            hits = lookups = branches = cutoffs = 0;
#endif
            auto before = solver.get_merged_stats().get_num_nodes();
            start = Clock::now();
            auto proof = mode == "five" ? five_draw(BOARD_HEIGHT,s) : std::nullopt;
            auto result = proof ? Solver::ScoreMove{0,*proof,false} : solver.score_move(p);
            auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
            auto nodes = solver.get_merged_stats().get_num_nodes() - before;
            if (warm && result.score != expected) throw std::logic_error("warm score changed");
            expected = result.score;
            rusage usage{};
            if (getrusage(RUSAGE_SELF, &usage)) throw std::runtime_error("getrusage");
            std::cout << warm << ',' << expected << ',' << result.move << ',' << nodes << ','
                      << ns << ',' << init << ',' << usage.ru_maxrss;
#ifdef PROFILE_RULES
            std::cout << ',' << hits << ',' << lookups << ',' << cutoffs << ',' << branches;
            for (auto c : counts) std::cout << ',' << c.calls << ',' << c.hits << ',' << c.ns;
#endif
            std::cout << std::endl;
            if (!p.is_game_over() && (result.move < 0 || result.move >= BOARD_WIDTH ||
                                      !p.is_move_valid(result.move))) throw std::logic_error("illegal move");
        }
        // In bench mode use one fresh process per history. No verification between passes.
        return 0;
    }
}
