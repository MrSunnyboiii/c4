#ifndef OPENING_BOOK_H_
#define OPENING_BOOK_H_

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>

#include "position.h"

class OpeningBook {
   public:
    static std::shared_ptr<const OpeningBook> load(const std::string &path);
    bool probe(const Position &pos, int &score, int &move) const;
    size_t bytes() const { return size; }

   private:
    std::unique_ptr<uint8_t[]> data;
    size_t size{};
    uint32_t count{};
    uint32_t groups{};
    bool heights{};
};

#endif
