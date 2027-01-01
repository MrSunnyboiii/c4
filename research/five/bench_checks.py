"""Untimed checks. Run after building the probes and generating bench_timing.jsonl."""
import json
import subprocess
from bench_run import BIN, HERE, load, mirror


def checks():
    rows = load("timing")
    for h in range(5,9):
        for mode in ("base","on"):
            roots = [r for r in rows if r["h"] == h and r["build"] == mode and r["suite"] == "empty"]
            ok = next(r for r in roots if r["status"] == "ok")
            for action,history,expected in [("cancel","-",ok["cold"]["score"]),
                                            ("verify","0101010",-(1+(5*h-7)//2))]:
                result = subprocess.run([BIN/f"{h}-{mode}",action],input=history+"\n",text=True,
                                        capture_output=True,check=True,timeout=10)
                out = result.stdout.strip().split(",")
                if action == "cancel":
                    assert out == [history,"resumed",str(expected)]
                else:
                    assert out == [history,"move",str(expected),"-1"]
                yield dict(h=h,build=mode,action=action,s=history,out=out)

    # Confirm all openings against the other build even where the short
    # timing budget expired. No retry loop, no substitution into timings.
    for c in "01234":
        seen = set()
        for mode in ("base","on"):
            r = subprocess.run([BIN/f"8-{mode}","verify"],input=c+"\n",text=True,
                               capture_output=True,timeout=10,check=True)
            _,tag,score,best = r.stdout.strip().split(",")
            assert tag == "move" and 0 <= int(best) < 5
            seen.add(score)
            # Child score and mirror, base solver, TT cleared before each solve.
            v = subprocess.run([BIN/"8-base","cold"],input=mirror(c+best)+"\n",text=True,
                               capture_output=True,timeout=10,check=True)
            child = int(v.stdout.split(",")[0])
            assert child == -int(score)
            yield dict(h=8,build=mode,action="opening-confirm",s=c,score=int(score),
                       best=int(best),reflected_child=child)
        assert len(seen) == 1


if __name__ == "__main__":
    with (HERE/"bench_checks.jsonl").open("w") as f:
        for rec in checks():
            print(json.dumps(rec,separators=(",",":")),file=f,flush=True)
