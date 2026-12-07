// Research probe: expose valid segment bits in the coordinate oracle's order.
#include "../../src/solver/local_reply.h"
#include <iostream>
#include <string>

int main() {
    using namespace local_reply;
    static const Table table;
    std::string heights;
    while (std::cin >> heights) {
        if (heights.size() != W || heights.find_first_not_of("012345") != std::string::npos) return 1;
        uint64_t result = 0;
        int line = 0;
        for (int dir : {0, 1, 3, 2}) {
            int dx = dir != 0, dy = dir == 2 ? -1 : dir != 1;
            for (int x = 0; x+3*dx < W; ++x) {
                int start = dx ? x : std::max(0, x-3);
                int index = 0;
                for (int c = 0; c < W; ++c) {
                    int holes = H-(heights[c]-'0');
                    if (holes < 0) return 1;
                    index += holes*steps[c >= start && c < start+4 ? c-start : 4];
                }
                for (int y = 0; y < H; ++y) {
                    int end = y + 3*dy;
                    if (end < 0 || end >= H) continue;
                    int anchor = (x+3*dx-start)*R + end;
                    result |= uint64_t((table.windows[start][index][dir] >> anchor) & 1) << line++;
                }
            }
        }
        std::cout << result << '\n';
    }
}
