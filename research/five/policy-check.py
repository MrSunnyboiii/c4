"""Replay counterexamples and compare first-win searches against the scalar certificate."""
import argparse
import csv
import gzip
import subprocess
import sys
from pathlib import Path
from policy import Game, Reply, parse

here = Path(__file__).resolve().parent


def play_training():
    with (here/'policy-discovery.csv').open() as f:
        rows = (f"{r['height']} {s} {r['pairs']} {r['priority']}\n"
                for r in csv.DictReader(f) for s in ('-','0','1','2'))
        subprocess.run(['out/five/policy-play'],input=''.join(rows),text=True,check=True)


def verify(g, hist, suffix, pol):
    a, b = g.replay(hist)
    u = tuple(hist.count(str(c)) for c in range(5))
    for i in range(0,len(suffix),2):
        x = int(suffix[i])
        assert u[x] < g.h
        a |= g.cell(x,u[x])
        if i+1 == len(suffix):
            assert g.won(a)
            return
        assert not g.won(a)
        y,v = pol.turn(u,x)
        assert y == int(suffix[i+1])
        b |= g.cell(y,v[y]-1)
        assert not g.won(b)
        u = v
    raise AssertionError('missing final A drop')


def check_training():
    g = {str(h):Game(5,h) for h in (4,5,6)}
    with (here/'policy-discovery.csv').open() as f:
        counts = {(r['height'],r['pairs'],r['priority']):r for r in csv.DictReader(f)}
    n = 0
    with gzip.open(here/'policy-play.csv.gz','rt') as f:
        for h,s,p,o,loss,_ in csv.reader(f):
            hist = s.strip('-')
            assert (loss=='-') == (counts[h,p,o][hist or 'root']=='0')
            if loss!='-':
                assert loss.startswith(hist)
                verify(g[h],hist,loss[len(hist):],Reply(g[h],parse(p),tuple(map(int,o))))
            n+=1
    assert n == 3*3120*4
    print(f'{n} first-win outcomes checked',file=sys.stderr)


def holdout():
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['height','history','pairs','priority','surviving_lines','first_win','visits'])
    with (here/'policy-frozen.csv').open() as f:
        frozen = list(csv.DictReader(f))
    for h in (7,8):
        g = Game(5,h)
        for r in frozen:
            if r['parity'] not in ('both','odd' if h%2 else 'even'):
                continue
            hist,p,o = (r[c] for c in ('history','pairs','priority'))
            pol = Reply(g,parse(p),tuple(map(int,o)))
            s = hist.strip('-')
            count = len(list(pol.survivors(*g.replay(s))))
            row = subprocess.check_output(['out/five/policy-play'],text=True,
                                          input=f'{h} {hist} {p} {o}\n').strip().split(',')
            assert (row[4]=='-') == (count==0)
            if row[4]!='-':
                verify(g,s,row[4][len(s):],pol)
            out.writerow([h,hist,p,o,count,*row[4:]])
            pol.vulnerable.cache_clear()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    actions = {'check':check_training,'play':play_training,'holdout':holdout}
    p.add_argument('action',choices=actions)
    actions[p.parse_args().action]()
