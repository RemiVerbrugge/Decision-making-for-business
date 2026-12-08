"""Build the input files for main.cpp (Case E) from our final Excel and the case exhibits.

Usage:
    python3 scripts/make_inputs.py <DMB_Groep3_Model_Final.xlsx> <Tables_exhibits.xlsx> [out_dir=data/input]

Sources (nothing is typed in by hand, except the proposed constraints below):
    C_Output          number of shifts, duration, start times (Case C)
    D_Input           minimum staffing per shift (Case C) and the cyclical requirement after the 25% buffer (Case D)
    D_Output_A..D     anonymous cyclic roster, 28 days, codes 0 = off, 1/2/3 = shifts by start time
    D_Output_CaseE    per line of work: weekly pattern and number of type 1 / type 2 nurses per department
    Tables_exhibits   Table 20 (preferences, employment rate, nurse type) and Table 17 (cyclical preferences)

Output per department X:
    Shift_system_dpt_X.txt   template format; requirement = MINIMUM coverage (Case C): the monthly roster must meet it
    Cyclic_coverage_dpt_X.txt cyclical coverage requirement (after the 25% buffer, Case D): the level of the cyclic roster
    Cyclic_roster_lines_dpt_X.txt  anonymous cyclic roster of Case D (one row per line); for reference only.
                             src/main.cpp (./roster X assign) writes Cyclic_roster_dpt_X.txt with one row per nurse
    Constraints_dpt_X.txt    template format (see CONSTRAINTS)
    Lines_dpt_X.txt          per line of work: name, shift type, weekly pattern Mon-Sun (7 codes),
                             number of type 1 and type 2 nurses (copied from D_Output_CaseE)
    Nurses_dpt_X.txt         current staff in Personnel format (number, 28x5 preferences, employment, type);
                             "No weekend shifts" contracts (Table 17) get 100 on Saturdays and Sundays,
                             in exhibit order; Giano's assignment (step 0-3) turns this into Personnel_dpt_X.txt
    Nurse_char_dpt_X.txt     number, employment, type, cyclical preference text from Table 17
"""
import os
import sys
from collections import Counter

import openpyxl

DEPTS = "ABCD"
DAYS = 28

# Agreed values. Only "max 6 working days" comes from the case text.
# Assignments over 28 days; the template scales min/max by employment rate.
CONSTRAINTS = {
    # 12 = strictest minimum feasible for every nurse given Table 20 leave (301D001)
    # 36 h full-time week, paid as 36 h (group decision 1 Dec 2026, same as 1 FTE in Case D = one 4-on/3-off line):
    # 36 h x 4 weeks / 9 h = 16 shifts per 28 days
    # (sensitivities 38 h = 17 shifts and 40 h = 18 shifts, the prof's "+-40 hrs workweek", via ./roster X ... week38 / week40)
    "assignments": (12, 16),
    "consecutive_work": (1, 6),
    "consecutive_per_shift": (1, 6),
    "assignments_per_shift": (0, 16),
    "identical_weekend": "NO",
}


def sheet(wb, *names):
    """First sheet that exists: the merged final workbook (8 Dec 2026) uses spaces ("C Output"),
    older versions underscores ("C_Output")."""
    for n in names:
        if n in wb.sheetnames:
            return wb[n]
    raise KeyError(f"none of {names} in the workbook")


def find_row(ws, label, col=1):
    for r in range(1, ws.max_row + 1):
        if ws.cell(r, col).value == label:
            return r
    raise ValueError(f"'{label}' not found in {ws.title}")


def row_values(ws, r, n, start_col=1):
    vals = [ws.cell(r, start_col + i).value for i in range(n)]
    if any(v is None for v in vals):
        raise ValueError(f"empty cell in {ws.title} row {r}: open the file in Excel and save it once")
    return vals


