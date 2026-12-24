// Independent coordinate minimax. Position travels alongside ONLY to audit the rules.
// Mixed-radix indexing follows research/five/mini.cpp on research/five-column-draws.
#include <cstdio>
#include <filesystem>
#include <vector>

namespace audit {
constexpr int W = BOARD_WIDTH, H = BOARD_HEIGHT, N = W*H, radix = (2 << H) - 1;
static_assert(W <= 5 && H <= 5);
constexpr auto stride = [] {
    std::array<unsigned, W+1> a{1};
    for (int i = 0; i < W; ++i) a[i+1] = a[i]*radix;
    return a;
}();
std::vector<int8_t> memo(stride[W], 100);
std::array<std::vector<unsigned>, N> lines;
std::array<int, W> height{};
std::string path;
std::FILE *logfile;
long long total, terminal, eliminated, brackets, pairs, stronger;

struct Record {
    unsigned index;
    int8_t score;
    uint8_t done, removed, proofs;
};

void accept(Record row) {
    memo.at(row.index) = row.score;
    ++total;
    terminal += row.done;
    eliminated += row.removed;
    brackets += row.proofs & 1;
    pairs += (row.proofs >> 1) & 1;
    stronger += (row.proofs >> 2) & 1;
}

int solve(unsigned key, unsigned a, unsigned b, int last, Position &p) {
    if (memo[key] != 100) return memo[key];
    int ply = int(path.size());
    Record row{key, -100, 0, 0, 0};
    if (last >= 0) {
        for (unsigned m : lines[last]) {
            if ((m & b) == m) {
                row.score = -(1 + (N-ply)/2);
                row.done = 1;
                break;
            }
        }
    }
    if (!row.done && ply == N) {
        row.score = 0;
        row.done = 1;
    }
    if (!row.done) {
        std::array<int,W> values{};
        for (int x = 0; x < W; ++x) {
            if (height[x] == H) continue;
            int y = height[x]++, cell = y*W+x;
            unsigned delta = ((ply % 2 ? 1u : 2u) << y) * stride[x];
            path += char('0'+x);
            auto old = p.move(x);
            values[x] = -solve(key+delta, b, a | (1u << cell), cell, p);
            p.unmove(old);
            path.pop_back();
            --height[x];
            row.score = std::max<int>(row.score, values[x]);
        }
        auto [us, them] = p.pattern_stones();
        bool follow = patterns::bracket(us, them);
        auto plan = patterns::plan(us, them, N-ply, p.find_opponent_threats());
        bool pass = plan.active && patterns::beaten(us, them, plan);
        int bound = pass ? patterns::deadline(them, plan) : 100;
        int prior = (N-ply) % 2 ? p.upper_bound_from_cap(p.find_opponent_threats())
                                : p.upper_bound_from_pairs();
        if ((follow && row.score > 0) || row.score > bound)
            throw std::logic_error("invalid upper bound at " + path);
        row.proofs = follow | (pass << 1) | ((bound < prior) << 2);
        board tips = ((us | them) + BOTTOM_ROW) & (COLUMN_HEADERS >> 1);
        for (int i = 0; i < W; ++i) {
            if (height[i] != H-1) continue;
            board u = board{1} << (i*(H+1)+H-1);
            for (int j = 0; j < W; ++j) {
                if (height[j] != H-1 || values[i] >= values[j]) continue;
                board v = board{1} << (j*(H+1)+H-1);
                if (patterns::dominates(us, them, u, v))
                    throw std::logic_error("invalid dominance at " + path);
            }
        }
        row.removed = count_bits(patterns::redundant(us, them, tips));
    }
    if (std::fwrite(&row, sizeof row, 1, logfile) != 1) throw std::runtime_error("write checkpoint");
    accept(row);
    return row.score;
}
} // namespace audit

int main(int argc, char **argv) {
    using namespace audit;
    if (argc != 2) throw std::invalid_argument("pass a private, shape-specific checkpoint path");
    for (int x = 0; x < W; ++x) for (int y = 0; y < H; ++y) {
        for (auto [dx,dy] : {std::pair{0,1}, {1,0}, {1,1}, {1,-1}}) {
            if (x+3*dx >= W || y+3*dy < 0 || y+3*dy >= H) continue;
            unsigned mask = 0;
            for (int k = 0; k < 4; ++k) mask |= 1u << ((y+k*dy)*W+x+k*dx);
            for (int k = 0; k < 4; ++k) lines[(y+k*dy)*W+x+k*dx].push_back(mask);
        }
    }
    if (std::filesystem::exists(argv[1])) {
        auto size = std::filesystem::file_size(argv[1]);
        std::filesystem::resize_file(argv[1], size - size % sizeof(Record));
    }
    logfile = std::fopen(argv[1], "a+b");
    if (!logfile) throw std::runtime_error("open checkpoint");
    std::rewind(logfile);
    Record row;
    while (std::fread(&row, sizeof row, 1, logfile)) accept(row);
    if (std::ferror(logfile)) throw std::runtime_error("read checkpoint");
    Position p;
    int value = solve(0,0,0,-1,p);
    if (std::fclose(logfile)) throw std::runtime_error("flush checkpoint");
    std::cout << W << 'x' << H << ',' << value << ',' << total << ',' << terminal << ','
              << eliminated << ',' << brackets << ',' << pairs << ',' << stronger << '\n';
}
