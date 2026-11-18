"""Build the input files for main.cpp (Case E) from our final Excel and the case exhibits.

Usage:
    python3 scripts/make_inputs.py <DMB_Groep3_Model.xlsx> <Tables_exhibits.xlsx> [out_dir=files]

Sources (nothing is typed in by hand, except the proposed constraints below):
    C_Output          number of shifts, duration, start times (Case C)
    D_Input           staffing requirement per shift after the 25% buffer (Case D)
    D_Output_A..D     cyclic roster per line of work, 28 days, codes 0 = off, 1/2/3 = shifts by start time
    D_Output_CaseE    number of type 1 nurses per line (type 1 rows come first in D_Output_X)
    Tables_exhibits   Table 20 (preferences, employment rate, nurse type) and Table 17 (cyclical preferences)

Output per department X:
    Shift_system_dpt_X.txt   template format
    Cyclic_roster_dpt_X.txt  template format (one row per line of work = per nurse)
    Constraints_dpt_X.txt    template format, PROPOSED values (see CONSTRAINTS)
    Lines_dpt_X.txt          row number, line of work, nurse type of each cyclic-roster row
    Nurses_dpt_X.txt         current staff in Personnel format (number, 28x5 preferences, employment, type),
                             in exhibit order; Giano's assignment (step 0-3) turns this into Personnel_dpt_X.txt
    Nurse_char_dpt_X.txt     number, employment, type, cyclical preference text from Table 17
"""
import os
import sys
from collections import Counter

import openpyxl

DEPTS = "ABCD"
DAYS = 28

# PROPOSED values, still to be approved by the group. Only "max 6 working days" comes from the case text.
# Assignments over 28 days: our S3 lines have 16 working days; the template scales min/max by employment rate.
CONSTRAINTS = {
    "assignments": (0, 16),
    "consecutive_work": (1, 6),
    "consecutive_per_shift": (1, 6),
    "assignments_per_shift": (0, 16),
    "identical_weekend": "NO",
}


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
    c = wb["C_Output"]
    r = find_row(c, "Number of shifts")
    n_shifts, length = row_values(c, r + 1, 2)
    r = find_row(c, "Start shifts Dep A")
    starts = [row_values(c, r + 1 + k, 4) for k in range(n_shifts)]  # one row per shift, one column per dept

    # Requirements after buffer (Case D)
    d_in = wb["D_Input"]
    r = find_row(d_in, "Department")
    req = {}
    for k in range(4):
        vals = row_values(d_in, r + 1 + k, 1 + 2 * n_shifts)
        req[vals[0]] = vals[1 + n_shifts:1 + 2 * n_shifts]

    # Type 1 count per line (D_Output_CaseE)
    ce = wb["D_Output_CaseE"]
    r = find_row(ce, "Line")
    t1_col = {d: 5 + 2 * i for i, d in enumerate(DEPTS)}  # column E = A type 1, G = B type 1, ...
    code = {"E": 1, "L": 2, "N": 3}
    patterns, type1 = {}, {d: Counter() for d in DEPTS}
    rr = r + 1
    while ce.cell(rr, 1).value not in (None, "Total nurses"):
        name, shift, pat = ce.cell(rr, 1).value, ce.cell(rr, 2).value, ce.cell(rr, 3).value
        patterns[tuple(code[shift] if s != "-" else 0 for s in pat.split())] = name
        for d in DEPTS:
            type1[d][name] = ce.cell(rr, t1_col[d]).value or 0
        rr += 1

    c_ = CONSTRAINTS
    for i, d in enumerate(DEPTS):
        # Shift_system
        with open(os.path.join(out_dir, f"Shift_system_dpt_{d}.txt"), "w") as f:
            f.write(f"{n_shifts}\t{length}\n")
            for k in range(n_shifts):
                f.write(f"{starts[k][i]}\n")
            for k in range(n_shifts):
                f.write(f"{req[d][k]}\n")

        # Cyclic roster + line/type per row
        ws = wb[f"D_Output_{d}"]
        n = ws["A1"].value
        rows = [row_values(ws, 4 + k, DAYS) for k in range(n)]
        names = [patterns[tuple(rw[:7])] for rw in rows]
        n_t1 = sum(type1[d].values())
        assert Counter(names[:n_t1]) == +type1[d], f"type 1 rows of D_Output_{d} do not match D_Output_CaseE"
        assert all(rw[:7] == rw[7:14] == rw[14:21] == rw[21:28] for rw in rows), "roster is not weekly cyclic"
        with open(os.path.join(out_dir, f"Cyclic_roster_dpt_{d}.txt"), "w") as f:
            f.write(f"{n}\n")
            for rw in rows:
                f.write("\t".join(str(v) for v in rw) + "\n")
        with open(os.path.join(out_dir, f"Lines_dpt_{d}.txt"), "w") as f:
            for k, name in enumerate(names):
                f.write(f"{k + 1}\t{name}\t{1 if k < n_t1 else 2}\n")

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
              f"requirement after buffer {req[d]}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "files")
