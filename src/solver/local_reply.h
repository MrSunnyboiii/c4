#ifndef LOCAL_REPLY_H_
#define LOCAL_REPLY_H_

#include "settings.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <limits>
#include <type_traits>

// See research/wide/README.md. Internal to position.cpp; entries contain
// possible line endpoints in window coordinates, not scores or TT keys.
namespace local_reply {
constexpr int W = BOARD_WIDTH, H = BOARD_HEIGHT, R = H + 1, M = W - 4;
static_assert((W >= 4 && W <= 7 && H >= 4 && H <= 5) || (W == 5 && H >= 6 && H <= 8));
constexpr int special = (W - 2) / 2;
constexpr int steps[] = {1, R, R*R, R*R*R, R*R*R*R};
constexpr int states = steps[4] * (M*H + 1);
constexpr int shifts[] = {1, R, R-1, R+1};
// Four columns in window coordinates, with a header gap after each.
constexpr int last_endpoint = 3*R + H-1;
using Mask = std::conditional_t<(last_endpoint < 32), uint32_t, uint64_t>;
static_assert(last_endpoint < std::numeric_limits<Mask>::digits);
static_assert(2*(R+1) < std::numeric_limits<Mask>::digits);  // largest blocked-mask shift
using Row = std::array<Mask, 4>;

struct Table {
    std::array<std::array<Row, states>, W-3> windows{};
    Table() {
        for (int start = 0; start <= M; ++start)
            for (int i = 0; i < states; ++i) fill(start, i);
    }

private:
    void fill(int start, int i) {
        int outside = i / steps[4], total = outside;
        int holes[4];
        for (int c = 0; c < 4; ++c) {
            holes[c] = i / steps[c] % R;
            total += holes[c];
        }
        auto &rows = windows[start];
        if (total <= 1) {
            rows[i].fill(std::numeric_limits<Mask>::max());
            return;
        }
        // Digit 4 pools every column outside this window. A reply in that
        // digit consumes a hole without blocking any local endpoint.
        auto slot = [start](int c) { return c >= start && c < start+4 ? c-start : 4; };
        for (int x = 0; x < W; ++x) {
            int a = slot(x);
            int low = a < 4 ? holes[a] : std::max(1, outside - (M-1)*H);
            int high = a < 4 ? holes[a] : std::min(H, outside);
            for (int z = std::max(1, low); z <= high; ++z) {
                auto reply = [&](int b) {
                    const auto &child = rows[i - steps[a] - steps[b]];
                    Mask bit = b == 4 ? 0 : Mask{1} << (b*R + H-holes[b] + (a == b));
                    for (int d = 0; d < 4; ++d) {
                        Mask blocked = bit | (bit << shifts[d]);
                        rows[i][d] |= child[d] & ~(blocked | (blocked << (2*shifts[d])));
                    }
                };
                if (!(total & 1) && z == H && (x == special || x == special+1)) {
                    int mate = slot(2*special+1-x);
                    int rest = outside - (a == 4 ? z : 0);
                    int other = M - (a == 4) - 1;
                    // When the mate is hidden, allow either response if both
                    // an empty and an occupied mate fit the outside total.
                    int hi = mate < 4 ? holes[mate] : std::min(H, rest);
                    int lo = mate < 4 ? holes[mate] : std::max(0, rest-other*H);
                    if (hi == H) reply(mate);
                    if (lo == H) continue;
                }
                if (z > 1) {
                    reply(a);
                    continue;
                }
                int left = outside - (a == 4), slots = M - (a == 4);
                for (int j = 0; j < W; ++j) {
                    int c = (H % 2 && !(total & 1) && j) ? (j == 1 ? W-1 : j-1) : j;
                    if (c == x) continue;
                    int b = slot(c);
                    if (b < 4) {
                        if (!holes[b]) continue;
                        reply(b);
                        break;
                    }
                    if (left) reply(4);
                    // A later fallback is possible only if all remaining
                    // outside holes fit strictly after this outside column.
                    if (left > --slots * H) break;
                }
            }
        }
    }
};
}
#endif
