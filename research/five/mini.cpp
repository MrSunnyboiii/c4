// Independent unpruned minimax for the complete small boards. No solver headers.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <vector>

namespace {
#ifndef MINI_HEIGHT
#define MINI_HEIGHT 4
#endif
constexpr int w = 5, h = MINI_HEIGHT, radix = (1 << (h+1))-1;
static_assert(h == 4 || h == 5);
constexpr std::array<int, w> place{1, radix, radix*radix, radix*radix*radix, radix*radix*radix*radix};
// A digit is (2^height - 1) plus the bit string of first-player stones.
std::vector<int8_t> memo(radix * place.back(), 100);
std::array<int, w> height{};
std::array<std::vector<unsigned>, w*h> lines;
std::array<unsigned, w*h+1> states{};

int solve(int key, int ply, unsigned mover, unsigned opponent, int last) {
    if (memo[key] != 100) return memo[key];
    ++states[ply];
    if (last >= 0)
        for (auto line : lines[last])
            if ((opponent & line) == line)
                return memo[key] = -(1 + (w*h-ply)/2);
    if (ply == w*h) return memo[key] = 0;
    int best = -100;
    for (int c = 0; c < w; ++c) {
        if (height[c] == h) continue;
        int y = height[c]++, cell = y*w+c;
        int delta = (ply % 2 ? 1 : 2) * (1 << y) * place[c];
        best = std::max(best, -solve(key+delta, ply+1, opponent, mover | (1u<<cell), cell));
        --height[c];
    }
    return memo[key] = best;
}
}

int main() {
    for (int dx : {0, 1}) for (int dy : {-1, 0, 1}) {
        if (!dx && dy != 1) continue;
        for (int x=0; x<w; ++x) for (int y=0; y<h; ++y) {
            if (x+3*dx>=w || y+3*dy<0 || y+3*dy>=h) continue;
            unsigned mask = 0;
            for (int k=0; k<4; ++k) mask |= 1u << ((y+k*dy)*w+x+k*dx);
            for (int k=0; k<4; ++k) lines[(y+k*dy)*w+x+k*dx].push_back(mask);
        }
    }
    std::cout << "empty," << solve(0,0,0,0,-1) << '\n';
    for (int c=0; c<w; ++c)
        std::cout << "child_" << c << ',' << int(memo[2*place[c]]) << '\n';
    for (int p=0; p<=w*h; ++p) std::cout << "ply_" << p << ',' << states[p] << '\n';
}
