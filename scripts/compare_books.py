"""Pack all policies BEFORE recording holdout games, then replay each distinct byte stream."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def run(tool, *args, capture=True):
    result = subprocess.run([sys.executable, Path(__file__).with_name(tool), *map(str, args)],
                            check=True, text=True, stdout=subprocess.PIPE if capture else None)
    return json.loads(result.stdout) if capture else None


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="contains candidates.db and training reach.json")
    parser.add_argument("--probe", required=True)
    parser.add_argument("--bytes", nargs="+", type=int, default=[n << 20 for n in (8, 16, 32)])
    parser.add_argument("--games", type=int, default=8)
    parser.add_argument("--reps", type=int, default=3)
    parser.add_argument("--seed", type=int, default=8209)
    parser.add_argument("--seconds", type=int, required=True, help="deadline per trace/replay command")
    args = parser.parse_args()
    directory = args.directory
    books = {}
    for budget in args.bytes:
        for policy in ("shallow", "expensive", "weighted"):
            for codec in ("flat", "heights"):
                f = directory / f"{budget}-{policy}-{codec}.c4ob"
                stats = run("pack_book.py", directory / "candidates.db", f, "--bytes", budget,
                            "--policy", policy, "--codec", codec, "--reach", directory / "reach.json")
                books[f.name] = dict(**stats, sha256=digest(f))

    manifest = dict(seed=args.seed, games=args.games, reps=args.reps, books=books,
                    probe_sha256=digest(Path(args.probe)), reach_sha256=digest(directory/"reach.json"))
    (directory/"frozen.json").write_text(json.dumps(manifest, indent=2) + "\n")
    common = ["--probe", args.probe, "--seconds", args.seconds]
    trace = directory / "holdout.json"
    run("book_workload.py", "traces", trace, "--games", args.games, "--seed", args.seed, *common, capture=False)
    results = {}
    baseline = {}
    replay = ["replay", trace, "--reps", args.reps, *common]
    for name, sha in [("none", "none")] + [(name, b["sha256"]) for name, b in books.items()]:
        if sha in results:
            continue  # Equal SHA here is checked against the actual files before sharing a measurement.
        path = directory / name
        if name != "none" and any(path.read_bytes() != (directory / n).read_bytes()
                                  for n, b in books.items() if b["sha256"] == sha and n != name):
            raise ValueError("digest collision")
        results[sha] = run("book_workload.py", *replay, *(["--book", path] if name != "none" else []))
        profile = results[sha].pop("turn_profile")
        if name == "none":
            baseline = profile
        # Book hits skip TT writes. Measure the downstream change on *matched*
        # missed turns, not against the distribution of all no-book turns.
        for idx, metric in [(1, "nodes"), (2, "ns")]:
            results[sha][f"miss_delta_{metric}"] = sum(row[idx] - baseline[s][idx]
                                                       for s, row in profile.items() if not row[0])
        print(name, json.dumps(results[sha]), flush=True)
        (directory/"timings.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
