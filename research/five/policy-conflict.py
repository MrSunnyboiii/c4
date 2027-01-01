"""Verify that heights, last drop, and both window geometries do not determine a response."""
import csv
import sys
from policy import Game

g = Game(5,4)
out = csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['history','heights','last','own_immediate','enemy_immediate','move_values_01234'])
for s in ('11223','0004112','0101042'):
    a,b = g.replay(s)
    m = list(g.moves(a|b))
    wins = lambda pieces: ''.join(str(x) for x,v in m if g.won(pieces|v)) or '-'
    out.writerow([s,''.join(str(s.count(c)) for c in '01234'),s[-1],wins(a),wins(b),
                  ' '.join(str(-g.exact(b,a|v)) for x,v in m)])
