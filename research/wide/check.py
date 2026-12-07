"""Whole-position reference, fixed-policy game tree and strong-score checks."""
from collections import Counter
from functools import cache
from pathlib import Path
import json
from itertools import product
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "four"))
from policy import Game, policy


def plan(g, even):
    c = (g.w-2)//2
    return ((c, c+1) if even else (),
            (0, g.w-1, *range(1, g.w-1)) if g.h % 2 and even else tuple(range(g.w)))


def probe(g, build, mode, histories):
    run = subprocess.run([f"out/wide/{g.w}-{g.h}-{build}", mode], check=True, capture_output=True,
                         input="".join((s or "-")+"\n" for s in histories), text=True, timeout=120)
    rows = run.stdout.splitlines()
    assert len(rows) == len(histories)
    return rows


def simulator(g):
    # A maximizes over all legal attacking drops; B has exactly one prescribed reply.
    @cache
    def attack(a, b):
        used = a | b
        moves = dict(g.moves(used))
        pair, order = plan(g, (g.n-used.bit_count()) % 2 == 0)
        for x, bit in moves.items():
            aa = a | bit
            if g.won(aa):
                return str(x)
            replies = dict(g.moves(aa | b))
            if not replies:
                continue
            if x in pair and all(not used & g.cell(t, 0) for t in pair):
                y = next(t for t in pair if t != x)
            else:
                y = x if x in replies else next(t for t in order if t in replies)
            bb = b | replies[y]
            if not g.won(bb):
                suffix = attack(aa, bb)
                if suffix is not None:
                    return str(x)+str(y)+suffix
        return None
    return attack


def shadow_only(g, a, b):
    # No future A vertical four can use two consecutive *new* stones
    # except the two base cells in a crossed column; that run stops at two.
    used = a | b
    if any(g.won(a | bit) for _,bit in g.moves(used)):
        return False
    pair, _ = plan(g, (g.n-used.bit_count()) % 2 == 0)
    shadow = g.full & ~a
    if all(not used & g.cell(x,0) for x in pair):
        for x in pair:
            shadow &= ~g.cell(x,0)
    return all(not dx or b & m or (shadow << g.w) & m == m for dx,_,_,_,m in g.lines)


def subtree(g):
    if g.w == 7:
        return g.sample(825914, 120, g.n-9)
    return g.enumerate({(4,5): "0011230011", (5,4): "04132041", (5,5): "041320414230"}[g.w,g.h])


def check(g):
    rows = list(subtree(g))
    histories = [s for s, _, _ in rows]
    base, on = (probe(g, mode, "verify", histories) for mode in ("base", "on"))
    local = probe(g, "on", "local", histories)
    old = probe(g, "base", "bounds", histories)
    ctrl = probe(g, "four", "reply", histories) if g.w == 4 else None
    ref = {e: policy(g, *plan(g, e)) for e in (False, True)}
    attack = simulator(g)
    count = Counter()
    for i, (s, a, b) in enumerate(rows):
        v = g.exact(a, b)
        count["states"] += 1
        count["W" if v > 0 else "L" if v < 0 else "D"] += 1
        terminal = g.won(b) or (a | b) == g.full
        for result in (base[i], on[i]):
            hist, _, value, move = result.split(",")
            assert hist == (s or "-") and int(value) == v, (s, v, result)
            if terminal:
                assert int(move) == -1
            else:
                bit = dict(g.moves(a | b))[int(move)]
                assert -g.exact(b, a | bit) == v, (s, result)
        if ctrl:
            assert ctrl[i] == local[i]
        if terminal:
            assert local[i] == "NA"
            continue
        count["live"] += 1
        exact_policy = attack(a, b) is None
        scalar = ref[(g.n-len(s)) % 2 == 0](a, b)
        bound = local[i] == "1"
        cheap = shadow_only(g,a,b)
        assert not cheap or exact_policy
        assert not scalar or exact_policy
        assert not exact_policy or v <= 0
        assert not bound or scalar
        assert g.w > 5 or bound == scalar
        count["literal_nonloss"] += exact_policy
        count["ref"] += scalar
        count["local"] += bound
        count["new"] += bound and int(old[i].split(",")[1]) > 0
        count["shadow_new"] += cheap and int(old[i].split(",")[1]) > 0
        count["different_optimum"] += on[i] != base[i]
    print(json.dumps({"shape": [g.w,g.h], **count, "oracle_states": g.exact.cache_info().currsize}))


