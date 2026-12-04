"""One fresh process per workload; reverse arm order on alternating repetitions."""
import argparse
import csv
import subprocess
import sys

# Histories, their reflections, and their continuations belong to one split.
HELD = {
    (7, 6): ["2135202", "462043632", "1305504441", "4344063250152251",
             "6311230624536630055022462362131455"],
    (7, 5): ["24251", "43556632420035111", "15115061561240023525666243"],
    (5, 7): ["42302", "30141431404013041", "32003014024410420303242223"],
    (11, 5): ["74419280409A37A620585786924A00142A856A7621575"],
}

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("width", type=int)
p.add_argument("height", type=int)
p.add_argument("entries", type=int)
p.add_argument("--repeat", type=int, default=3)
p.add_argument("--budget", type=int, default=30)
p.add_argument("--wasm", action="store_true", help="run the Node pthread harness")
p.add_argument("--wide-control", action="store_true", help="additional nonzero-work 11x5 case")
p.add_argument("--mirrored", action="store_true", help="time the reflections in the same split")
p.add_argument("--alternative", default="ON", choices=["ON", "defer", "shallow"])
args = p.parse_args()
w, h, m = args.width, args.height, args.entries
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow("w h entries rep arm history task phase score move nodes ns init_ns rss_kib".split())
histories = HELD[w, h]
if args.wide_control:
    assert (w, h) == (11, 5)
    histories = ["85332350797A73943415119A11975975"]
if args.mirrored:
    histories = ["".join("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[w-1-int(c, 36)] for c in h)
                 for h in histories]
for rep in range(args.repeat):
    for history in histories:
        for task in ["cold", "move", "children", "turns"]:
            arms = ["OFF", args.alternative]
            for arm in (arms if rep % 2 == 0 else reversed(arms)):
                cmd = (["node", f"out/storage-wasm-{w}-{h}-{m}-{arm}/storage_probe.js"]
                       if args.wasm else [f"out/storage-{w}-{h}-{m}-{arm}/storage_probe"])
                prefix = [w, h, m, rep, arm, history, task]
                try:
                    result = subprocess.run(cmd if args.wasm else [*cmd, task],
                                            input=(task+"\n" if args.wasm else "") + history+"\n", text=True,
                                            capture_output=True, timeout=args.budget, check=True)
                except subprocess.TimeoutExpired:
                    writer.writerow(prefix + ["unfinished"] + [""] * 6)
                    continue
                rows = [s.split(",") for s in result.stdout.splitlines()]
                assert rows[0][0] == "init"
                rss = rows.pop()[1] if rows[-1][0] == "rss_kib" else ""
                for row in rows[1:]:
                    writer.writerow(prefix + row + [rows[0][1], rss])
                sys.stdout.flush()
