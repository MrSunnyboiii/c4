"""Independent score, move-value and certificate checks; histories are zero-based."""
import argparse
from collections import Counter
import json
import subprocess
from policy import Game, selected


def universe(g):
    if g.h <= 6:
        return g.enumerate({4: "", 5: "001123", 6: "001123001123"}[g.h])
    return g.sample(47381 + g.h, 128, g.n - 9)


def probe(h, mode, command, histories):
    result = subprocess.run([f"out/four/{h}-{mode}", command], check=True, capture_output=True,
                            input="".join((s or "-") + "\n" for s in histories), text=True)
    rows = result.stdout.splitlines()
    assert len(rows) == len(histories)
    return rows


def check(h):
    g = Game(4, h)
    safe = selected(g)
    rows = list(universe(g))
    count = Counter()
    witness = {}
    for i in range(0, len(rows), 4096):
        batch = rows[i:i+4096]
        histories = [s for s, _, _ in batch]
        base, on = (probe(h, mode, "verify", histories) for mode in ("base", "on"))
        raw = probe(h, "on", "reply", histories)
        old = probe(h, "base", "bounds", histories)
        for (s, a, b), r0, r1, new, prev in zip(batch, base, on, raw, old):
            v = g.exact(a, b)
            count["states"] += 1
            count["loss" if v < 0 else "win" if v > 0 else "draw"] += 1
            terminal = g.won(b) or (a | b) == g.full
            moves = {} if terminal else {c: -g.exact(b, a | bit) for c, bit in g.moves(a | b)}
            for line in (r0, r1):
                history, _, score, c = line.split(",")
                assert history == (s or "-") and int(score) == v
                assert (int(c) == -1 if terminal else moves[int(c)] == v), (h, s, line)
            if terminal:
                count["terminal"] += 1
                continue
            if sum(value == v for value in moves.values()) > 1:
                count["tied_optimum"] += 1
            if r0 != r1:
                count["different_optimal_move"] += 1
            if any(g.won(a | bit) for _, bit in g.moves(a | b)):
                count["immediate_win"] += 1
            elif v == -(1 + (g.n - len(s) - 2) // 2):
                count["loss_in_two"] += 1
            assert bool(int(new)) == safe(a, b), (h, s, new, safe(a, b))
            if int(new):
                assert v <= 0, (h, s, v)
                count["certified"] += 1
                if int(prev.split(",")[1]) > 0:
                    count["newly_certified"] += 1
                    if "new" not in witness or (len(s), s) < (len(witness["new"]), witness["new"]):
                        witness["new"] = s
    print(json.dumps(dict(height=h, counts=count, witnesses=witness,
                          minimax_states=g.exact.cache_info().currsize)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("height", type=int)
    check(p.parse_args().height)
