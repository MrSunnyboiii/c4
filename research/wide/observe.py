"""Evaluate the literal reference and/or cheaper support proof off the baseline tree."""
from collections import Counter
from functools import lru_cache
import csv
import os
import subprocess
import sys
from bench import cases
from check import Game, simulator, shadow_only

out = csv.writer(sys.stdout,lineterminator="\n")
out.writerow("w h history ply attempts local shadow_only literal".split())
for w,h in ((5,4),(5,5),(7,5)):
    g = Game(w,h)
    attack = simulator(g)
    @lru_cache(65536)
    def cheap(a,b):
        return shadow_only(g,a,b)
    for suite,s in cases(g):
        if suite != "play":
            continue
        result = subprocess.run([f"out/wide/{w}-{h}-profile","cold"],input=s+"\n",text=True,
                                env=dict(os.environ,C4_OBSERVE_ONLY="1",C4_REPLY_TRACE="1"),
                                check=True,capture_output=True,timeout=30)
        counts = Counter()
        for r in result.stderr.splitlines():
            a,b,local = map(int,r.split(","))
            ply = (a|b).bit_count()
            counts[ply,"tries"] += 1
            counts[ply,"local"] += local
            counts[ply,"cheap"] += cheap(a,b)
            if w == 5:
                literal = attack(a,b) is None
                assert not (local or cheap(a,b)) or literal
                counts[ply,"literal"] += literal
        for p,tries,cuts in (map(int,l.split(",")) for l in result.stdout.splitlines()[1:]):
            assert (tries,cuts) == (counts[p,"tries"],counts[p,"local"])
            out.writerow([w,h,s,p,tries,cuts,counts[p,"cheap"],counts[p,"literal"] if w == 5 else ""])
