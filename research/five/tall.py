"""Cold empty-only attempts at the larger published draws; timeout is not a score."""
import csv
import subprocess
import sys
import time

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["height", "budget_s", "status", "value", "nodes", "solve_ns", "process_s"])
for h in (map(int, sys.argv[1:]) if sys.argv[1:] else range(9, 14)):
    start = time.monotonic()
    try:
        run = subprocess.run([f"out/wide/5-{h}-base", "cold"], input="-\n", text=True,
                             capture_output=True, check=True, timeout=30)
        value, nodes, ns = map(int, run.stdout.strip().split(","))
        row = ["finished", value, nodes, ns]
    except subprocess.TimeoutExpired:
        row = ["timeout", "", "", ""]
    writer.writerow([h, 30, *row, round(time.monotonic()-start, 3)])
    sys.stdout.flush()
