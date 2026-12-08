"""Extension of Case E (DMB Group 3): a model under uncertainty.

Base model: the monthly roster meets the minimum coverage on paper (deterministic).
Extension: sickness is random. Every scheduled shift is lost with probability `absence`; each gap is filled by calling
in a colleague who is off and may legally work the shift, at most `max calls` times per nurse per month
(exact_roster.sickness_test_callin). Decision table for management: buffer level x call-in rule x absence rate ->
share of shift-days that still fall below the minimum coverage.

For every buffer level the FULL chain is rebuilt (hiring model -> C++ steps 0-6), then the roster is simulated.
Usage (from the repository root, after building build/roster):
  python3 scripts/extension_grid.py                  (15%, 20%, 25%)
  python3 scripts/extension_grid.py 0.10 0.30 0.25   (other levels are added to the same file; end with 0.25)
Results in data/output/analysis/extension_grid.csv. The base buffer (25%) runs last, so data/output holds the
advised roster again. Takes about 15 minutes.
"""
import csv
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import exact_roster as er  # noqa: E402

RUN_DEPTS = __import__("os").environ.get("DMB_DEPTS", "ABCD")   # e.g. DMB_DEPTS=BCD to rerun only changed departments

OUT = Path("data/output/analysis/extension_grid.csv")
BUFFERS = [0.15, 0.20, 0.25]          # base last
CALLS = [0, 1, 2, 3]                  # 0 = no call-in arrangement
ABSENCE = [0.0857, 0.12]              # Securex 2024; flu wave
RUNS = int(__import__('os').environ.get('GRID_RUNS', 100))


def plan(args):
    return er.write_hire_plan(args[0], buffer=args[1], time_limit=240)


def main(buffers):
    rows = []
    for b in buffers:
        with ProcessPoolExecutor(4) as ex:
            plans = list(ex.map(plan, [(d, b) for d in RUN_DEPTS]))
        for d, pl in zip(RUN_DEPTS, plans):
            for args in (["assign", "4", "plan"], [], ["improve", "1"]):
                subprocess.run(["./build/roster", d, *args], capture_output=True, check=True)
            st, _, _ = er.load(d)
            r = er.read_roster(f"data/output/step6_improved_roster/Monthly_Roster_dpt_{d}.txt", st)
            cost = er.personnel_cost(d, r, st)
            for a in ABSENCE:
                for mc in CALLS:
                    if mc == 0:
                        k = er.sickness_test(d, r, st, absence=a, runs=RUNS)
                        below, calls = k["shift-days below minimum (%)"], 0.0
                    else:
                        k = er.sickness_test_callin(d, r, st, absence=a, runs=RUNS, max_calls=mc)
                        below, calls = k["shift-days below minimum after call-in (%)"], k["call-ins per month"]
                    rows.append({"buffer": b, "dept": d, "absence": a, "max calls": mc, "below minimum (%)": below,
                                 "call-ins per month": calls, "nurses": len(st), "hires": pl["hires"],
                                 "hired FTE": pl["hired FTE"], "contract / year": cost["contract / year"]})
            print(b, d, "done", flush=True)
        _save(rows, b)
        rows = []


def _save(rows, b):
    """Merge the rows of one buffer level into the csv (earlier levels are kept)."""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():
        with open(OUT) as f:
            rows = [r for r in csv.DictReader(f) if float(r["buffer"]) != b] + rows
    rows.sort(key=lambda r: (float(r["buffer"]), r["dept"], float(r["absence"]), int(r["max calls"])))
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main([float(x) for x in sys.argv[1:]] or BUFFERS)   # e.g. python3 scripts/extension_grid.py 0.10 0.30 0.25