def counterexample(g):
    # Freeze the REAL initial policy, but pretend the omitted column is full.
    masks = [policy(g, *plan(g, e), danger_only=True) for e in (False, True)]
    safe = [policy(g, *plan(g, e)) for e in (False, True)]
    windows = [max(0, min(x-3 if not dx else x, g.w-4)) for dx, _, x, _, _ in g.lines]
    attack = simulator(g)

    def naive(a, b, e):
        heights = tuple(sum(bool((a|b) & g.cell(c,r)) for r in range(g.h)) for c in range(g.w))
        pair, _ = plan(g,e)
        projected = [masks[e](tuple(v if s <= c < s+4 else g.h for c,v in enumerate(heights)))
                     for s in range(g.w-3)]
        for i,(dx,dy,x,y,m) in enumerate(g.lines):
            if m & b or not projected[windows[i]] >> i & 1:
                continue
            if dx and all((r := y+j*dy) > 0 and
                          (b & g.cell(x+j,r-1) or (r > 1 or x+j not in pair or
                           any(heights[c] for c in pair)) and not (a|b) & g.cell(x+j,r-1))
                          for j in range(4)):
                continue
            return False
        return True

    layer = {(0,0): ""}
    for ply in range(9):
        e = (g.n-ply) % 2 == 0
        candidates = [(s,a,b) for (a,b),s in layer.items() if naive(a,b,e) and not safe[e](a,b)]
        scores = probe(g,"base","verify",[s for s,_,_ in candidates])
        for (s,a,b), row in zip(candidates,scores):
            v = int(row.split(",")[2])
            if v > 0:
                assert g.exact(a,b) == v
                print(json.dumps(dict(shape=[g.w,g.h], history=s, ply=ply, score=v,
                                      attack=attack(a,b), layer=len(layer))))
                return
        nxt = {}
        for (a,b),s in layer.items():
            for c, bit in g.moves(a|b):
                if not g.won(a|bit):
                    nxt.setdefault((b,a|bit),s+str(c))
        layer = nxt
    raise RuntimeError("no counterexample through ply 8")


def endpoints(g):
    masks = [policy(g, *plan(g,e), danger_only=True) for e in (False,True)]
    def heights():
        return product(range(g.h+1), repeat=g.w)
    lines = subprocess.run([f"out/wide/{g.w}-{g.h}-endpoints"], check=True, capture_output=True,
                           text=True, input="".join("".join(map(str,u))+"\n" for u in heights()))
    strict = extra = count = 0
    witness = None
    for text,u in zip(lines.stdout.splitlines(), heights(), strict=True):
        ply = sum(u)
        full = masks[(g.n-ply)%2 == 0](u)
        local = int(text)
        assert full & ~local == 0 and (g.w > 5 or full == local), (u,full,local)
        diff = full ^ local
        count += 1
        if diff:
            strict += 1
            extra += diff.bit_count()
            w = (ply, u, g.lines[(diff & -diff).bit_length()-1][:4])
            witness = min(witness or w,w)
    print(json.dumps(dict(shape=[g.w,g.h],heights=count,segments=len(g.lines),strict=strict,
                          extra_endpoints=extra,witness=witness)))


if __name__ == "__main__":
    g = Game(int(sys.argv[2]),int(sys.argv[3]))
    {"check": check, "counterexample": counterexample, "endpoints": endpoints}[sys.argv[1]](g)
