"""Work-week sensitivity for Case E (DMB Group 3): the FULL pipeline for a 36, 38 and 40 h full-time week.

Base = 38 h (Belgian full-time week in care, 1 FTE in Case D) = 17 shifts of 9 h per 28 days.
36 h = the hours of the Case D lines (4 x 9 h) = 16 shifts; 40 h = the prof's "+-40 hrs workweek" = 18 shifts.
For each week: integrated hiring model (25% buffer, max shifts = week x 4 / 9) -> C++ steps 0-6 (same maximum
through the "week40" switch, or the base constraints) -> checks on the final roster.

Usage (from the repository root, after building build/roster):
  python3 scripts/workweek_sweep.py 36 40 38
Results in data/output/analysis/workweek_sweep.csv. End with 38 so that data/output holds the base roster again.
"""
import csv
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import exact_roster as er  # noqa: E402

OUT = Path("data/output/analysis/workweek_sweep.csv")
MAX_SHIFTS = {36: 16, 38: 17, 40: 18}
BUFFER = 0.25


def plan(args):
    hours, d = args
    return er.write_hire_plan(d, buffer=BUFFER, max_f=MAX_SHIFTS[hours], time_limit=240)


def run_cpp(d, hours):
    extra = ["week40"] if hours == 40 else []
    for args in (["assign", "4", "plan"], [], ["improve", "1"]):
        subprocess.run(["./build/roster", d, *args, *extra], capture_output=True, check=True)


def main(weeks):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for hours in weeks:
        er.MAX_F = MAX_SHIFTS[hours]
        er.POSTULATED = hours * 4 / 9
        with ProcessPoolExecutor(4) as ex:
            plans = list(ex.map(plan, [(hours, d) for d in "ABCD"]))
        for d, pl in zip("ABCD", plans):
            if hours == 36:
                _with_max(d, 16, lambda: run_cpp(d, hours))
            else:
                run_cpp(d, hours)
            st, _, _ = er.load(d)
            r = er.read_roster(f"data/output/step6_improved_roster/Monthly_Roster_dpt_{d}.txt", st)
            k = er.kpis(d, r, st, "step 6")
            c = er.personnel_cost(d, r, st)
            row = {"week (h)": hours, "max shifts": MAX_SHIFTS[hours], "dept": d, "hires": pl["hires"], "hired FTE": pl["hired FTE"],
                   "solver": pl["status"], "penalty 9.18": k["TOTAL penalty table 9.18"],
                   "below min / above max": k["nurses below min / above max"],
                   "contract / year": c["contract / year"], "budget B": c["budget B"],
                   **{x: y for x, y in er.sickness_test_callin(d, r, st).items() if x != "dept"}}
            rows.append(row)
            print(row, flush=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _with_max(d, max_shifts, fn):
    """Run fn with the maximum number of assignments in Constraints_dpt_X.txt temporarily set to max_shifts."""
    p = Path(f"data/input/Constraints_dpt_{d}.txt")
    original = p.read_text()
    lines = original.split("\n")
    lines[0] = f"12\t{max_shifts}"
    p.write_text("\n".join(lines))
    try:
        fn()
    finally:
        p.write_text(original)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]])
