"""Write the Case E output in the layout of the official output template.

Usage (from the repository root, after ./build/roster X assign and ./build/roster X improve 1):
    python3 scripts/write_output_excel.py [out=data/output/CaseE_Output.xlsx]

Sheets (same names and positions as the course template):
    Case E Preferences DepX Output   personnel number + 28 days x (E D L N F); hired nurses: 5 everywhere (case 6.4)
    Case E Constraints Output        per department a block of 28 rows (assignments, consecutive assignments,
                                     consecutive / total per shift type for up to 5 shift types, identical weekend)
    Case E MonthlyRosterDepX Output  header on row 3, one row per nurse: codes 0 = day off, 1/2/3 = shifts in order
                                     of start time (06:00 early, 15:00 late, 21:00 night) - the roster of step 6
"""
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

DEPTS = "ABCD"
DAYS = 28
STEP4 = Path("data/output/step4_template_input")
STEP6 = Path("data/output/step6_improved_roster")
INPUT = Path("data/input")
BLUE = "1E64C8"
HEAD = Font(bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor=BLUE)
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def head(cell, value):
    cell.value = value
    cell.font, cell.fill, cell.border = HEAD, FILL, BOX
    cell.alignment = Alignment(horizontal="center")


def body(cell, value):
    cell.value = value
    cell.border = BOX
    cell.alignment = Alignment(horizontal="center")


def preferences_sheet(wb, d):
    ws = wb.create_sheet(f"Case E Preferences Dep{d} Output")
    ws.sheet_view.showGridLines = False
    head(ws.cell(1, 1), "Personnel number")
    ws.cell(2, 1).border = BOX
    for day in range(DAYS):
        ws.merge_cells(start_row=1, start_column=2 + 5 * day, end_row=1, end_column=6 + 5 * day)
        head(ws.cell(1, 2 + 5 * day), f"DAY {day + 1}")
        for k, s in enumerate("EDLNF"):
            head(ws.cell(2, 2 + 5 * day + k), s)
    for r, line in enumerate((STEP4 / f"Personnel_dpt_{d}.txt").read_text().splitlines()):
        f = line.split("\t")
        body(ws.cell(3 + r, 1), f[0])
        for k, v in enumerate(f[1:141]):
            body(ws.cell(3 + r, 2 + k), int(v))
    ws.column_dimensions["A"].width = 16
    ws.freeze_panes = "B3"


def constraints_sheet(wb):
    ws = wb.create_sheet("Case E Constraints Output")
    ws.sheet_view.showGridLines = False
    for i, d in enumerate(DEPTS):
        v = [x.strip() for x in (INPUT / f"Constraints_dpt_{d}.txt").read_text().splitlines() if x.strip()]
        n_shifts = (len(v) - 3) // 2
        pairs = [tuple(map(int, x.split())) for x in v[:-1]]
        r0 = 1 + 28 * i
        ws.cell(r0, 1, f"DEPARTMENT {d}").font = Font(bold=True, color=BLUE, size=12)
        blocks = [("NUMBER OF ASSIGNMENTS", 1, [pairs[0]], 1),
                  ("NUMBER OF CONSECUTIVE ASSIGNMENTS", 5, [pairs[1]], 1),
                  ("NUMBER OF CONSECUTIVE ASSIGNMENTS PER SHIFT TYPE", 9, pairs[2:2 + n_shifts], 5),
                  ("NUMBER OF ASSIGNMENTS PER SHIFT TYPE", 17, pairs[2 + n_shifts:2 + 2 * n_shifts], 5)]
        for title, off, vals, _ in blocks:
            ws.cell(r0 + off, 1, title).font = Font(bold=True)
            head(ws.cell(r0 + off + 1, 1), "Minimum")
            head(ws.cell(r0 + off + 1, 2), "Maximum")
            for k, (lo, hi) in enumerate(vals):
                body(ws.cell(r0 + off + 2 + k, 1), lo)
                body(ws.cell(r0 + off + 2 + k, 2), hi)
        ws.cell(r0 + 25, 1, "IDENTICAL WEEKEND CONSTRAINT").font = Font(bold=True)
        body(ws.cell(r0 + 26, 1), v[-1])
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 12


def roster_sheet(wb, d):
    ws = wb.create_sheet(f"Case E MonthlyRosterDep{d} Output")
    ws.sheet_view.showGridLines = False
    head(ws.cell(3, 1), "Personnel Number")
    for day in range(DAYS):
        head(ws.cell(3, 2 + day), f"DAY {day + 1}")
    for r, line in enumerate((STEP6 / f"Monthly_Roster_dpt_{d}.txt").read_text().splitlines()):
        f = line.split("\t")
        body(ws.cell(4 + r, 1), f[0])
        for day in range(DAYS):
            body(ws.cell(4 + r, 2 + day), int(f[1 + day]))
    ws.column_dimensions["A"].width = 18
    ws.freeze_panes = "B4"


def main(out):
    wb = Workbook()
    wb.remove(wb.active)
    for d in DEPTS:
        preferences_sheet(wb, d)
    constraints_sheet(wb)
    for d in DEPTS:
        roster_sheet(wb, d)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    print(f"written: {out} ({len(wb.sheetnames)} sheets)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/output/CaseE_Output.xlsx")
