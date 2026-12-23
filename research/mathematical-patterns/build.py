"""Build a native single-worker laboratory in build/patterns; never edit src/."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SRC = ROOT / "src/solver"
OUT = ROOT / "build/patterns"


def insert(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(f"expected one {anchor!r}; review the instrumentation against master")
    return text.replace(anchor, replacement)


def source(mode):
    # One translation unit so the bitboard tests share master's internal helpers.
    header = (SRC / "position.h").read_text()
    search = (SRC / "search.cpp").read_text()
    table = (SRC / "table.cpp").read_text()
    if mode != "master":
        header = insert(header, "    // Returns the first board after a move on top of the given column.",
                        "    auto pattern_stones() const { return std::pair{b0,b1}; }")
        search = insert(search, "    int value = -INF_SCORE;", """
    if ((patterns::enabled & patterns::tips) && (non_losing_moves & (COLUMN_HEADERS >> 1))) {
        auto [a,b] = node.pos.pattern_stones();
        non_losing_moves ^= patterns::measure<patterns::tips>([&] {
            return patterns::redundant(a,b,non_losing_moves);
        });
    }
    int value = -INF_SCORE;""")
        search = insert(search, "    // If we do not have a forced move then this position cannot be statically evaluated.", """
    if (patterns::enabled & ~patterns::tips) {
        int proof = patterns::bound(node.pos, opponent_threats, alpha);
        if (proof <= alpha) {
            is_static = true;
            return proof;
        }
    }""")
    if mode == "profile":
        table = insert(table, "    Entry entry_1 = table[index];",
                       "    ++patterns::lookups;\n    Entry entry_1 = table[index];")
        table = table.replace("stats->lookup_success();", "++patterns::hits; stats->lookup_success();")
        search = insert(search, "    stats->new_interior_node(type);", """
    ++patterns::branches;
    patterns::cutoffs += alpha >= beta;
    stats->new_interior_node(type);""")
    rest = sorted(p.relative_to(SRC) for p in SRC.rglob("*.cpp")
                  if p.name not in ("position.cpp", "search.cpp", "table.cpp"))
    if mode == "dense":
        return '\n'.join(['#include <utility>', header, '#include "position.cpp"',
                          '#include "rules.h"', '#include "dense.cpp"'])
    probe = '#include "probe.cpp"'
    if mode == "cancel":
        probe = insert((HERE.parent / "pairing/probe.cpp").read_text(),
                       "    Solver solver;", "    patterns::enabled = 15;\n    Solver solver;")
    return '\n'.join(['#include <utility>', header, '#include "position.cpp"',
                      '' if mode == "master" else '#include "rules.h"', table, search,
                      *(f'#include "{p}"' for p in rest), probe])


def build(w, h, mode):
    if mode not in ("master", "lab", "profile", "sanitize", "reply", "dense", "cancel"):
        raise ValueError(mode)
    OUT.mkdir(parents=True, exist_ok=True)
    binary = OUT / f"{w}x{h}-{mode}"
    flags = ["-std=c++20", "-pthread", "-Wall", "-O3", "-DNDEBUG",
             f"-I{SRC}", f"-I{HERE}", f"-DC4_BOARD_WIDTH={w}", f"-DC4_BOARD_HEIGHT={h}",
             "-DC4_NUM_THREADS=1", "-DC4_NUM_TABLE_ENTRIES=1048583ULL"]
    if mode != "master":
        flags += ["-DC4_ODD_HEIGHT_PAIRING", "-DC4_CAPPED_PAIRING"]
    if mode == "profile":
        flags += ["-DPROFILE_RULES"]
    if mode == "reply":
        flags += ["-DC4_FOUR_REPLY" if w == 4 else "-DC4_LOCAL_REPLY"]
    if mode == "sanitize":
        flags += ["-O1", "-UNDEBUG", "-fsanitize=undefined", "-fno-sanitize-recover=all"]
    subprocess.run(["g++", *flags, "-x", "c++", "-", "-o", binary],
                   input=source(mode), text=True, check=True)


if __name__ == "__main__":
    for shape in sys.argv[2:]:
        for mode in sys.argv[1].split(","):
            print(shape, mode, flush=True)
            build(*map(int, shape.split("x")), mode)
