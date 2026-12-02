"""Linux native, one pinned process per sample; run from the repository root."""

import argparse
import csv
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--budget", type=int, default=60, help="seconds per process including setup")
    args = parser.parse_args()
    versions = [("base", args.baseline), ("candidate", args.candidate)]
    cases = []
    for group in ("opening_L1", "opening_L2", "opening_L3", "midgame_L2", "endgame_L1"):
        lines = (Path("tst/data/7x6") / (group + ".txt")).read_text().splitlines()
        for line in (lines[11:12] if group == "opening_L3" else lines[10:14]):
            hist, score = line.split()
            cases.append((group, hist, int(score)))

    def run(exe, cache, mode, hist):
        return subprocess.check_output([exe, cache, mode, hist], text=True, timeout=args.budget).strip()

    # Full-window child scores from the unchanged solver, outside measured processes.
    masks = {}
    for _, hist, score in cases:
        values = [tuple(map(int, item.split(":"))) for item in
                  run(args.baseline, "values", "best", hist).split()]
        if max(v for _, v in values) != score:
            raise ValueError(f"{hist}: child values {values} disagree with fixture {score}")
        masks[hist] = sum(1 << c for c, v in values if v == score)

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("rep group history cache mode version score mask root_nodes full_nodes root_ns full_ns rss_kib".split())
    for rep in range(args.repeat):
        for group, hist, score in cases:
            for cache in ("cold", "parent"):
                for mode in ("best", "columns"):
                    for version, exe in (versions if rep % 2 == 0 else reversed(versions)):
                        prefix = [rep, group, hist, cache, mode, version]
                        try:
                            data = list(map(int, run(exe, cache, mode, hist).split(",")))
                        except subprocess.TimeoutExpired:
                            writer.writerow(prefix + ["unfinished"] + [""] * 6)
                        else:
                            value, mask = data[:2]
                            valid = (mask == masks[hist] if mode == "columns" else
                                     mask.bit_count() == 1 and mask & masks[hist])
                            if value != score or not valid:
                                raise ValueError(f"{prefix}: got {data}, expected {score}, mask {masks[hist]}")
                            writer.writerow(prefix + data)
                        sys.stdout.flush()


if __name__ == "__main__":
    main()
