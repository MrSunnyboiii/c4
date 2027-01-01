// Five-column lift with a free top reply. See frontier.md, experiment I.
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

namespace {
using Bits = uint64_t;
constexpr int W = 5, H = BOARD_HEIGHT, T = H-1, R = H+1;
static_assert(H >= 5 && W*(R+1) < 63);
constexpr Bits bit(int x, int y) { return Bits{1} << (x*R+y); }
constexpr Bits bottom = bit(0,0) | bit(1,0) | bit(2,0) | bit(3,0) | bit(4,0);
constexpr Bits tokens = bottom << T, headers = tokens << 1;
constexpr Bits low = tokens-bottom, board = headers-bottom;
#ifdef EXTEND
#define SPACED
static_assert(EXTEND > 0 && EXTEND < (1<<W) && !(EXTEND & (EXTEND<<1)));
constexpr Bits elastic = [] {
    Bits m = 0;
    for (int x=0; x<W; ++x) if (EXTEND & (1<<x)) m |= bit(x,T);
    return m;
}();
#elif defined(SPACED)
constexpr Bits elastic = bit(0,T) | bit(2,T) | bit(4,T);
#else
constexpr Bits elastic = tokens;
#endif
#if defined(SATURATE)
#define MAX_RISE 0
#endif
#ifdef MAX_RISE
static_assert(MAX_RISE >= 0 && MAX_RISE <= 3);
#endif
#if defined(PIN_RACE) && !defined(MAX_RISE)
#error "PIN_RACE requires MAX_RISE"
#endif
#ifdef TWO_EXTRA
static_assert(MAX_RISE == 2);
#endif
#if defined(LOW_ONLY) || defined(FINITE_ATTACK)
constexpr bool rays = false;
#else
constexpr bool rays = true;
#endif
#ifdef FINITE_ATTACK
constexpr Bits attack_zone = board;
#else
constexpr Bits attack_zone = low;
#endif

template<int Stride>
bool four(Bits p) {
    for (int d : {1,Stride,Stride+1,Stride-1}) {
        Bits pairs = p & (p >> d);
        if (pairs & (pairs >> (2*d))) return true;
    }
    return false;
}

bool won(Bits p, Bits zone = low) { return four<R>(p & zone); }

#ifdef EXACT_TAIL
#if !defined(TWO_EXTRA) || !defined(PIN_RACE) || defined(OMIT_TAIL)
#error "EXACT_TAIL requires the two-extra-row pinned model"
#endif
static_assert(H == 7);
constexpr int S = H+3;
constexpr Bits floor9 = (Bits{1} << (S*W)) / ((Bits{1} << S)-1);
constexpr Bits board9 = (floor9 << (H+2))-floor9;

// At most eleven actual holes. B may now use the entire visible board.
bool defend(Bits a, Bits b, bool attack) {
    Bits moves = ((a|b)+floor9) & board9;
    if (!moves) return true;
    for (Bits m=moves; m; m &= m-1)
        if (four<S>((attack ? a : b) | (m & -m))) return !attack;
    for (Bits m=moves; m; m &= m-1) {
        Bits stone = m & -m;
        if (attack && !defend(a|stone,b,false)) return false;
        if (!attack && defend(a,b|stone,true)) return true;
    }
    return attack;
}

bool tail(Bits a, Bits b, Bits pins, int x=0, Bits u=0, Bits v=0) {
    if (x==W) return four<S>(v) || (!four<S>(u) && defend(u,v,true));
    const Bits t = bit(x,T), real = Bits{1} << (x*S+T);
    Bits col = t-bit(x,0);
    u |= (a & col) << (2*x);
    v |= (b & col) << (2*x);
    auto next = [&](Bits first, Bits second) {
        return tail(a,b,pins,x+1,u | (first*real),v | (second*real));
    };
    // Masks from row T upward: A token ABA; B token B.., BAB or ABB;
    // unspent token ... or AB. (Pinned B excludes ABB.)
    if (a & t) return next(5,2);
    if (b & t) return next(0,1) && next(2,5) && ((pins & t) || next(1,6));
    return next(0,0) && next(1,2);
}
#endif

struct Target {
    Bits need{}, ready{}, odd{}, even{}, start{};
    std::vector<Bits> races;
};
std::vector<Target> targets;

// Only high targets incident on or below T can lack a B support.
void initialize() {
    auto high = [](int x, int y) { return Bits{1} << (3*x+y-T); };
    for (auto [dx,dy] : {std::pair{0,1}, {1,0}, {1,1}, {1,-1}}) {
        for (int x=0; x+3*dx<W; ++x) for (int y=0; y<=T+3; ++y) {
            if (y+3*dy < 0 || y+3*dy > T+3) continue;
#ifdef MAX_RISE
            int rise = (dy > 0 ? y+3*dy : y) - T;
            if (!dx || rise <= 0 || rise > MAX_RISE) continue;
#endif
            Target q;
            Bits supports = 0;
            for (int k=0; k<4; ++k) {
                int c = x+k*dx, r = y+k*dy;
                if (r<T) {
                    q.need |= bit(c,r);
                } else {
                    q.ready |= bit(c,T-1);
                    if (r==T) q.start |= bit(c,T);
                    else supports |= high(c,r-1);
                    if ((r-T)%2) q.odd |= bit(c,T);
                    else q.even |= bit(c,T);
                }
            }
            if (!q.start || (!dx && q.odd)) continue;
            for (auto [sx,sy] : {std::pair{0,1}, {1,0}, {1,1}, {1,-1}}) {
                for (int c=0; c+3*sx<W; ++c) for (int r=0; r<=T+2; ++r) {
                    if (r+3*sy < 0 || r+3*sy > T+2) continue;
                    Bits m=0, above=0;
                    for (int i=0; i<4; ++i) {
                        int col=c+i*sx, row=r+i*sy;
                        if (row<T) m |= bit(col,row);
#ifdef PIN_RACE
                        else if (row==T && !(supports & high(col,row))) m |= bit(col,row);
#endif
                        else above |= high(col,row);
                    }
                    if (above && !(above & ~supports) && !(m & q.need)) q.races.push_back(m);
                }
            }
            targets.push_back(q);
        }
    }
}

bool danger(Bits a, Bits b, Bits pinned, Bits drop = 0) {
    if constexpr (!rays) return false;
#ifdef SPACED
    Bits hidden = (((a|b) & ~drop) << 1) & elastic & ~pinned;
    if (won(a | hidden, board)) return true;
    // A diagonal reaching T+1 requires B at T in its endpoint column.
    auto endpoint = [&](int x, int dx) {
        Bits support = bit(x,T);
        Bits line = bit(x+dx,T) | bit(x+2*dx,T-1) | bit(x+3*dx,T-2);
        if (!(elastic & b & support) || (a & line) != line) return false;
#ifdef EXTEND
        if (won(b, (board & ~elastic) | pinned | support)) return false;
#endif
        return true;
    };
    return endpoint(0,1) || endpoint(1,1) || endpoint(3,-1) || endpoint(4,-1);
#endif
#ifdef MAX_RISE
    // Before A's drop, every unpinned open frontier may hide an AB pair.
    Bits ready = ((a|b) & ~drop) << 1;
    if (won((a & low) | (ready & tokens & ~pinned), board)) return true;
#endif
    bool last = std::popcount(board & ~(a|b)) <= 1;
#ifdef OMIT_TAIL
    // Diagnostic only: even the final high attack goes unchecked.
    if (last) return false;
#endif
    for (const auto &q : targets) {
        if ((drop && !(q.need & drop)) || (q.need & ~a) || (q.ready & ~(a|b))) continue;
#ifdef CAUSAL
        // A high stone cannot predate the drop that first supports it.
        // B may still pin that column before the next A turn.
        if (drop & q.ready) continue;
#endif
        if ((q.odd & ~b) || (pinned & (last ? q.start : q.even))) continue;
#ifdef TWO_EXTRA
        // At actual height H+2, T+2 is the ceiling, never an invisible
        // A drop. Before the tail it consumes the column's virtual token.
        Bits ceiling = q.even & ~q.start;
        if ((!last && (ceiling & b)) || (drop && (ceiling & ~a))) continue;
#endif
#ifdef PIN_RACE
        Bits certain = (b & low) | pinned;
#else
        Bits certain = b;
#endif
        bool lost = false;
        for (Bits m : q.races) if (!(m & ~certain)) {
            lost = true;
            break;
        }
        if (!lost) return true;
    }
    return false;
}

constexpr Bits success = Bits{1} << 63;
std::vector<Bits> memo;
std::unordered_set<Bits> emitted;
size_t visits, probes;
std::ofstream out;

bool safe(Bits a, Bits b, Bits pinned, bool emit = false) {
    Bits tops = (a|b)+bottom;
    Bits key = a | tops;
    for (int x=0; x<W; ++x)
        if (pinned & bit(x,T)) key |= Bits{1} << (W*R+x);
    auto &slot = memo[(key * 0x9e3779b97f4a7c15ULL) >> (64-std::countr_zero(memo.size()))];
    if (emit) {
        if (!emitted.insert(key).second) return true;
    } else {
        ++probes;
        if ((slot & ~success)==key) return slot & success;
        ++visits;
    }
    if (danger(a,b,pinned)) {
#ifdef EXACT_TAIL
        if (std::popcount(board & ~(a|b))==1 && tail(a,b,pinned)) {
            slot = key | success;
            return true;
        }
#endif
        slot = key;
        return false;
    }
    Bits moves = tops & board;
#if defined(SPACED) || defined(PIN_RACE)
    // Reject a winning attack before spending time on other subtrees.
    for (Bits m=moves; m; m &= m-1) {
        Bits attack = m & -m;
        if (danger(a|attack,b,pinned,attack)) {
            slot = key;
            return false;
        }
    }
#endif
    for (Bits m=moves; m; m &= m-1) {
        Bits attack = m & -m;
        Bits next = a | attack;
#if !defined(SPACED) && !defined(PIN_RACE)
        if (won(next,attack_zone) || danger(next,b,pinned,attack)) {
            slot = key;
            return false;
        }
#endif
        Bits answers = ((next|b)+bottom) & board;
        if (!answers) continue;
        bool found = false;
        Bits same = (attack << 1) & answers;
        for (Bits rest=answers; rest; ) {
            Bits reply = same ? same : rest & -rest;
            same = 0;
            rest ^= reply;
            Bits pins = rays ? pinned | (reply & elastic & (attack << 1)) : 0;
#if defined(SPACED) || defined(PIN_RACE)
            bool win = won(b|reply,(board & ~elastic) | pins);
#else
            bool win = won(b|reply);
#endif
            if (win || safe(next,b|reply,pins)) {
                if (emit) {
                    out << std::countr_zero(reply)/R;
                    if (!win && !safe(next,b|reply,pins,true)) throw std::logic_error("policy");
                }
                found = true;
                break;
            }
        }
        if (!found) {
            slot = key;
            return false;
        }
    }
    slot = key | success;
    return true;
}
}

int main(int argc, char **argv) {
    if (argc<2 || argc>3) throw std::invalid_argument("history or -, optional output file");
    if (rays) initialize();
    memo.resize(1u << (H<=6 ? 22 : H<=7 ? 25 : 27));
    Bits a=0,b=0;
    std::string s(argv[1]);
    if (s!="-") for (char c : s) {
        int x=c-'0';
        if (x<0 || x>=W) throw std::invalid_argument("history");
        Bits stone = ((a|b)+bottom) & ((bit(x,T-1)-bit(x,0)));
        if (!stone || won(a|stone)) throw std::invalid_argument("unsupported prefix");
        a |= stone;
        std::swap(a,b);
    }
    bool ok = safe(a,b,0);
    std::cout << W << ',' << H << ',' << s << ',' << ok << ',' << visits << ',' << probes << std::endl;
    if (argc==3 && ok) {
        out.exceptions(std::ios::badbit | std::ios::failbit);
        out.open(argv[2]);
        if (!safe(a,b,0,true)) throw std::logic_error("root");
        out << '\n';
        out.close();
    }
}
