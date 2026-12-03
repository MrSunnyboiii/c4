"""Independent finite game trees. No pruning, TT bounds, reflection or bit shifts for lines."""

import argparse
from functools import cache
import random
import subprocess


def digit(c):
    return "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[c]


class Game:
    def __init__(self, w, h):
        self.w, self.h, self.n = w, h, w * h
        self.full = (1 << self.n) - 1
        self.lines = []
        for dx, dy in [(0, 1), (1, 0), (1, 1), (1, -1)]:
            for x in range(w):
                for y in range(h):
                    if 0 <= x + 3 * dx < w and 0 <= y + 3 * dy < h:
                        mask = sum(self.cell(x + i * dx, y + i * dy) for i in range(4))
                        self.lines.append((dx, dy, x, y, mask))

    def cell(self, x, y):
        return 1 << (y * self.w + x)

    @cache
    def won(self, b):
        return any(b & m == m for *_, m in self.lines)

    def moves(self, used):
        for x in range(self.w):
            for y in range(self.h):
                bit = self.cell(x, y)
                if not used & bit:
                    yield x, bit
                    break

    @cache
    def exact(self, a, b):
        used = a | b
        if self.won(b):
            return -(1 + (self.n - used.bit_count()) // 2)
        if used == self.full:
            return 0
        return max(-self.exact(b, a | bit) for _, bit in self.moves(used))

    def certificate(self, a, b, race_check=True, singletons=""):
        # Scalar construction, including explicit comparison of each pair of lines.
        used = a | b
        secured = b
        free = 0
        for x, bit in self.moves(used):
            y0 = (bit.bit_length() - 1) // self.w
            if (self.h - y0) % 2:
                free |= bit
            for y in range(self.h - 1, y0, -2):
                secured |= self.cell(x, y)
        wins = [line for line in self.lines if line[-1] & secured == line[-1]]
        if race_check:
            unmatched = []
            for dx, dy, x, y, m in self.lines:
                if secured & m:
                    continue
                if not dx or not any((ex, ey, col) == (dx, dy, x) and row < y
                                     for ex, ey, col, row, _ in wins):
                    if not singletons or not dx:
                        return 1 + (self.n - 7) // 2
                    unmatched.append(({0: 0, -1: 1, 1: 2}[dy], x, y, m))
            pairs = []
            for _, _, _, line in sorted(unmatched):
                if any(line & pair == pair for pair in pairs):
                    continue
                cells = [bit for _, bit in self.moves(used) if line & free & bit]
                if len(cells) < (1 if singletons == "one" else 2):
                    return 1 + (self.n - 7) // 2
                pair = sum(cells[:2])
                pairs.append(pair)
                if singletons == "matching":
                    free &= ~pair
        if not wins:
            return 0
        # Match the production bound: lowest winning horizontal, otherwise the
        # highest missing member of ANY diagonal win (a conservative deadline).
        horizontal = [y for dx, dy, _, y, _ in wins if dx and not dy]
        if horizontal:
            top = min(horizontal)
        else:
            missing = 0
            for dx, dy, _, _, m in wins:
                if dx and dy:
                    missing |= m & ~b
            # A vertical four would contain an already played three and a
            # playable upper, which the certificate never reserves.
            assert missing
            top = (missing.bit_length() - 1) // self.w
        return -(1 + (self.h - 1 - top) // 2)

    def replay(self, history):
        a = b = 0
        for c in history:
            bit = dict(self.moves(a | b))[int(c, 36)]
            a, b = b, a | bit
        return a, b

    def capped(self, a, b, shortcut=""):
        """Scalar capped board, in the same column-then-row plan priority."""
        used = a | b
        decline = 1 + (self.n - 7) // 2
        heights = [self.h] * self.w
        cut = None
        for x, bit in self.moves(used):
            bottom = (bit.bit_length() - 1) // self.w
            for y in range(bottom + (shortcut != "playable"), self.h - 1):
                if (self.h - 1 - y) % 2 and self.won(b | self.cell(x, y)):
                    cut = x, y
                    break
            if cut:
                break
        if cut is None:
            return decline
        x, y = cut
        heights[x] = y + 1
        excluded = sum(self.cell(x, r) for r in range(y + 1, self.h))
        reserved = b
        for col, bit in self.moves(used):
            bottom = (bit.bit_length() - 1) // self.w
            for r in range(heights[col] - 1, bottom, -2):
                reserved |= self.cell(col, r)
        if shortcut == "playable":
            reserved |= self.cell(x, y)
        wins = [l for l in self.lines if l[-1] & reserved == l[-1]]
        for dx, dy, col, row, line in self.lines:
            if line & (reserved | excluded):
                continue
            if shortcut == "ignore-support" and line & self.cell(x, y - 1):
                continue
            if not dx or not any((ex, ey, c) == (dx, dy, col) and r < row
                                 for ex, ey, c, r, _ in wins):
                return decline
        return -(1 + excluded.bit_count() // 2)

    def enumerate(self, history):
        seen = set()
        stack = [(history, *self.replay(history))]
        while stack:
            hist, a, b = stack.pop()
            if (a, b) in seen:
                continue
            seen.add((a, b))
            yield hist, a, b
            if not self.won(b) and a | b != self.full:
                for x, bit in reversed(list(self.moves(a | b))):
                    stack.append((hist + digit(x), b, a | bit))

    def sample(self, seed, count, min_ply):
        rng = random.Random(seed)
        seen = set()
        while len(seen) < count:
            target = rng.randint(min_ply, self.n)
            a = b = 0
            hist = ""
            for ply in range(target):
                moves = [(x, bit) for x, bit in self.moves(a | b)
                         if ply + 1 == target or not self.won(a | bit)]
                if not moves:
                    break
                x, bit = rng.choice(moves)
                hist += digit(x)
                a, b = b, a | bit
            if len(hist) != target:
                continue
            for s in (hist, "".join(digit(self.w - 1 - int(c, 36)) for c in hist)):
                a, b = self.replay(s)
                if (a, b) not in seen:
                    seen.add((a, b))
                    yield s, a, b
                    if len(seen) == count:
                        return


def discover(g, states):
    tests = ["paired reply", "ignore tempo", "ignore race", "latent stack"]
    hits = dict.fromkeys(tests, 0)
    failures = {}

    def test(name, predicted, actual):
        hits[name] += 1
        if actual > predicted:
            item = (len(hist), hist, predicted, actual)
            if name not in failures or item < failures[name]:
                failures[name] = item

    total = 0
    for hist, a, b in states:
        total += 1
        used = a | b
        if g.won(b) or used == g.full:
            continue
        value = g.exact(a, b)
        bound = g.certificate(a, b)
        if (g.n - len(hist)) % 2 == 0:
            if bound <= 0:
                test(tests[0], bound, value)
            naive = g.certificate(a, b, False)
            if naive < 0:
                test(tests[2], naive, value)
        elif bound <= 0:
            test(tests[1], bound, value)
        if any(g.won(a | bit) or g.won(b | bit) for _, bit in g.moves(used)):
            continue
        holes = [bit for i in range(g.n) if not used & (bit := 1 << i) and g.won(a | bit)]
        if any(bit << g.w in holes for bit in holes):
            test(tests[3], -1, -value)
    print("unique states:", total, "applications:", hits,
          "smallest violations (ply, history, upper, actual; latent stack uses -V):", failures)


def run_probe(exe, mode, histories):
    p = subprocess.run([exe, mode], input="\n".join(h or "-" for h in histories) + "\n",
                       text=True, capture_output=True, check=True, timeout=180)
    return [s.split(",") for s in p.stdout.splitlines()]


def discover_cap(g, states):
    seen = hits = 0
    smallest = {}
    witness = {}
    for hist, a, b in states:
        seen += 1
        if (g.n - len(hist)) % 2 == 0 or g.won(b) or (a | b) == g.full:
            continue
        value = g.exact(a, b)
        bound = g.capped(a, b)
        assert value <= bound, (hist, value, bound)
        if bound < 0:
            hits += 1
            item = (len(hist), hist, bound, value)
            witness[bound] = min(witness.get(bound, item), item)
            if value < bound:
                smallest["exact"] = min(smallest.get("exact", item), item)
        for shortcut in ("playable", "ignore-support"):
            prediction = g.capped(a, b, shortcut)
            if prediction < value:
                item = (len(hist), hist, prediction, value)
                smallest[shortcut] = min(smallest.get(shortcut, item), item)
                if not any(g.won(a | bit) for _, bit in g.moves(a | b)):
                    k = shortcut + "-no-immediate"
                    smallest[k] = min(smallest.get(k, item), item)
    print("states", seen, "caps", hits, "witnesses", witness, "counterexamples", smallest)


def discover_singletons(g, states):
    seen = successes = 0
    examples, violations = {}, {}
    for history, a, b in states:
        seen += 1
        if g.won(b) or (a | b) == g.full or (g.n - len(history)) % 2:
            continue
        if g.certificate(a, b) <= 0:
            continue
        value = g.exact(a, b)
        bound = g.certificate(a, b, singletons="matching")
        assert value <= bound, (history, value, bound)
        if bound <= 0:
            successes += 1
            case = (len(history), history, value)
            examples[bound] = min(case, examples.get(bound, case))
        for variant in ["per-line", "one"]:
            bad = g.certificate(a, b, singletons=variant)
            if value > bad:
                case = (len(history), history, bad, value)
                violations[variant] = min(case, violations.get(variant, case))
    print("states", seen, "new certificates", successes, "examples", examples, "violations", violations)


def validate(g, states, candidate, baseline, independent, capped=False, singletons=False):
    rows = list(states)
    histories = [h for h, _, _ in rows]
    same = run_probe(baseline, "verify", histories)
    got = run_probe(candidate, "verify", histories)
    bounds = run_probe(candidate, "bounds", histories)
    assert len(rows) == len(same) == len(got) == len(bounds)
    outcomes = [0, 0, 0]
    hits = cap_hits = 0
    alternatives = []
    for (h, a, b), base, result, raw in zip(rows, same, got, bounds):
        assert base[:3] == result[:3] and result[0] == raw[0] == (h or "-"), (h, base, result)
        value = int(result[2])
        if result[3] != base[3]:
            alternatives.append((h + digit(int(result[3])), -value))
        outcomes[(value > 0) - (value < 0) + 1] += 1
        if independent:
            assert g.exact(a, b) == value, (h, value)
            for r in (base, result):
                if g.won(b) or a | b == g.full:
                    assert int(r[3]) == -1
                else:
                    bit = dict(g.moves(a | b))[int(r[3])]
                    assert -g.exact(b, a | bit) == value, (h, r)
        odd = (g.n - len(h)) % 2 != 0
        eligible = not g.won(b) and (a | b) != g.full and (not odd or capped)
        assert (raw[1] != "NA") == eligible, (h, raw)
        if eligible:
            bound = int(raw[1])
            predicted = g.capped(a, b) if odd else g.certificate(a, b, singletons="matching" if singletons else "")
            assert predicted == bound and value <= bound, (h, bound, predicted, value)
            hits += bound <= 0
            cap_hits += odd and bound <= 0
    if alternatives:
        children = run_probe(baseline, "verify", [s for s, _ in alternatives])
        assert len(children) == len(alternatives)
        assert all((r[0], int(r[2])) == pair for r, pair in zip(children, alternatives))
    print(f"{len(rows)} positions, L/D/W {outcomes}, {hits} nontrivial bounds ({cap_hits} capped), "
          f"{len(alternatives)} alternative moves checked against baseline")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["discover", "discover-cap", "discover-singletons", "validate", "emit"])
    p.add_argument("width", type=int)
    p.add_argument("height", type=int)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--prefix", help="all legal continuations; '' for the entire game")
    group.add_argument("--sample", type=int, help="unique sample size, including reflections")
    p.add_argument("--seed", type=int, default=20261130)
    p.add_argument("--min-ply", type=int, default=0)
    p.add_argument("--candidate")
    p.add_argument("--baseline")
    p.add_argument("--independent", action="store_true")
    p.add_argument("--capped", action="store_true")
    p.add_argument("--singletons", action="store_true")
    args = p.parse_args()
    game = Game(args.width, args.height)
    states = (game.enumerate(args.prefix) if args.prefix is not None
              else game.sample(args.seed, args.sample, args.min_ply))
    if args.action == "emit":
        for history, _, _ in states:
            print(history or "-")
    elif args.action == "discover":
        discover(game, states)
    elif args.action == "discover-cap":
        discover_cap(game, states)
    elif args.action == "discover-singletons":
        discover_singletons(game, states)
    else:
        validate(game, states, args.candidate, args.baseline, args.independent, args.capped, args.singletons)
