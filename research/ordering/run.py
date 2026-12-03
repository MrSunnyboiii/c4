"""One process/empty TT per family/workload/arm. First trace turn doubles as cold trial."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(case, arm, mode, workers, timeout, log):
    exe = f"out/order-{case['board']}-{workers}-{arm}/probe"
    histories = [case["root"]]*2 if mode == "root" else case["trace"]
    with log.open("wb") as err:
        try:
            p = subprocess.run([exe, mode], input="\n".join(histories).encode(),
                               stdout=subprocess.PIPE, stderr=err, timeout=timeout, check=True)
            output, status = p.stdout, "complete"
        except subprocess.TimeoutExpired as e:
            output, status = e.stdout or b"", "unfinished"
    lines = output.decode().splitlines()
    turns = []
    init_ns = None
    for line in lines:
        hist, *parts = line.split()
        if hist == "init":
            init_ns, w, h, t, *cfg = parts
            assert f"{w}x{h}" == case["board"] and int(t) == workers
            assert cfg == ["8388617", "OFF", "OFF", "absent"]
            continue
        score, move, n, m, ns, ms = map(int, parts[:6])
        values = {k: int(v) for k, v in (x.split(":") for x in parts[6:])}
        rss = values.pop("rss")
        assert hist == histories[len(turns)]
        if hist == case["root"] and case["fixture_score"] is not None:
            assert score == case["fixture_score"], (hist, score, case)
        turns.append(dict(hist=hist, score=score, move=move, solve_nodes=n, move_nodes=m,
                          solve_ns=ns, move_ns=ms, values=values, rss_kib=rss))
    if status == "complete" and len(turns) != len(histories):
        raise ValueError(f"{exe}: incomplete output")
    return dict(status=status, turns=turns, init_ns=int(init_ns) if init_ns else None)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--split", choices=["discovery", "held"], required=True)
    p.add_argument("--arms", nargs="+", required=True)
    p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--modes", nargs="+", default=["root", "best", "children"])
    p.add_argument("--boards", nargs="+")
    p.add_argument("--phases", nargs="+")
    p.add_argument("--profile-budget", type=int, help="override deadline for diagnostic-only runs")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.profile_budget is not None and (args.profile_budget <= 0 or
            any(arm not in ("profile", "candidate-profile") for arm in args.arms)):
        p.error("--profile-budget requires a positive deadline and only profiling arms")
    logs = args.out.parent / (args.out.stem + "-logs")
    logs.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as out:
        for rep in range(args.repeat):
            for case in json.loads((HERE / "cases.json").read_text()):
                wh, phase = case["board"], case["phase"]
                if (case["split"] != args.split or (args.boards and wh not in args.boards)
                        or (args.phases and phase not in args.phases)): continue
                for mode in args.modes:
                    if rep and mode == "root": continue
                    for arm in (args.arms if rep % 2 == 0 else args.arms[::-1]):
                        log = logs / f"{wh}-{phase}-{mode}-{arm}-{rep}.csv"
                        budget = args.profile_budget or {"9x5": 6, "8x5": 5, "7x6": 5, "7x5": 3, "8x4": 3}[wh]
                        data = run(case, arm, mode, args.workers, budget, log)
                        if log.stat().st_size:
                            with gzip.open(str(log)+".gz", "wb") as f: f.write(log.read_bytes())
                        log.unlink()
                        data.update(board=wh, phase=phase, family=case["root"], mode=mode,
                                    arm=arm, workers=args.workers, rep=rep, budget=budget,
                                    odd_height_pairing=False, capped_pairing=False,
                                    horizon_windows="absent", entries=8388617)
                        print(json.dumps(data, separators=(",", ":")), file=out, flush=True)
