// Finite AND/OR certificate for arbitrarily tall boards. A attacks, B defends.
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace {
constexpr int W = BOARD_WIDTH, H = BOARD_HEIGHT;
#ifdef FRONTIER
constexpr int K = H-2, counted = H-1;
#elif defined(FINITE_ONLY)
constexpr int K = H, counted = H;
#else
constexpr int K = H-5, counted = H-1;
#endif
static_assert(K >= 0 && W*(H+1) <= 64);
using Bits = uint64_t;
std::array<std::vector<Bits>, W*H> lines;
std::unordered_map<Bits, bool> memo;
std::unordered_set<Bits> emitted;
constexpr Bits bit(int x, int y) { return Bits{1} << (x*(H+1)+y); }

#ifdef FRONTIER
#include "frontier.h"
#endif

bool wins(Bits p, int x, int y) {
    // A cannot win through the top; do not rely on a virtual top win by B either.
    if (y == counted) return false;
    for (Bits m : lines[x*H+y])
        if ((m & p) == m) return true;
    return false;
}

bool safe(Bits a, Bits b, std::array<int,W> &h, std::ostream *out = nullptr) {
    Bits key = a;
    for (int x = 0; x < W; ++x) key |= bit(x,h[x]);
    if (out) {
        if (!emitted.insert(key).second) return true;
    } else if (auto it = memo.find(key); it != memo.end()) return it->second;
#ifdef FRONTIER
    if (danger(a,b,at_turn)) return memo[key] = false;
#endif
    for (int x = 0; x < W; ++x) {
        if (h[x] == H) continue;
        int y = h[x]++;
        Bits attack = a | bit(x,y);
        if (wins(attack,x,y)
#ifdef FRONTIER
            || danger(attack,b,on_drop[x*H+y])
#endif
        ) {
            --h[x];
            return memo[key] = false;
        }
        bool found = false, full = true;
        for (int j = 0; j < W && !found; ++j) {
            int c = (x+j)%W;
            if (h[c] == H) continue;
            full = false;
            int r = h[c]++;
            Bits reply = b | bit(c,r);
            bool forced = y >= K && y < H-1;
            bool win = wins(reply,c,r);
            found = win || ((!forced || c == x) && safe(attack,reply,h));
            if (out && found) {
                *out << c;
                if (!win && !safe(attack,reply,h,out)) throw std::logic_error("invalid policy");
            }
            --h[c];
        }
        --h[x];
        if (!found && !full) return memo[key] = false;
    }
    return memo[key] = true;
}
}

int main(int argc, char **argv) {
    if (argc != 2 && argc != 3) throw std::invalid_argument("history or -, optional output file");
#ifdef FRONTIER
    init_frontier();
#endif
    for (int x=0; x<W; ++x) for (int y=0; y<counted; ++y) {
        for (auto [dx,dy] : {std::pair{0,1}, {1,0}, {1,1}, {1,-1}}) {
            if (x+3*dx >= W || y+3*dy < 0 || y+3*dy >= counted) continue;
            Bits m = 0;
            for (int j=0; j<4; ++j) m |= bit(x+j*dx,y+j*dy);
            for (int j=0; j<4; ++j) lines[(x+j*dx)*H+y+j*dy].push_back(m);
        }
    }
    std::array<int,W> h{};
    Bits a=0, b=0;
    for (char digit : std::string(argv[1])) {
        if (digit == '-' && std::string(argv[1]) == "-") break;
        int x = digit-'0';
        if (x < 0 || x >= W || h[x] >= K) throw std::invalid_argument("prefix outside low band");
        int y = h[x]++;
        a |= bit(x,y);
        if (wins(a,x,y)) throw std::invalid_argument("terminal prefix");
        std::swap(a,b);
    }
    bool ok = safe(a,b,h);
    std::cout << W << ',' << H << ',' << K << ',' << argv[1] << ',' << ok << ',' << memo.size() << '\n';
    if (argc == 3) {
        if (!ok) throw std::logic_error("no policy to export");
        std::ofstream out(argv[2]);
        out.exceptions(std::ios::badbit | std::ios::failbit);
        if (!safe(a,b,h,&out)) throw std::logic_error("invalid root");
        out << '\n';
        out.close();
    }
}