def main(model_path, exhibits_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(model_path, data_only=True)
    ex = openpyxl.load_workbook(exhibits_path, data_only=True)

    # Shift system (Case C)
    c = sheet(wb, "C Output", "C_Output")
    r = find_row(c, "Number of shifts")
    n_shifts, length = row_values(c, r + 1, 2)
    r = find_row(c, "Start shifts Dep A")
    starts = [row_values(c, r + 1 + k, 4) for k in range(n_shifts)]  # one row per shift, one column per dept
    # Final Case C (merged workbook, 8 Dec 2026): 06/15/21 in A, B and D, 06/12/21 in C
    # (C Output; the 12:00-21:00 shift is paid at the day rate)

    # Requirements after buffer (Case D)
    d_in = sheet(wb, "D Input", "D_Input")
    r = find_row(d_in, "Department")
    req, req_min = {}, {}
    for k in range(4):
        vals = row_values(d_in, r + 1 + k, 1 + 2 * n_shifts)
        req_min[vals[0]] = vals[1:1 + n_shifts]               # Case C, before buffer
        req[vals[0]] = vals[1 + n_shifts:1 + 2 * n_shifts]    # after 25% buffer

    # Lines of work with their weekly pattern and nurses per type (D_Output_CaseE)
    ce = sheet(wb, "D Output Case E", "D_Output_CaseE")
    r = find_row(ce, "Line")
    t1_col = {d: 5 + 2 * i for i, d in enumerate(DEPTS)}  # column E = A type 1, F = A type 2, G = B type 1, ...
    code = {"E": 1, "L": 2, "N": 3}
    lines = []  # (name, shift, weekly pattern, {dept: (type 1, type 2)})
    rr = r + 1
    while ce.cell(rr, 1).value not in (None, "Total nurses"):
        name, shift, pat = ce.cell(rr, 1).value, ce.cell(rr, 2).value, ce.cell(rr, 3).value
        week = [code[shift] if s != "-" else 0 for s in pat.split()]
        assert len(week) == 7, f"pattern of {name} is not 7 days"
        lines.append((name, shift, week,
                      {d: (ce.cell(rr, t1_col[d]).value or 0, ce.cell(rr, t1_col[d] + 1).value or 0) for d in DEPTS}))
        rr += 1

    # Wage per 9-hour shift (table 9.16, via D_Input) and budget per department (Case B, chosen variant)
    r = find_row(d_in, "Key")
    with open(os.path.join(out_dir, "Wages_table_9_16.csv"), "w") as f:
        f.write("type,shift,week,weekend\n")
        rows = [row_values(d_in, r + 1 + k, 6) for k in range(6)]
        for key, typ, sh, _, wk, we in rows:
            f.write(f"{typ},{sh},{wk},{we}\n")
        # Table 9.16 also has a "Day 9-hr shift" at the early rate (exhibit 4): used for the 12:00-21:00 shift in C
        for key, typ, sh, _, wk, we in rows:
            if sh == "E":
                f.write(f"{typ},D,{wk},{we}\n")
    r = find_row(d_in, "Chosen budget per department")
    b = row_values(d_in, r, 6)
    with open(os.path.join(out_dir, "Budget_case_B.csv"), "w") as f:
        f.write("dept,budget\n")
        for i, d in enumerate(DEPTS):
            f.write(f"{d},{b[1 + i]}\n")

    c_ = CONSTRAINTS
    for i, d in enumerate(DEPTS):
        # Shift_system
        with open(os.path.join(out_dir, f"Shift_system_dpt_{d}.txt"), "w") as f:
            f.write(f"{n_shifts}\t{length}\n")
            for k in range(n_shifts):
                f.write(f"{starts[k][i]}\n")
            for k in range(n_shifts):
                f.write(f"{req_min[d][k]}\n")
        with open(os.path.join(out_dir, f"Cyclic_coverage_dpt_{d}.txt"), "w") as f:
            f.write("\t".join(str(v) for v in req[d]) + "\n")

        # Lines of work: name, shift, weekly pattern, nurses per type
        with open(os.path.join(out_dir, f"Lines_dpt_{d}.txt"), "w") as f:
            for name, shift, week, per_dept in lines:
                t1, t2 = per_dept[d]
                if t1 + t2 > 0:
                    f.write(f"{name}\t{shift}\t" + "\t".join(str(v) for v in week) + f"\t{t1}\t{t2}\n")
        n_t1 = sum(pd[d][0] for _, _, _, pd in lines)
        n = n_t1 + sum(pd[d][1] for _, _, _, pd in lines)

        # Anonymous cyclic roster (D_Output_X); check: every row is a line pattern repeated 4 times
        if f"D_Output_{d}" in wb.sheetnames:          # older workbook: one sheet per department
            ws, top = wb[f"D_Output_{d}"], 1
        else:                                         # merged workbook: one sheet "D Output", one block per department
            ws = wb["D Output"]
            top = find_row(ws, f"Department {d} - official template (S3)") + 1
        assert ws.cell(top, 1).value == n, f"D Output {d} has {ws.cell(top, 1).value} rows, D Output Case E {n}"
        rows = [row_values(ws, top + 3 + k, DAYS) for k in range(n)]
        weeks = Counter(tuple(w) for _, _, w, pd in lines for _ in range(sum(pd[d])))
        assert Counter(tuple(rw[:7]) for rw in rows) == weeks, f"D_Output_{d} does not match D_Output_CaseE"
        assert all(rw[:7] == rw[7:14] == rw[14:21] == rw[21:28] for rw in rows), "roster is not weekly cyclic"
        with open(os.path.join(out_dir, f"Cyclic_roster_lines_dpt_{d}.txt"), "w") as f:
            f.write(f"{n}\n")
            for rw in rows:
                f.write("\t".join(str(v) for v in rw) + "\n")

        # Current staff: preferences (Table 20) and characteristics (Table 17)
        wp = ex[f"Department {d} - Preferences"]
        wc = ex[f"Department {d} - Nurse Char."]
        char = {}
        for rw in wc.iter_rows(min_row=7, values_only=True):
            if rw[0] and str(rw[0]).startswith("30"):
                char[rw[0]] = (rw[15], rw[16], (rw[17] or "").strip())
        nurses = []
        for rw in wp.iter_rows(min_row=7, values_only=True):
            if rw[0] and str(rw[0]).startswith("30"):
                prefs = list(rw[1:1 + 5 * DAYS])
                emp, typ = rw[1 + 5 * DAYS], rw[2 + 5 * DAYS]
                assert None not in prefs, f"missing preference for {rw[0]}"
                assert (emp, typ) == char[rw[0]][:2], f"Table 17 and Table 20 differ for {rw[0]}"
                # Contract stipulations of Table 17 ("No ..." / "Only ...") are hard, not wishes: the nurse is unavailable
                # (100, as leave) for those shifts. Table 20 does not encode them (its scores go down to 0 there).
                stip = char[rw[0]][2]
                if stip == "No weekend shifts":
                    for day in range(DAYS):
                        if day % 7 in (5, 6):
                            for col in range(4):
                                prefs[day * 5 + col] = 100
                blocked = {"No early shifts": (0,), "Only late shifts": (0, 1, 3)}.get(stip, ())   # columns E D L N F
                for day in range(DAYS):
                    for col in blocked:
                        prefs[day * 5 + col] = 100
                nurses.append((rw[0], prefs, emp, typ))
        assert len(nurses) == len(char), f"dept {d}: {len(nurses)} nurses in Table 20, {len(char)} in Table 17"
        with open(os.path.join(out_dir, f"Nurses_dpt_{d}.txt"), "w") as f:
            for num, prefs, emp, typ in nurses:
                f.write(f"{num}\t" + "\t".join(str(p) for p in prefs) + f"\t{emp:.2f}\t{typ}\n")
        with open(os.path.join(out_dir, f"Nurse_char_dpt_{d}.txt"), "w") as f:
            for num, (emp, typ, txt) in char.items():
                f.write(f"{num}\t{emp:.2f}\t{typ}\t{txt}\n")

        # Constraints (proposed)
        with open(os.path.join(out_dir, f"Constraints_dpt_{d}.txt"), "w") as f:
            f.write("%d\t%d\n" % c_["assignments"])
            f.write("%d\t%d\n" % c_["consecutive_work"])
            for _ in range(n_shifts):
                f.write("%d\t%d\n" % c_["consecutive_per_shift"])
            for _ in range(n_shifts):
                f.write("%d\t%d\n" % c_["assignments_per_shift"])
            f.write(c_["identical_weekend"] + "\n")

        print(f"Dept {d}: {n} lines ({n_t1} type 1), {len(nurses)} current nurses, "
              f"minimum {req_min[d]}, cyclical (after buffer) {req[d]}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "data/input")
