#include "opening_book.h"

#include <algorithm>
#include <array>
#include <bit>
#include <cstring>
#include <fstream>
#include <limits>
#include <new>

namespace {
constexpr int cells = BOARD_WIDTH * BOARD_HEIGHT;
constexpr std::streamoff max_file_bytes = 32 * 1024 * 1024;
constexpr int stride = BOARD_HEIGHT + 1;
constexpr int height_bits = std::bit_width(unsigned(BOARD_HEIGHT));
constexpr size_t packed_bytes(int ply) { return (BOARD_WIDTH * height_bits + ply + 7) / 8; }
using Code = std::array<uint8_t, std::max(sizeof(board), packed_bytes(cells))>;

uint32_t le32(const uint8_t *p) {
    return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24);
}

int compare(const uint8_t *a, const uint8_t *b, size_t n) {
    while (n--) {
        if (a[n] != b[n]) return int(a[n]) - int(b[n]);
    }
    return 0;
}

int signed_score(uint8_t b) { return b < 128 ? int(b) : int(b) - 256; }

int bit(const uint8_t *p, int i) { return (p[i / 8] >> (i % 8)) & 1; }

void put_bit(Code &p, int i, board value) {
    p[i / 8] |= uint8_t((value & 1) << (i % 8));
}

board column(board key, int col) {
    constexpr board mask = ~board(0) >> (sizeof(board) * 8 - stride);
    return (key >> (stride * col)) & mask;
}

int height(board col) {
    int h = 0;
    while (col >>= 1) ++h;
    return h;
}

void encode(Code &code, board key, bool heights) {
    if (!heights) {
        for (size_t i = 0; i < sizeof(board); ++i) code[i] = uint8_t(key >> (8 * i));
        return;
    }
    int offset = height_bits * BOARD_WIDTH;
    for (int i = 0; i < BOARD_WIDTH; ++i) {
        board col = column(key, i);
        int h = height(col);
        for (int j = 0; j < height_bits; ++j) put_bit(code, i * height_bits + j, h >> j);
        for (int j = 0; j < h; ++j) put_bit(code, offset++, col >> j);
    }
}

bool decode(const uint8_t *p, int ply, board &key) {
    key = 0;
    if (ply < 0) {
        for (size_t i = 0; i < sizeof(board); ++i) key |= board(p[i]) << (8 * i);
        return true;
    }
    int offset = height_bits * BOARD_WIDTH, end = offset + ply;
    for (int i = 0; i < BOARD_WIDTH; ++i) {
        int h = 0;
        for (int j = 0; j < height_bits; ++j) h |= bit(p, i * height_bits + j) << j;
        if (h > BOARD_HEIGHT || offset + h > end) return false;
        board col = board(1) << h;
        for (int j = 0; j < h; ++j) col |= board(bit(p, offset++)) << j;
        key |= col << (stride * i);
    }
    return offset == end && (end % 8 == 0 || p[end / 8] >> (end % 8) == 0);
}

bool valid_record(board key, int score, int move) {
    if constexpr (stride * BOARD_WIDTH < 8 * sizeof(board)) {
        if (key >> (stride * BOARD_WIDTH)) return false;
    }
    if (move >= BOARD_WIDTH) return false;
    board reflected = 0;
    int ply = 0;
    for (int i = 0; i < BOARD_WIDTH; ++i) {
        board col = column(key, i);
        if (!col) return false;  // Every column, even an empty one, has a header.
        int h = height(col);
        if (i == move && h == BOARD_HEIGHT) return false;
        reflected |= col << ((BOARD_WIDTH - 1 - i) * stride);
        ply += h;
    }
    // The key contains normalized colors, not a replayable game history.
    return key <= reflected && !(score < 0 && ply + 2 > cells)
        && score >= std::max(Position::MIN_SCORE, -score_win_at(ply + 2))
        && score <= std::min(Position::MAX_SCORE, score_win_at(ply + 1));
}
}  // namespace

