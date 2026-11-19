"""Helper functions for notebooks/CaseE.ipynb: build and run the C++ code, show its source, read the results.

All paths are relative to the repository root (the notebook changes to that folder first).
"""
import re
import subprocess
from pathlib import Path

import pandas as pd
from IPython.display import Code, display

DEPTS = "ABCD"
SRC = Path("src/main.cpp")
BIN = Path("build/roster")
INPUT = Path("data/input")
OUT = Path("data/output")
SHIFT_NAME = {0: "off", 1: "E", 2: "L", 3: "N"}   # our codes: shifts in order of start time (06, 15, 21)


# ---------------------------------------------------------------- build / run
def build():
    """Compile src/main.cpp to build/roster and report the result."""
    BIN.parent.mkdir(exist_ok=True)
    cmd = ["g++", "-std=c++17", "-O2", "-w", str(SRC), "-o", str(BIN)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(" ".join(cmd))
    print("OK" if res.returncode == 0 else res.stderr)


def run(*args, show=True, only=None):
    """Run build/roster with the given arguments for every department and print what it prints.
    only: print only the lines that contain this text (e.g. "step 1")."""
    for d in DEPTS:
        res = subprocess.run([f"./{BIN}", d, *args], capture_output=True, text=True)
        if res.returncode != 0:
            print(res.stdout, res.stderr)
            raise RuntimeError(f"roster {d} {' '.join(args)} failed")
        out = [l for l in res.stdout.splitlines() if only is None or only in l]
        if show and out:
            print("\n".join(out))


# ---------------------------------------------------------------- show code
def show_cpp(*names):
    """Show the C++ source of one or more functions/structs of src/main.cpp, with the comment above it."""
    lines = SRC.read_text().splitlines()
    for name in names:
        pat = rf"^(struct\s+{re.escape(name)}\b|(void|int|bool|double|std::vector<\w+>)\s+{re.escape(name)}\s*\()"
        start = next(i for i, l in enumerate(lines) if re.match(pat, l))
        top = start
        if lines[top - 1].strip().endswith("*/"):           # include the comment block above
            top -= 1
            while not lines[top].lstrip().startswith("/*"):
                top -= 1
        depth, end, opened = 0, start, False
        for end in range(start, len(lines)):
            depth += lines[end].count("{") - lines[end].count("}")
            opened = opened or "{" in lines[end]
            if opened and depth == 0:
                break
        display(Code("\n".join(lines[top:end + 1]), language="cpp"))


# ---------------------------------------------------------------- read files
def table(path, **kw):
    """Read a tab-separated result file (first block only, up to the first empty line)."""
    text = Path(path).read_text().split("\n\n")[0]
    from io import StringIO
    return pd.read_csv(StringIO(text), sep="\t", **kw)


def second_block(path):
    """Read the second tab-separated block of a file (after the first empty line)."""
    from io import StringIO
    return pd.read_csv(StringIO(Path(path).read_text().split("\n\n")[1]), sep="\t")


def per_dept(folder, name, block=1):
    """Concatenate the same result file of all departments, with a column 'dept'."""
    frames = []
    for d in DEPTS:
        p = Path(folder) / f"{name}_dpt_{d}.txt"
        df = table(p) if block == 1 else second_block(p)
        df.insert(0, "dept", d)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def shift_system(d):
    v = list(map(int, (INPUT / f"Shift_system_dpt_{d}.txt").read_text().split()))
    n = v[0]
    return {"shifts": n, "length": v[1], "start": v[2:2 + n], "requirement": v[2 + n:2 + 2 * n]}


def lines_table(d):
    rows = []
    for l in (INPUT / f"Lines_dpt_{d}.txt").read_text().splitlines():
        f = l.split("\t")
        week = " ".join(SHIFT_NAME[int(x)] if int(x) else "-" for x in f[2:9])
        rows.append({"line": f[0], "shift": f[1], "Mon-Sun": week, "type 1": int(f[9]), "type 2": int(f[10])})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- evaluation
def evaluate(roster_folder=OUT / "step5_monthly_roster", personnel_folder=OUT / "step4_template_input"):
    """Quality of the monthly roster per department (our own measures next to the template's Violations file).

    preference score   sum of the Table 20 scores of the assigned shifts and days off (as in the template)
    shifts on leave    shifts on a day where the nurse's preference for that shift is 100
    above max          nurses with more shifts than 16 x employment rate
    below min          nurses with fewer shifts than 12 x employment rate
    over / under       shifts above / below the requirement after buffer, summed over 28 days x 3 shifts
    """
    pref_index = {0: 4, 1: 0, 2: 2, 3: 3}          # our code -> column in E D L N F
    rows = []
    for d in DEPTS:
        req = shift_system(d)["requirement"]
        pers = {}
        for l in (personnel_folder / f"Personnel_dpt_{d}.txt").read_text().splitlines():
            f = l.split("\t")
            pers[f[0]] = (list(map(int, f[1:141])), float(f[141]))
        score = leave = above = below = 0
        cov = [[0, 0, 0] for _ in range(28)]
        for l in (roster_folder / f"Monthly_Roster_dpt_{d}.txt").read_text().splitlines():
            f = l.split("\t")
            codes = [int(x) for x in f[1:29]]
            p, emp = pers[f[0]]
            work = 0
            for day, c in enumerate(codes):
                score += p[day * 5 + pref_index[c]]
                if c:
                    work += 1
                    cov[day][c - 1] += 1
                    if p[day * 5 + pref_index[c]] == 100:
                        leave += 1
            above += work > round(18 * emp)
            below += work < round(12 * emp)
        over = sum(max(0, cov[t][s] - req[s]) for t in range(28) for s in range(3))
        under = sum(max(0, req[s] - cov[t][s]) for t in range(28) for s in range(3))
        rows.append({"dept": d, "nurses": len(pers), "preference score": score, "shifts on leave": leave,
                     "nurses above max": above, "nurses below min": below,
                     "over-staffed shifts": over, "under-staffed shifts": under})
    return pd.DataFrame(rows).set_index("dept")


def violations_summary(folder=OUT / "step5_monthly_roster"):
    """The five counters of the template's Violations file per department."""
    rows = []
    for d in DEPTS:
        text = (folder / f"Violations_dpt_{d}.txt").read_text()
        nums = [int(x) for x in re.findall(r"(?:is|violated) (-?\d+)", text)[:5]]
        rows.append({"dept": d, "preference score": nums[0], "max consecutive days": nums[1],
                     "max consecutive per shift type": nums[2], "min assignments": nums[3],
                     "max assignments": nums[4],
                     "too few (shift-days)": text.count("too few"), "too many (shift-days)": text.count("too many")})
    return pd.DataFrame(rows).set_index("dept")
