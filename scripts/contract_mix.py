"""Contract-mix sensitivity for Case E (DMB Group 3): which contracts may the integrated model hire?

Variants (36 h week, 25% buffer): free = 1.00 / 0.75 / 0.50 (base), no half-time = 1.00 / 0.75, full-time only.
Full pipeline per variant (hiring model -> C++ steps 0-6 -> checks). Ends with the base variant, so data/output holds
the base roster again. Results in data/output/analysis/contract_mix.csv.
Usage: python3 scripts/contract_mix.py
"""
import csv
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import exact_roster as er  # noqa: E402

RUN_DEPTS = __import__("os").environ.get("DMB_DEPTS", "ABCD")   # e.g. DMB_DEPTS=BCD to rerun only changed departments

OUT = Path("data/output/analysis/contract_mix.csv")
VARIANTS = {"full-time only": ((1.0, 1, 8), (1.0, 2, 45)),
            "no half-time (1.00 / 0.75)": ((1.0, 1, 8), (1.0, 2, 45), (0.75, 2, 15)),
            "free (1.00 / 0.75 / 0.50) = base": ((1.0, 1, 8), (1.0, 2, 45), (0.75, 2, 10), (0.5, 2, 10))}


def plan(args):
    d, cand = args
    out, roster, staff = er.solve_hiring(d, buffer=0.25, candidates=cand, time_limit=240, return_roster=True)
    hires = sorted((st for st in staff if st["nurse"].startswith("cand")), key=lambda h: (h["type"], -h["emp"]))
    Path("data/output/step3_hiring").mkdir(parents=True, exist_ok=True)
    Path(f"data/output/step3_hiring/Hire_plan_dpt_{d}.txt").write_text("".join(f"{h['type']}\t{h['emp']:.2f}\n" for h in hires))
    return out


def main():
    rows = []
    for name, cand in VARIANTS.items():
        with ProcessPoolExecutor(4) as ex:
            plans = list(ex.map(plan, [(d, cand) for d in RUN_DEPTS]))
        for d, pl in zip(RUN_DEPTS, plans):
            for args in (["assign", "4", "plan"], [], ["improve", "1"]):
                subprocess.run(["./build/roster", d, *args], capture_output=True, check=True)
            st, _, _ = er.load(d)
            r = er.read_roster(f"data/output/step6_improved_roster/Monthly_Roster_dpt_{d}.txt", st)
            k = er.kpis(d, r, st, "step 6")
            c = er.personnel_cost(d, r, st)
            row = {"variant": name, "dept": d, "hires": pl["hires"], "hired FTE": pl["hired FTE"], "solver": pl["status"],
                   "penalty 9.18": k["TOTAL penalty table 9.18"], "contract / year": c["contract / year"],
                   "total incl. overhead / year": c["total incl. overhead / year"], "budget B": c["budget B"],
                   **{x: y for x, y in er.sickness_test_callin(d, r, st).items() if x != "dept"}}
            rows.append(row)
            print(row, flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
