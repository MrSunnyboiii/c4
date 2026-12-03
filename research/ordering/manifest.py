"""Freeze family-level inputs. Run before profiling; compare actual boards, not TT keys."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pairing"))
from oracle import Game, digit

SEED = 238107


def create():
    rng = random.Random(SEED)
    rows = []
    for w, h in [(7, 5), (8, 5), (9, 5), (7, 6), (8, 4)]:
        g = Game(w, h)
        used, ancestors = {}, {"discovery": set(), "held": set()}
        def key(hist):
            mirror = "".join(digit(w-1-int(x, 36)) for x in hist)
            return min(g.replay(hist), g.replay(mirror))
        n = w * h
        fingerprint = 64 - (2 * (1 + (n - 7) // 2)).bit_length() - w.bit_length() - 7
        m = 8388617
        k = pow(2**fingerprint, -1, m)
        assert min(m, k, m-k) * 2**fingerprint > 2**((h+1)*w)-1
        for split in ("discovery", "held"):
            for phase in ("opening", "opening2", "midgame", "endgame"):
                fixture = {7: 6, 9: 5}.get(w) == h
                source = "seeded nonwinning walk"
                expected = None
                root = ""
                if fixture:
                    name = dict(opening="opening_L3", opening2="opening_L2",
                                midgame="midgame_L2", endgame="endgame_L1")[phase]
                    idx = 0 if split == "discovery" else 6
                    file = Path(f"tst/data/{w}x{h}/{name}.txt")
                    root, val = file.read_text().splitlines()[idx].split()
                    expected, source = int(val), f"{file}:{idx+1}"
                target = dict(opening=6, opening2=9, midgame=n//2, endgame=n-7)[phase]
                a, b = g.replay(root)
                while len(root) < target and not fixture:
                    opts = [(c, bit) for c, bit in g.moves(a|b) if not g.won(a|bit)]
                    if not opts:
                        root, a, b = "", 0, 0
                        continue
                    c, bit = rng.choice(opts)
                    root, a, b = root+digit(c), b, a|bit
                trace = [root]
                for _ in range(3):
                    if g.won(b): break
                    opts = list(g.moves(a|b))
                    if not opts: break
                    # Frozen, arm-independent replies; take immediate wins if available.
                    wins = [p for p in opts if g.won(a|p[1])]
                    c, bit = rng.choice(wins or opts)
                    trace.append(trace[-1]+digit(c))
                    a, b = b, a|bit
                for hist in trace:
                    ancestors[split].update(key(hist[:i]) for i in range(len(hist)+1))
                    a, b = g.replay(hist)
                    moves = [] if g.won(b) else [digit(c) for c, _ in g.moves(a|b)]
                    for child in [""] + moves:
                        s = hist+child
                        if used.setdefault(key(s), split) != split:
                            raise ValueError(f"family overlap at {s}")
                rows.append(dict(board=f"{w}x{h}", split=split, phase=phase, source=source,
                                 root=root, trace=trace, fixture_score=expected))
        for state, split in used.items():
            if state in ancestors["held" if split == "discovery" else "discovery"]:
                raise ValueError(f"{w}x{h}: an evaluated position is an ancestor in the other split")
    return rows


if __name__ == "__main__":
    print(json.dumps(create(), indent=1))
