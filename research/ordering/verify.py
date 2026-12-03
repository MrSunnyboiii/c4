"""Generate separate full-range scalar/vector references; validate timing output outside search."""
import argparse
import json
import subprocess
from pathlib import Path

from manifest import Game

HERE = Path(__file__).resolve().parent


def batch(board, arm, mode, histories):
    p = subprocess.run([f"out/order-{board}-1-{arm}/probe", mode], check=True, text=True,
                       input="\n".join(histories), stdout=subprocess.PIPE, timeout=360)
    lines = p.stdout.splitlines()[1:]
    assert len(lines) == len(histories)
    for history, line in zip(histories, lines):
        h, score, move, *parts = line.split()
        assert h == history
        yield dict(score=int(score), move=int(move), values={
            c: int(v) for c, v in (x.split(":") for x in parts[4:-1])})


def check(g, history, turn, ref, mode):
    a, b = g.replay(history if history != "-" else "")
    legal = {} if g.won(b) else {str(c): bit for c, bit in g.moves(a|b)}
    assert turn["score"] == ref["score"], (history, turn, ref)
    assert legal.keys() == ref["values"].keys()
    if legal:
        assert max(ref["values"].values()) == ref["score"]
    if mode == "children":
        assert turn["values"] == ref["values"], (history, turn, ref)
    if mode == "best":
        if legal:
            assert ref["values"][str(turn["move"])] == ref["score"], (history, turn, ref)
        else:
            assert turn["move"] == -1


def references():
    result = {}
    for case in json.loads((HERE / "cases.json").read_text()):
        board = case["board"]
        g = Game(*map(int, board.split("x")))
        histories = case["trace"]
        dest = result.setdefault(board, {})
        for hist, ref in zip(histories, batch(board, "base", "children", histories)):
            ref.pop("move")
            check(g, hist, ref, ref, "children")
            if hist == case["root"] and case["fixture_score"] is not None:
                assert ref["score"] == case["fixture_score"]
            if g.n - len(hist) <= 8:
                verify_oracle(g, hist, ref)
            dest[hist] = ref
    print(json.dumps(result, indent=1))


def verify_oracle(g, hist, turn):
    a, b = g.replay("" if hist == "-" else hist)
    values = {} if g.won(b) else {str(c): -g.exact(b, a|bit) for c, bit in g.moves(a|b)}
    check(g, hist, turn, dict(score=g.exact(a, b), values=values), "children")


def oracle(board, arms):
    g = Game(*map(int, board.split("x")))
    histories = ([h or "-" for h, _, _ in g.enumerate("")] if board == "4x4" else
                 [h for h, _, _ in g.sample(238108, 256, g.n-8)])
    for arm in arms:
        for hist, vec, best in zip(histories, batch(board, arm, "children", histories),
                                   batch(board, arm, "best", histories)):
            verify_oracle(g, hist, vec)
            check(g, hist, best, vec, "best")
    print(f"{board}: {len(histories)} states, {', '.join(arms)} scores, all columns and moves OK")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["references", "results", "oracle"])
    p.add_argument("inputs", nargs="*")
    p.add_argument("--board")
    args = p.parse_args()
    if args.action == "references":
        references()
    elif args.action == "oracle":
        oracle(args.board, args.inputs)
    else:
        refs = json.loads((HERE / "reference.json").read_text())
        count = 0
        for name in args.inputs:
            for r in map(json.loads, Path(name).read_text().splitlines()):
                g = Game(*map(int, r["board"].split("x")))
                for t in r["turns"]:
                    check(g, t["hist"], t, refs[r["board"]][t["hist"]], r["mode"])
                    count += 1
        print(f"Verified {count} completed turns")
