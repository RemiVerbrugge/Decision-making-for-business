# DMB Group 3 - Case E (nurse rostering)

Code for Case E of the M.-Mathilde Hospital case (Decision Making for Business, UGent).
Starting point: the course template `main.cpp` (J. Snauwaert, 2021).

## Structure

| Path | Content |
|---|---|
| `main.cpp` | course template with our fixes (marked `FIX G3-n`) and, later, our procedure |
| `template/` | the original template and its example files for department A, unchanged |
| `scripts/make_inputs.py` | builds `files/` from our final Excel and the case exhibits |
| `files/` | input files per department (generated, do not edit by hand) |

## Build and run

```
g++ -std=c++17 -O2 main.cpp -o roster
./roster A        # or B, C, D; run from the repository root (reads and writes files/)
```

Output: `files/Monthly_Roster_dpt_X.txt` and `files/Violations_dpt_X.txt` (not tracked by git).

## Regenerate the input files

```
python3 scripts/make_inputs.py "<decision>/09_Eindrapport/DMB_Groep3_Model.xlsx" "<decision>/Case_materiaal/Tables_exhibits.xlsx" files
```

| File | Source |
|---|---|
| `Shift_system_dpt_X.txt` | 3 shifts of 9 h, start 6/15/21 (C_Output); requirement after 25% buffer (D_Input) |
| `Cyclic_roster_dpt_X.txt` | 28-day cyclic roster per line of work, scenario S3 (D_Output_X) |
| `Lines_dpt_X.txt` | line of work and nurse type per row of the cyclic roster (D_Output_CaseE) |
| `Nurses_dpt_X.txt` | current staff: 28 x 5 preferences, employment rate, type (Table 20) |
| `Nurse_char_dpt_X.txt` | current staff: cyclical preferences / contract stipulations (Table 17) |
| `Constraints_dpt_X.txt` | proposed values, see below |

The template reads shift codes by start time: 6 h = early, 15 h = late, 21 h = night.
Column D (day shift) of the preference matrix is therefore not used.

`Personnel_dpt_X.txt` does not exist yet: row k of that file gets row k of the cyclic roster,
so it is the result of Giano's assignment procedure (step 0-3, hires included).

## Fixes to the template

| Fix | Problem |
|---|---|
| G3-1 | `read_input()` closed the same file twice; the original crashes on Linux (double free) |
| G3-2 | consecutive-days checks used the leftover global `j` (= 5) as tolerance; last run of the month not checked |
| G3-3 | same-shift-type check also counted runs of days off |
| G3-4 | min/max assignments `int * float` were truncated; now rounded |
| G3-5 | wrong shift codes in the comment of `add_nurse_to_day_shift` |
| G3-6 | department as command-line argument |

Check: on the template's own example data the fixed version gives the same monthly roster and
preference score (25,928); only the consecutive-days count changes (37 -> 75) because of G3-2.

## Open points

- Constraints (proposal, to be approved): assignments 0-16 per 28 days (scaled by employment rate),
  consecutive working days 1-6, consecutive per shift type 1-6, assignments per shift type 0-16,
  identical weekends NO. Only "at most six working days" is in the case text.
- Penalty costs of Table 9.18 (quality measures) are not in our material yet.
- Not checked by the template: no early/late after night, max 6 working days per week,
  minimum 2 type 1 nurses per shift, minimum per shift type, identical weekends.
