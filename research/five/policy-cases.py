"""Reproduce the two-row obstruction, an overly conservative decline and lifting bases."""
import csv
import sys
from policy import Game, Reply, parse

out = csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['height','history','pairs','priority','surviving_segments_dx_dy_x_y',
              'first_win_or_none'])
cases = [(4,'00100','12','12034'), (4,'0102','12','12034'), (6,'0102','12','12034')]
cases += [(h,'133','01.24','34201') for h in (5,7,9,11)]
for h,s,p,o in cases:
    g = Game(5,h)
    pol = Reply(g,parse(p),tuple(map(int,o)))
    seg = [':'.join(map(str,g.lines[i][:4])) for i in pol.survivors(*g.replay(s))]
    loss,_ = pol.loss(s)
    out.writerow([h,s,p,o,';'.join(seg) or '-',loss or '-'])
