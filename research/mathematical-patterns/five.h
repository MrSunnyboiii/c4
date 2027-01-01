#pragma once

#include <optional>
#include <string_view>

// A move attaining score zero, only on the intersection of the two
// certified strategies in visible.md. Columns are zero-based; "-" is empty.
constexpr std::optional<int> five_draw(int height, std::string_view history) {
    if (height < 4) return {};
    if (history == "-") return height == 4 ? 2 : 0;
    if (history.empty() || history.size() > 2 || history[0] < '0' || history[0] > '4') return {};
    int x = history[0]-'0';
    bool reflect = x > 2;
    if (reflect) x = 4-x;
    if (height % 2 == 0 && x != (height == 4 ? 2 : 0)) return {};

    int y = x;
    if (height == 5 && x == 0) y = 1;
    if (height >= 9 && height % 2 && x == 1) y = 2;
    if (reflect) y = 4-y;
    if (history.size() == 1) return y;
    if (history[1] != '0'+y) return {};

    // First player's certified answer to the selected defense.
    if (x != 0 || height == 6) return y;
    if (height % 2 == 0) return 2;
    return reflect ? 3 : 1;
}
