// First-pair synthesis. Only an independently replayed stream is a proof.
#include <algorithm>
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
#ifndef BOARD_HEIGHT
#define BOARD_HEIGHT 9
#endif
constexpr int W = 5, H = BOARD_HEIGHT, R = H+1;
static_assert(H >= 5 && H <= 10);
constexpr Bits bit(int x, int y) { return Bits{1} << (x*R+y); }
#include "frontier.h"

constexpr Bits bottom = ((Bits{1} << (R*W))-1) / ((1<<R)-1);
constexpr Bits tokens = bottom << T, low = tokens-bottom, board = (tokens<<1)-bottom;
#ifdef LAST_ONLY
constexpr int start_follow = T-1;
#else
constexpr int start_follow = T-2;
#endif
constexpr Bits follow = tokens-(bottom<<start_follow);
constexpr Bits middle = bit(2,H)-bit(2,0);
constexpr Bits inner = (middle << R) | (middle >> R);
constexpr Bits pass = Bits{1} << 63;
constexpr Bits key_mask = (Bits{1} << (R*W))-1;
constexpr Bits max_cost = (pass-1) >> (R*W);
constexpr int index_bits = 25;

Bits first(Bits m) { return m & -m; }
Bits preferred(Bits m) {
    return first((m & middle) ? m & middle : (m & inner) ? m & inner : m);
}
int column(Bits m) { return std::countr_zero(m)/R; }

Bits threats(Bits p) {
    Bits wins = (p << 1) & (p << 2) & (p << 3);
    for (int d : {R,R+1,R-1}) {
        Bits up = (p << d) & (p << (2*d));
        Bits down = (p >> d) & (p >> (2*d));
        wins |= (up & ((p << (3*d)) | (p >> d))) | (down & ((p >> (3*d)) | (p << d)));
    }
    return wins & low;
}

#ifndef NO_SEAL
// Sufficient for following on every remaining attack, including in the real tail.
bool sealed(Bits a, Bits b) {
    Bits possible = low & ~b, unsupported = bottom | (a<<1);
    for (int d : {R,R+1,R-1}) {
        Bits pairs = possible & (possible >> d);
        Bits starts = pairs & (pairs >> (2*d));
        Bits bad = unsupported | (unsupported >> d);
        if (starts & (bad | (bad >> (2*d)))) return false;
    }
    for (const auto &q : at_turn)
        if (!(q.targets & b) && (q.targets & unsupported)) return false;
    return true;
}
#endif

struct Entry { Bits deep{}, recent{}; };
std::vector<Entry> table;
std::unordered_set<Bits> emitted;
std::ofstream out;
uint64_t visits, probes, seals;

bool safe(Bits a, Bits b, Bits used, bool emit = false) {
    Bits tops = used + bottom, moves = tops & board;
    Bits key = a | tops;
    a &= low; // token colors never enter either win predicate
    auto &e = table[(key * 0x9e3779b97f4a7c15ULL) >> (64-index_bits)];
    if (emit) {
        if (!emitted.insert(key).second) return true;
    } else {
        ++probes;
        if ((e.deep & key_mask) == key) return e.deep & pass;
        if ((e.recent & key_mask) == key) return e.recent & pass;
        ++visits;
    }
    uint64_t start = visits;
    auto finish = [&](bool ok) {
        Bits cost = std::min(max_cost,visits-start+1) << (R*W);
        Bits record = key | cost | (ok ? pass : 0);
        if (cost >= (e.deep & ~(key_mask|pass))) std::swap(record,e.deep);
        e.recent = record;
        return ok;
    };
    if (threats(a) & moves) return finish(false);
    if (b & (tokens>>1)) {
        if (danger(a,b,at_turn)) return finish(false);
        for (Bits m=moves & low; m; m &= m-1) {
            Bits q = first(m);
            if (danger(a|q,b,on_drop[std::countr_zero(q)-column(q)])) return finish(false);
        }
    }
    Bits bw = threats(b);
    Bits blocks = moves & bw;
    if (blocks & (blocks-1)) return finish(true);
#ifndef NO_SEAL
    if (sealed(a,b)) {
        ++seals;
        return finish(true);
    }
#endif
    for (Bits rest=blocks ? blocks : moves; rest; ) {
        Bits q = emit ? first(rest) : preferred(rest);
        rest ^= q;
        Bits answers = (moves ^ q) | ((q << 1) & board);
        if (!answers || (answers & bw)) continue;
        Bits next = a | (q & low), aw = threats(next);
#ifdef KEEP_TOKENS
        next |= (key & used & tokens) | (q & tokens);
#endif
        Bits forced = answers & aw;
        if (forced & (forced-1)) return finish(false);
        if (forced) answers = forced;
        if (q & follow) answers &= q << 1;
        answers &= ~(aw >> 1);
        bool found = false;
        while (answers) {
            Bits r = (answers & (q<<1)) ? q<<1 : preferred(answers);
            answers ^= r;
            Bits reply = b | (r & low), child = used | q | r;
            if (safe(next,reply,child)) {
                if (emit) {
                    out << column(r);
                    if (!safe(next,reply,child,true)) throw std::logic_error("bad witness");
                }
                found = true;
                break;
            }
        }
        if (!found) return finish(false);
    }
    return finish(true);
}
}

int main(int argc, char **argv) {
    if (argc < 2 || argc > 3) throw std::invalid_argument("prefix, optional stream path");
#if defined(NO_SEAL) || defined(KEEP_TOKENS)
    if (argc == 3) throw std::invalid_argument("ablation builds do not emit proof streams");
#endif
    std::string s = argv[1];
    if (s.empty() || s.size() >= W*H || (W*H-s.size())%2 != 1)
        throw std::invalid_argument("expected a nonempty prefix leaving odd capacity");
    init_frontier();
    Bits a=0,b=0;
    for (char c : s) {
        int x = c-'0';
        if (x<0 || x>=W) throw std::invalid_argument("column");
        Bits m = ((a|b)+bottom) & (bit(x,start_follow)-bit(x,0));
        if (!m || (m & threats(a))) throw std::invalid_argument("unsupported or terminal prefix");
        a |= m;
        std::swap(a,b);
    }
    table.resize(1<<index_bits);
    bool ok = safe(a,b,a|b);
    std::cout << s << ',' << ok << ',' << visits << ',' << probes << ',' << seals << std::endl;
    if (ok && argc == 3) {
        out.exceptions(std::ios::failbit | std::ios::badbit);
        out.open(argv[2]);
        if (!safe(a,b,a|b,true)) throw std::logic_error("root");
        out << '\n';
        out.close();
    }
}
