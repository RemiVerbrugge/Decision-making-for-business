"""Work-week sensitivity for Case E (DMB Group 3): the FULL pipeline for a 36, 38 and 40 h full-time week.

Base = 36 h, paid as 36 h (group decision 1 Dec: 1 FTE in Case D = one 4-on/3-off line) = 16 shifts of 9 h per 28 days.
38 h = the Belgian full-time week in care = 17 shifts; 40 h = the prof's "+-40 hrs workweek" = 18 shifts.
For each week: integrated hiring model (25% buffer, max shifts = week x 4 / 9) -> C++ steps 0-6 (same maximum
through the "week38" / "week40" switch, or the base constraints) -> checks on the final roster.

Usage (from the repository root, after building build/roster):
  python3 scripts/workweek_sweep.py 38 40 36
Results in data/output/analysis/workweek_sweep.csv. End with 36 so that data/output holds the base roster again.
"""
import csv
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import exact_roster as er  # noqa: E402

RUN_DEPTS = __import__("os").environ.get("DMB_DEPTS", "ABCD")   # e.g. DMB_DEPTS=BCD to rerun only changed departments

OUT = Path("data/output/analysis/workweek_sweep.csv")
MAX_SHIFTS = {36: 16, 38: 17, 40: 18}
BUFFER = 0.25


def plan(args):
    hours, d = args
    return er.write_hire_plan(d, buffer=BUFFER, max_f=MAX_SHIFTS[hours], time_limit=240)


def run_cpp(d, hours):
    extra = {38: ["week38"], 40: ["week40"]}.get(hours, [])
    for args in (["assign", "4", "plan"], [], ["improve", "1"]):
        subprocess.run(["./build/roster", d, *args, *extra], capture_output=True, check=True)


def main(weeks):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for hours in weeks:
        er.MAX_F = MAX_SHIFTS[hours]
        er.POSTULATED = hours * 4 / 9
        with ProcessPoolExecutor(4) as ex:
            plans = list(ex.map(plan, [(hours, d) for d in RUN_DEPTS]))
        for d, pl in zip(RUN_DEPTS, plans):
            run_cpp(d, hours)
            st, _, _ = er.load(d)
            r = er.read_roster(f"data/output/step6_improved_roster/Monthly_Roster_dpt_{d}.txt", st)
            k = er.kpis(d, r, st, "step 6")
            c = er.personnel_cost(d, r, st)
            row = {"week (h)": hours, "max shifts": MAX_SHIFTS[hours], "dept": d, "hires": pl["hires"], "hired FTE": pl["hired FTE"],
                   "solver": pl["status"], "penalty 9.18": k["TOTAL penalty table 9.18"],
                   "below min / above max": k["nurses below min / above max"],
                   "contract / year": c["contract / year"], "total incl. overhead / year": c["total incl. overhead / year"],
                   "budget B": c["budget B"],
                   **{x: y for x, y in er.sickness_test_callin(d, r, st).items() if x != "dept"}}
            rows.append(row)
            print(row, flush=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]])
