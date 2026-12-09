"""Extra analysis for Case E (DMB Group 3): lines of work with a two-week cycle (5 on / 2 off, then 3 on / 4 off)
against the base S3 lines (4 on / 3 off). Both give 16 shifts of 9 h per 28 days (36 h week, same contracts).

1. Line ILP (Case D step), per department and shift type: number of type 1 / type 2 lines per start day (phase), so that
   every day meets the cyclical coverage (Cyclic_coverage_dpt_X, after the 25% buffer) with at least 2 type 1 nurses.
   At least as many type 1 lines per shift type as S3 (more only where 2w needs them); the total is minimised.
   Validation: with the 4-3 pattern (7 phases) the ILP must find the 186 lines of S3 (A 62, B 41, C 33, D 50).
2. The C++ pipeline (steps 0-6, hires of the integrated model = Hire_plan, unchanged) for both cycles and several seeds,
   all output under data/output/analysis/two_week_cycle/ ("out=DIR"); the base output in data/output is never written.
3. comparison.csv: per department and in total, per cycle: lines, penalty of table 9.18 per component (mean over the seeds)
   and the total (mean, standard deviation, min, max), cyclic fidelity (deviations by leave vs swaps / other changes),
   rule violations (exact_roster.kpis), cost per year (lines x wage and the final roster with personnel_cost).

Usage (from the repository root, after building build/roster with g++ -std=c++17 -O2 src/main.cpp -o build/roster):
  python scripts/two_week_cycle.py            # seeds 1000 1 2 3 4
  python scripts/two_week_cycle.py 1000 7 9   # other seeds
Note: the C++ code uses rand(); its sequence depends on the C library (glibc vs Windows), so the 4-3 numbers of a run on
Windows differ slightly from the base output in the repository (made on Linux / macOS). Both cycles in this script come
from the same machine and the same seeds, so the comparison is fair.
"""
import csv
import math
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

sys.path.insert(0, str(Path(__file__).parent))
import exact_roster as er  # noqa: E402

DEPTS = "ABCD"
SHIFT_LETTERS = "ELN"                                    # codes 1, 2, 3
PATTERN = {"4-3": [1, 1, 1, 1, 0, 0, 0],
           "2w": [1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0]}   # week 1: 5 on / 2 off, week 2: 3 on / 4 off
TYPE1_MIN = 2                                            # per shift at the cyclical level (Case D: 1 before, 2 after the buffer)
ROOT = Path("data/output/analysis/two_week_cycle")
EXE = Path("build/roster.exe") if Path("build/roster.exe").exists() else Path("build/roster")
REPO_PENALTY = Path("data/output/step6_improved_roster")


# ------------------------------------------------------------------ 1. line ILP
def base_lines(dept):
    """S3 lines of data/input/Lines_dpt_X.txt: per shift letter (total lines, type 1 lines)."""
    out = {s: [0, 0] for s in SHIFT_LETTERS}
    for l in (er.INPUT / f"Lines_dpt_{dept}.txt").read_text().splitlines():
        f = l.split("\t")
        out[f[1]][0] += int(f[9]) + int(f[10])
        out[f[1]][1] += int(f[9])
    return out


def solve_lines(pattern, coverage, type1_lines):
    """Lines per phase and type for one shift type. y[t, p] = lines of type t (0 = type 1, 1 = type 2) starting on day p;
    a line in phase p works on day d if pattern[(d - p) % L]. Every day: all lines >= coverage, type 1 >= TYPE1_MIN.
    Type 1 lines >= type1_lines (as S3; 2w can need more to have 2 type 1 on every day).
    Objective: fewest lines, then fewest type 1 lines, then the most even coverage (smallest daily maximum)."""
    L = len(pattern)
    nv = 2 * L + 1                                       # y[0, p], y[1, p], z = maximum daily coverage
    on = np.array([[pattern[(d - p) % L] for p in range(L)] for d in range(L)])
    A, lo, hi = [], [], []
    for d in range(L):
        A.append(np.r_[on[d], on[d], 0]); lo.append(coverage); hi.append(np.inf)          # coverage
        A.append(np.r_[on[d], np.zeros(L), 0]); lo.append(TYPE1_MIN); hi.append(np.inf)    # type 1
        A.append(np.r_[on[d], on[d], -1]); lo.append(-np.inf); hi.append(0)                # coverage <= z
    A.append(np.r_[np.ones(L), np.zeros(L), 0]); lo.append(type1_lines); hi.append(np.inf)
    c = np.r_[np.full(L, 1010.0), np.full(L, 1000.0), 1.0]
    res = milp(c, constraints=LinearConstraint(np.array(A), lo, hi), integrality=np.ones(nv),
               bounds=Bounds(0, np.inf), options={"time_limit": 60})
    if res.x is None:
        raise RuntimeError(res.message)
    y = np.round(res.x[:2 * L]).astype(int)
    return y[:L], y[L:]


