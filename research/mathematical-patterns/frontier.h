// Included inside lift.cpp's private namespace. The low board ends at T-1.
constexpr int T = H-1;
static_assert(T >= 4 && W*(T+2) <= 64);

struct Crossing {
    Bits targets{}, full{}, support{};
    std::vector<Bits> blocks;
};
std::vector<Crossing> at_turn;
std::array<std::vector<Crossing>, W*H> on_drop;

void init_frontier() {
    Bits low = 0;
    for (int x = 0; x < W; ++x)
        for (int y = 0; y < T; ++y) low |= bit(x,y);
    for (int start = 0; start <= W-4; ++start) {
        for (int dx : {-1,1}) for (int high = T; high <= T+2; ++high) {
            Crossing q;
            Bits shadow = 0;
            for (int i = 0; i < 4; ++i) {
                int x = start + (dx == 1 ? i : 3-i), y = high-i;
                if (y < T) q.targets |= bit(x,y);
                else {
                    q.full |= bit(x,T-1);
                    if (y == T) q.support = bit(x,T-1);
                    shadow |= bit(x,y-1);
                }
            }
            // A completion forces B onto the high supports. A B line
            // through these supports can then refute this attack.
            for (auto [sx,sy] : {std::pair{0,1}, {1,0}, {1,1}, {1,-1}}) {
                for (int x=0; x+3*sx<W; ++x) for (int y=0; y<=T+1; ++y) {
                    if (y+3*sy < 0 || y+3*sy > T+1) continue;
                    Bits line = 0;
                    for (int i=0; i<4; ++i) line |= bit(x+sx*i,y+sy*i);
                    if ((line & ~low) && !(line & ~(shadow|low)) && !(line & q.targets))
                        q.blocks.push_back(line & low);
                }
            }
            at_turn.push_back(q);
            for (int x=0; x<W; ++x) for (int y=0; y<T; ++y)
                if (q.targets & bit(x,y)) on_drop[x*H+y].push_back(q);
        }
    }
}

bool danger(Bits a, Bits b, const std::vector<Crossing> &tests) {
    for (const auto &q : tests) {
        if ((a & q.targets) != q.targets || (q.full & ~(a|b)) || !(q.support & b)) continue;
        bool beaten = false;
        for (Bits block : q.blocks) {
            if ((b & block) == block) {
                beaten = true;
                break;
            }
        }
        if (!beaten) return true;
    }
    return false;
}
