"""Print matched results; compare diagnostic trees to production timing node counts."""
from collections import defaultdict
from statistics import median
from bench_run import load

timing = load("timing")
data = defaultdict(list)
scores = {}
for r in timing:
    key = r["h"],r["s"]
    if "cold" in r:
        value = r["cold"]["score"]
        assert value == scores.setdefault(key,value)
    if r["status"] == "ok":
        assert r["warm"]["score"] == value
        data[r["h"],r["suite"],r["s"],r["build"]].append(r)
    else:
        print("unfinished",key,r["build"],r["rep"],list(r))

for h in range(5,9):
    print("root, child scores (side to move)",h,[scores.get((h,s)) for s in "-01234"])

print("Matched complete cases only. Per-suite sum of per-position medians; "
      "brackets=sum of per-position minima/maxima (ms).")
print("h suite n mode nodes cold_ms [min:max] Mn/s warm_ms")
for h,suite in sorted({k[:2] for k in data}):
    modes = sorted({k[-1] for k in data if k[:2] == (h,suite)})
    histories = {k[2] for k in data if k[:2] == (h,suite)}
    matched = [s for s in histories if all(len(data[h,suite,s,m])==3 for m in modes)]
    for m in modes:
        times = [[r["cold"]["ns"]/1e6 for r in data[h,suite,s,m]] for s in matched]
        ns = sum(median(r["cold"]["nodes"] for r in data[h,suite,s,m]) for s in matched)
        warm = sum(median(r["warm"]["ns"] for r in data[h,suite,s,m]) for s in matched)/1e6
        ms = sum(map(median,times))
        if times:
            print(h,suite,len(matched),m,ns,round(ms,3),
                  [round(sum(map(f,times)),3) for f in (min,max)],round(ns/ms/1000,3),round(warm,3))

groups = defaultdict(lambda: [0]*6)
for r in load("profile"):
    if r["status"] != "ok":
        print("profile unfinished",r["h"],r["suite"],r["s"],r["observe"])
        continue
    expected = data[r["h"],r["suite"],r["s"],"base" if r["observe"] else "on"]
    if expected:
        assert r["solve"][0][:2] == [expected[0]["cold"][f] for f in ("score","nodes")]
    v = groups[r["h"],r["suite"],r["observe"]]
    v[0] += 1
    for alpha,beta,visits,certs,cuts in r["windows"]:
        assert beta == alpha+1
        assert cuts == (certs if alpha >= 0 and not r["observe"] else 0)
        for i,k in enumerate([visits,certs,visits*(alpha>=0),certs*(alpha>=0),cuts],1):
            v[i] += k
print("h suite observe n arrivals certificates eligible eligible_certificates cuts")
for k,v in sorted(groups.items()):
    print(*k,*v)
