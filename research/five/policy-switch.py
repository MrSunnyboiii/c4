"""Discover certificates after one adaptive two-drop turn, using only training heights."""
import csv
import sys
from itertools import product
from policy import Game, Reply, matchings, name

orders = ('01234', '43210', '04132', '40132', '12034', '32410', '21403',
          '24103', '14032', '10342', '23104', '34201')


def discover(h):
    g = Game(5, h)
    prefixes = [''.join(map(str,hist)) for n in (2,3) for hist in product(range(5), repeat=n)]
    remaining = {s:g.replay(s) for s in prefixes}
    out = csv.writer(sys.stdout, lineterminator='\n')
    for pair in matchings(range(5)):
        for order in orders:
            p = Reply(g,pair,tuple(map(int,order)))
            for s,(a,b) in list(remaining.items()):
                if not any(True for _ in p.survivors(a,b)):
                    out.writerow((h,s,name(pair),order))
                    del remaining[s]
            p.vulnerable.cache_clear()


if __name__ == '__main__':
    print('height,history,pairs,priority')
    for h in map(int,sys.argv[1:]):
        discover(h)
