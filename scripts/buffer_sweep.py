"""Buffer sweep for Case E (DMB Group 3): run the FULL pipeline for several buffer levels.

For each buffer b and department:
  1. integrated model: current staff + as few hires as possible for minimum coverage x (1 + b)  (write_hire_plan)
  2. C++: Giano's steps 0-2, step 3 PLAN (these hires on the open lines), step 4, step 5 (vertical), step 6 (improve)
  3. checks on the final roster: table 9.18 penalty, hard rules, contract cost, sickness test without and with call-in

Usage (from the repository root, after building build/roster):
  python3 scripts/buffer_sweep.py 0 0.05 0.10 0.15 0.20 0.25 0.30
Results are appended to data/output/analysis/buffer_sweep.csv (one row per buffer x department).
At the end the base case (25%) is rebuilt, so data/output holds the advised roster again.
Takes a few minutes per buffer level.
"""
import csv
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import exact_roster as er  # noqa: E402

RUN_DEPTS = __import__("os").environ.get("DMB_DEPTS", "ABCD")   # e.g. DMB_DEPTS=BCD to rerun only changed departments

OUT = Path("data/output/analysis/buffer_sweep.csv")
BASE = 0.25


def plan(args):
    return er.write_hire_plan(args[0], buffer=args[1], time_limit=240)


def pipeline(d):
    for args in (["assign", "4", "plan"], [], ["improve", "1"]):
        subprocess.run(["./build/roster", d, *args], capture_output=True, check=True)


def main(buffers):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    new = not OUT.exists()
    with open(OUT, "a", newline="") as f:
        w = None
        for b in buffers:
            with ProcessPoolExecutor(4) as ex:
                plans = list(ex.map(plan, [(d, b) for d in RUN_DEPTS]))
            for d, pl in zip(RUN_DEPTS, plans):
                pipeline(d)
                st, _, _ = er.load(d)
                r = er.read_roster(f"data/output/step6_improved_roster/Monthly_Roster_dpt_{d}.txt", st)
                k = er.kpis(d, r, st, "step 6")
                c = er.personnel_cost(d, r, st)
                row = {"buffer": b, "dept": d, "hires": pl["hires"], "hired FTE": pl["hired FTE"], "nurses": len(st),
                       "solver": pl["status"], "penalty 9.18": k["TOTAL penalty table 9.18"],
                       "below min / above max": k["nurses below min / above max"],
                       "contract / year": c["contract / year"], "total incl. overhead / year": c["total incl. overhead / year"],
                       "budget B": c["budget B"],
                       **{x: y for x, y in er.sickness_test(d, r, st, runs=200).items() if x != "dept"},
                       **{x: y for x, y in er.sickness_test_callin(d, r, st).items() if x != "dept"}}
                if w is None:
                    w = csv.DictWriter(f, fieldnames=list(row))
                    if new:
                        w.writeheader()
                w.writerow(row)
                f.flush()
                print(row, flush=True)
    if BASE not in buffers or buffers[-1] != BASE:          # leave the advised roster in data/output
        with ProcessPoolExecutor(4) as ex:
            list(ex.map(plan, [(d, BASE) for d in RUN_DEPTS]))
        for d in RUN_DEPTS:
            pipeline(d)


if __name__ == "__main__":
    main([float(x) for x in sys.argv[1:]])
