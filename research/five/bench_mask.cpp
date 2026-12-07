// Regression for tall LOCAL_REPLY masks. No search or score oracle needed.
#include "../../src/solver/local_reply.h"

int main() {
    using namespace local_reply;
    static_assert(W == 5 && H >= 5 && H <= 8);
    static const Table t;
    for (const auto &window : t.windows) {
        // Only two holes remain, both in local column 3: attacker takes
        // the penultimate square, defender must take the top. That reply
        // blocks a vertical ending at the top, not one ending below it.
        const auto vertical = window[2*steps[3]][0];
        const uint64_t top = uint64_t{1} << (3*R + H-1);
        if ((vertical & top) || !(vertical & (top >> 1))) return 1;
    }
}
