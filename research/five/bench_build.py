"""Build isolated native research probes, from repo root; no production edits."""
import argparse
from pathlib import Path
import shutil
import subprocess

p = argparse.ArgumentParser()
p.add_argument("height", type=int, choices=range(5, 9))
p.add_argument("mode", choices=["base", "on", "profile", "test", "ubsan"])
args = p.parse_args()
h, mode = args.height, args.mode
out = Path("out/five/bench")
tmp = out / f"src-{h}-{mode}"
solver = tmp / "src/solver"
shutil.copytree("src/solver", solver, dirs_exist_ok=True)
probe = tmp / "research/pairing/probe.cpp"
probe.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile("research/pairing/probe.cpp", probe)


def replace(file, old, new):
    s = file.read_text()
    assert s.count(old) == 1, (file, old)
    file.write_text(s.replace(old, new))


flags = ["-O3", "-DNDEBUG", "-std=c++20", "-pthread", "-Wall",
         "-DC4_NUM_THREADS=1", "-DC4_NUM_TABLE_ENTRIES=262147ULL",
         "-DC4_ODD_HEIGHT_PAIRING", "-DC4_CAPPED_PAIRING",
         "-DC4_BOARD_WIDTH=5", f"-DC4_BOARD_HEIGHT={h}"]
if mode != "base":
    flags += ["-DC4_LOCAL_REPLY"]
if mode == "profile":
    # Count certificates irrespective of alpha in a diagnostic-only run.
    # Observe-only follows the old tree. Prune uses the real alpha gate.
    replace(solver / "search.cpp", "if (alpha >= 0) {\n        bool cut", "{\n        bool cut")
    replace(solver / "search.cpp", "if (cut) {", """extern bool window_event(int,int,bool);
        if (window_event(alpha,beta,cut)) {""")
    replace(probe, "// One zero-based", """
#include <map>
static std::map<std::pair<int,int>,std::array<uint64_t,3>> windows;
bool window_event(int alpha,int beta,bool certificate) {
    static const bool observe = std::getenv("C4_OBSERVE_ONLY") != nullptr;
    auto &v = windows[{alpha,beta}];
    bool cut = !observe && alpha >= 0 && certificate;
    v[0]++; v[1] += certificate; v[2] += cut;
    return cut;
}
// One zero-based""")
    replace(probe, "solver.clear_state();\n#ifdef", "windows.clear();\n            solver.clear_state();\n#ifdef")
    replace(probe, "#endif\n            continue;\n        }\n        if (mode == \"cancel\")",
            """#endif
            for (auto [w,v] : windows)
                std::cout << w.first << ',' << w.second << ',' << v[0] << ',' << v[1] << ',' << v[2] << '\\n';
            continue;
        }
        if (mode == "cancel")""")
if mode == "ubsan":
    flags += ["-fsanitize=undefined", "-fno-sanitize-recover=all"]

# Single TU to keep sequential build cost low; identical method for A/B.
units = sorted(solver.rglob("*.cpp"))
if mode == "test":
    shutil.copytree("tst", tmp / "tst", dirs_exist_ok=True)
    units += sorted((tmp / "tst").glob("*.cpp"))
else:
    units += [probe]
unity = tmp / "unity.cpp"
unity.write_text("".join(f'#include "{u.relative_to(tmp)}"\n' for u in units))
subprocess.run(["g++", *flags, str(unity), "-o", str(out / f"{h}-{mode}")], check=True)