def build_lines():
    """Validate the ILP on S3 (4-3) and write the 2w lines. Returns the line rows for the comparison."""
    rows = []
    (ROOT / "input").mkdir(parents=True, exist_ok=True)
    for d in DEPTS:
        cov = list(map(int, (er.INPUT / f"Cyclic_coverage_dpt_{d}.txt").read_text().split()))
        base = base_lines(d)
        text = []
        for s, letter in enumerate(SHIFT_LETTERS):
            t1_43, t2_43 = solve_lines(PATTERN["4-3"], cov[s], base[letter][1])
            n43 = int(t1_43.sum() + t2_43.sum())
            if n43 != base[letter][0] or int(t1_43.sum()) != base[letter][1]:
                raise SystemExit(f"Validation failed: dept {d} {letter}: ILP {n43} lines ({int(t1_43.sum())} type 1), "
                                 f"S3 {base[letter][0]} ({base[letter][1]} type 1)")
            t1, t2 = solve_lines(PATTERN["2w"], cov[s], base[letter][1])
            L = len(PATTERN["2w"])
            for p in range(L):
                if t1[p] + t2[p] == 0:
                    continue
                codes = [(s + 1) * PATTERN["2w"][(day - p) % L] for day in range(L)]
                text.append(f"{letter}{p + 1}\t{letter}\t" + "\t".join(map(str, codes)) + f"\t{t1[p]}\t{t2[p]}\n")
            rows.append({"dept": d, "shift": letter, "coverage": cov[s], "lines S3": base[letter][0], "lines ILP 4-3": n43,
                         "lines 2w": int(t1.sum() + t2.sum()), "type 1 lines S3": base[letter][1],
                         "type 1 lines 2w": int(t1.sum())})
        (ROOT / "input" / f"Lines_dpt_{d}.txt").write_text("".join(text))
    return rows


def lines_file(cycle, dept):
    return (er.INPUT if cycle == "4-3" else ROOT / "input") / f"Lines_dpt_{dept}.txt"


def line_cost(cycle, dept):
    """Yearly wage cost of the lines themselves: every line = 1 full-time nurse of its type working its pattern
    (28 days, table 9.16 week / weekend rate), x 365/28, plus the shift overhead. Returns (lines, cost)."""
    w, names = er.wages(), er.wage_shifts(dept)
    L = len(PATTERN[cycle])
    n = cost = 0
    for l in lines_file(cycle, dept).read_text().splitlines():
        f = l.split("\t")
        codes = list(map(int, f[2:2 + L]))
        for t, cnt in ((1, int(f[2 + L])), (2, int(f[3 + L]))):
            n += cnt
            cost += cnt * sum(w[(t, names[c - 1])][1 if day % 7 in (5, 6) else 0]
                              for day in range(er.DAYS) for c in [codes[day % L]] if c)
    return n, round(cost * 365 / er.DAYS) + er.OVERHEAD


# ------------------------------------------------------------------ 2. C++ pipeline
def run_folder(cycle, seed):
    return ROOT / "runs" / f"{cycle}_seed{seed}"


def run_cpp(cycle, seed):
    out = run_folder(cycle, seed)
    (out / "step3_hiring").mkdir(parents=True, exist_ok=True)
    if cycle == "2w":
        (out / "input").mkdir(parents=True, exist_ok=True)
    for d in DEPTS:
        shutil.copy(Path("data/output/step3_hiring") / f"Hire_plan_dpt_{d}.txt", out / "step3_hiring")
        if cycle == "2w":
            shutil.copy(ROOT / "input" / f"Lines_dpt_{d}.txt", out / "input")
        tokens = [f"out={out.as_posix()}", f"seed={seed}"] + (["cycle2w"] if cycle == "2w" else [])
        for args in (["assign", "4", "plan"], [], ["improve", "1"]):
            subprocess.run([str(EXE), d, *args, *tokens], capture_output=True, check=True)


# ------------------------------------------------------------------ 3. measures
def read_penalty(path):
    """Penalty_dpt_X.txt -> {component: penalty}."""
    out = {}
    for l in Path(path).read_text().splitlines()[1:]:
        f = l.split("\t")
        key = ("preferences" if f[0].startswith("preferences") else "surplus" if f[0].startswith("surplus")
               else "cyclic deviation" if f[0].startswith("days") else "fairness" if f[0].startswith("fairness") else "total")
        out[key] = float(f[-1])
    return out


def measures(cycle, seed, dept):
    out = run_folder(cycle, seed)
    staff, _, _ = er.load(dept, personnel_folder=out / "step4_template_input")
    r = er.read_roster(out / "step6_improved_roster" / f"Monthly_Roster_dpt_{dept}.txt", staff)
    k = er.kpis(dept, r, staff, cycle)
    leave = other = 0
    for n, st in enumerate(staff):
        for d in range(er.DAYS):
            cy, code = st["cyclic"][d], r[n][d]
            if code == cy:
                continue
            if cy and code == 0 and st["pref"][d * 5 + er.PREF_COL[cy - 1]] >= 100:
                leave += 1                                # line works, nurse on leave: forced deviation
            else:
                other += 1                                # part-time days off, vertical approach, step 6 swaps
    days = len(staff) * er.DAYS
    pen = read_penalty(out / "step6_improved_roster" / f"Penalty_dpt_{dept}.txt")
    viol = (k["1 under-staffed shifts"] + k["1 type-1 short"] + k["rest violations (night -> early/late)"]
            + k["late -> early (6 h rest)"] + k[">6 days in 7"] + sum(map(int, k["nurses below min / above max"].split(" / "))))
    return {**pen, "nurses": len(staff), "days": days, "dev leave": leave, "dev other": other, "violations": viol,
            "roster cost": er.personnel_cost(dept, r, staff)["total incl. overhead / year"]}