std::shared_ptr<const OpeningBook> OpeningBook::load(const std::string &path) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    std::streamoff length = in.tellg();
    std::array<uint8_t, 24> header{};
    if (length < std::streamoff(header.size()) || length > max_file_bytes || !in.seekg(0) ||
        !in.read(reinterpret_cast<char *>(header.data()), header.size())) return {};
    if (std::memcmp(header.data(), "C4OB", 4) || header[4] != 1 || header[5] != BOARD_WIDTH ||
        header[6] != BOARD_HEIGHT || header[7] != 1 || header[8] != 1 || header[9] > 1 ||
        header[10] != sizeof(board) || header[11] != 0 || !STRONG_SOLVES_ENABLED) return {};

    bool heights = header[9] == 1;
    uint32_t count = le32(&header[12]), groups = le32(&header[16]);
    if ((!heights && groups) || groups > cells || groups > count) return {};
    std::array<uint8_t, cells * 8> index{};
    size_t index_bytes = groups * 8;
    if (!in.read(reinterpret_cast<char *>(index.data()), index_bytes)) return {};
    uint64_t total = index_bytes, records = 0;
    if (heights) {
        for (unsigned g = 0; g < groups; ++g) {
            const uint8_t *ix = index.data() + g * 8;
            uint32_t ply = le32(ix), n = le32(ix + 4);
            if (ply >= cells || (g && ply <= le32(ix - 8)) || !n) return {};
            records += n;
            total += uint64_t(n) * (packed_bytes(ply) + 2);
        }
        if (records != count) return {};
    } else {
        total = uint64_t(count) * (sizeof(board) + 2);
    }
    if (total != uint64_t(length) - header.size() ||
        total > uint64_t(std::numeric_limits<std::ptrdiff_t>::max()) ||
        total > uint64_t(std::numeric_limits<std::streamsize>::max())) return {};

    auto book = std::make_shared<OpeningBook>();
    book->size = size_t(total);
    book->count = count;
    book->groups = groups;
    book->heights = heights;
    if (total) {
        book->data.reset(new (std::nothrow) uint8_t[book->size]);
        if (!book->data) return {};
        std::memcpy(book->data.get(), index.data(), index_bytes);
        if (!in.read(reinterpret_cast<char *>(book->data.get() + index_bytes), book->size - index_bytes)) return {};
    }
    uint32_t checksum = 2166136261u;
    for (size_t i = 0; i < book->size; ++i) checksum = (checksum ^ book->data[i]) * 16777619u;
    if (checksum != le32(&header[20])) return {};

    size_t offset = index_bytes;
    for (unsigned g = 0; g < (heights ? groups : 1); ++g) {
        int ply = heights ? int(le32(&index[g * 8])) : -1;
        uint32_t n = heights ? le32(&index[g * 8 + 4]) : count;
        size_t k = heights ? packed_bytes(ply) : sizeof(board);
        for (uint32_t i = 0; i < n; ++i, offset += k + 2) {
            const uint8_t *p = book->data.get() + offset;
            board key;
            if ((i && compare(p - (k + 2), p, k) >= 0) || !decode(p, ply, key) ||
                !valid_record(key, signed_score(p[k]), p[k + 1])) return {};
        }
    }
    return book;
}

bool OpeningBook::probe(const Position &pos, int &score, int &move) const {
    if (!count || pos.is_game_over()) return false;
    size_t offset = groups * 8, k = sizeof(board);
    uint32_t n = count;
    if (heights) {
        n = 0;
        for (unsigned g = 0; g < groups; ++g) {
            const uint8_t *ix = data.get() + 8 * g;
            int ply = int(le32(ix));
            if (ply > pos.num_moves()) break;
            k = packed_bytes(ply);
            if (ply == pos.num_moves()) { n = le32(ix + 4); break; }
            offset += size_t(le32(ix + 4)) * (k + 2);
        }
        if (!n) return false;
    }
    bool mirrored;
    Code needle{};
    encode(needle, pos.hash(mirrored), heights);
    uint32_t lo = 0, hi = n;
    while (lo < hi) {
        uint32_t mid = lo + (hi - lo) / 2;
        const uint8_t *p = data.get() + offset + size_t(mid) * (k + 2);
        int cmp = compare(p, needle.data(), k);
        if (cmp < 0) lo = mid + 1;
        else if (cmp > 0) hi = mid;
        else {
            int col = mirrored ? BOARD_WIDTH - 1 - p[k + 1] : p[k + 1];
            if (!pos.is_move_valid(col)) return false;
            move = col;
            score = signed_score(p[k]);
            return true;
        }
    }
    return false;
}
