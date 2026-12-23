// Finite AND/OR certificate for arbitrarily tall boards. A attacks, B defends.
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace {
constexpr int W = BOARD_WIDTH, H = BOARD_HEIGHT, K = H-5;
static_assert(K >= 0 && W*(H+1) <= 64);
using Bits = uint64_t;
std::array<std::vector<Bits>, W*H> lines;
std::unordered_map<Bits, bool> memo;
constexpr Bits bit(int x, int y) { return Bits{1} << (x*(H+1)+y); }

bool wins(Bits p, int x, int y) {
    // A cannot win through the top; do not rely on a virtual top win by B either.
    if (y == H-1) return false;
    for (Bits m : lines[x*H+y])
        if ((m & p) == m) return true;
    return false;
}

bool safe(Bits a, Bits b, std::array<int,W> &h) {
    Bits key = a;
    for (int x = 0; x < W; ++x) key |= bit(x,h[x]);
    if (auto it = memo.find(key); it != memo.end()) return it->second;
    for (int x = 0; x < W; ++x) {
        if (h[x] == H) continue;
        int y = h[x]++;
        Bits attack = a | bit(x,y);
        if (wins(attack,x,y)) {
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
            found = wins(reply,c,r) || ((!forced || c == x) && safe(attack,reply,h));
            --h[c];
        }
        --h[x];
        if (!found && !full) return memo[key] = false;
    }
    return memo[key] = true;
}
}

int main(int argc, char **argv) {
    if (argc != 2) throw std::invalid_argument("give one history, - for empty");
    for (int x=0; x<W; ++x) for (int y=0; y<H-1; ++y) {
        for (auto [dx,dy] : {std::pair{0,1}, {1,0}, {1,1}, {1,-1}}) {
            if (x+3*dx >= W || y+3*dy < 0 || y+3*dy >= H-1) continue;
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
}
