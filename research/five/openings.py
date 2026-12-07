"""Cold full-range search, one process per history (not a heatmap with a hot TT)."""
import csv
import subprocess
import sys
import time

h, binary, budget, *histories = sys.argv[1:]
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["height","history","budget_s","status","child_to_move","nodes","solve_ns","process_s"])
for s in histories or ["-", *"01234"]:
    start = time.monotonic()
    try:
        run = subprocess.run([binary, "cold"], input=s+"\n", text=True, capture_output=True,
                             check=True, timeout=float(budget))
        value, nodes, ns = map(int, run.stdout.strip().split(","))
        row = ["finished", value, nodes, ns]
    except subprocess.TimeoutExpired:
        row = ["timeout", "", "", ""]
    writer.writerow([h,s,budget,*row,round(time.monotonic()-start,3)])
    sys.stdout.flush()