def main(seeds):
    if not EXE.exists():
        raise SystemExit("Build first: g++ -std=c++17 -O2 src/main.cpp -o build/roster")
    line_rows = build_lines()
    print("Line ILP validated on S3 (4-3):", sum(r["lines ILP 4-3"] for r in line_rows), "lines; 2w:",
          sum(r["lines 2w"] for r in line_rows), "lines")
    with open(ROOT / "lines_comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(line_rows[0]))
        w.writeheader()
        w.writerows(line_rows)

    res = {}                                              # (cycle, seed, dept) -> measures
    for cycle in PATTERN:
        for seed in seeds:
            run_cpp(cycle, seed)
            for d in DEPTS:
                res[cycle, seed, d] = measures(cycle, seed, d)
            print(cycle, seed, {d: res[cycle, seed, d]["total"] for d in DEPTS}, flush=True)

    repo = {d: read_penalty(REPO_PENALTY / f"Penalty_dpt_{d}.txt")["total"] for d in DEPTS}
    comps = ["preferences", "surplus", "cyclic deviation", "fairness"]
    rows = []
    for d in list(DEPTS) + ["TOTAL"]:
        depts = DEPTS if d == "TOTAL" else d
        for cycle in PATTERN:
            per_seed = [{key: sum(res[cycle, s, x][key] for x in depts) for key in res[cycle, s, depts[0]]} for s in seeds]
            tot = [m["total"] for m in per_seed]
            mean = lambda key: statistics.mean(m[key] for m in per_seed)    # noqa: E731
            lc = [line_cost(cycle, x) for x in depts]
            rows.append({
                "dept": d, "cycle": cycle, "lines": sum(n for n, _ in lc), "seeds": len(seeds),
                **{f"penalty {c} (mean)": round(mean(c), 1) for c in comps},
                "penalty total (mean)": round(statistics.mean(tot), 1),
                "penalty total (sd)": round(statistics.stdev(tot), 1) if len(tot) > 1 else 0.0,
                "penalty total (min)": min(tot), "penalty total (max)": max(tot),
                "penalty total 4-3 repo (Linux, seed 1000)": sum(repo[x] for x in depts) if cycle == "4-3" else "",
                "cyclic fidelity (mean)": round(1 - (mean("dev leave") + mean("dev other")) / mean("days"), 3),
                "deviating days: leave (mean)": round(mean("dev leave"), 1),
                "deviating days: swaps / other (mean)": round(mean("dev other"), 1),
                "rule violations (kpis, max over seeds)": max(m["violations"] for m in per_seed),
                "line cost / year incl. overhead": sum(c for _, c in lc),
                "roster cost / year incl. overhead (mean)": round(mean("roster cost")),
                "budget B": round(sum(er.budget_b()[x] for x in depts)),
            })
        a, b = rows[-2], rows[-1]                         # 4-3, 2w
        sd = math.sqrt((a["penalty total (sd)"] ** 2 + b["penalty total (sd)"] ** 2) / 2)
        rows.append({"dept": d, "cycle": "2w - 4-3", "lines": b["lines"] - a["lines"], "seeds": len(seeds),
                     **{f"penalty {c} (mean)": round(b[f"penalty {c} (mean)"] - a[f"penalty {c} (mean)"], 1) for c in comps},
                     "penalty total (mean)": round(b["penalty total (mean)"] - a["penalty total (mean)"], 1),
                     "penalty total (sd)": round(sd, 1),
                     "cyclic fidelity (mean)": round(b["cyclic fidelity (mean)"] - a["cyclic fidelity (mean)"], 3),
                     "deviating days: leave (mean)": round(b["deviating days: leave (mean)"] - a["deviating days: leave (mean)"], 1),
                     "deviating days: swaps / other (mean)": round(b["deviating days: swaps / other (mean)"]
                                                                   - a["deviating days: swaps / other (mean)"], 1),
                     "line cost / year incl. overhead": b["line cost / year incl. overhead"] - a["line cost / year incl. overhead"],
                     "roster cost / year incl. overhead (mean)": b["roster cost / year incl. overhead (mean)"]
                     - a["roster cost / year incl. overhead (mean)"]})
    with open(ROOT / "comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Written: {ROOT / 'comparison.csv'}, {ROOT / 'lines_comparison.csv'}")


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [1000, 1, 2, 3, 4])
