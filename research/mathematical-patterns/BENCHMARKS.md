# Benchmark ledger

Unmodified master at the SHA in RESEARCH_STATE. Pre-change profile (not
timing evidence), [raw probe output](baseline.txt), from repository root:

```sh
mkdir -p build/patterns
g++ -std=c++20 -O3 -DNDEBUG -Wall -pthread -DC4_BOARD_WIDTH=4 -DC4_BOARD_HEIGHT=8 -DC4_NUM_THREADS=1 -DC4_NUM_TABLE_ENTRIES=1048583ULL -DC4_ODD_HEIGHT_PAIRING -DC4_CAPPED_PAIRING -DC4_PROFILE_PAIRING research/pairing/probe.cpp src/solver/*.cpp src/solver/parallel/*.cpp src/solver/util/*.cpp -o build/patterns/baseline
echo - | build/patterns/baseline bench
```

Empty 4x8: 308,231 recursive nodes. Of 323,157 pair calls, 157,690
unmatched rejections vs 27,403 vertical. Odd holes and unmatched lines
account for 3,147,932 and 2,830,090 inclusive downstream nodes (overlapping
ancestors, not savings). 22,900 cap cuts in 136,007 calls. Target both.
