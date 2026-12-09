# Scripts for the Case E figures (and Figure 1, Figure 26)

Run from this folder. Data are read from `data/` in the repository root (run of the final pipeline).
Fonts: Arial (Liberation Sans on Linux). PNG at 600 dpi.

| Report figure | Script | Output |
|---|---|---|
| Figure 1 roadmap | `fig1_roadmap.html` + `node shot.js fig1_roadmap.html Figure1_roadmap.png` | Figure1_roadmap.png |
| Figure 26 methodology Case E | `fig26_methodology.html` + `shot.js` | Figure26_methodology_CaseE.png |
| Figure 27 six nurses of C | `fig27_top.html` + `shot.js` -> fig27_top.png; `e1d.py` (roster part) -> FigE1_v4_roster.png; `compose.py` joins both | FigE1_line_to_roster.png |
| Figure 28 four rosters | `e2.py` (uses the Canvas of `make_figures.py`) | FigE2_four_rosters.png |
| Figure 29 weight of the cyclic roster | `e5.py` | FigE5_weight.png |
| Figure 30 reserve x call-ins | `e3.py` (data/output/analysis/extension_grid.csv) | FigE3_buffer_callin.png |
| Figure 31 what changes (chapter 7) | `e6.py` (numbers from the report: Cases C, D, E and Table 12) | Figure31_what_changes.png |
| Figure F.1 roster of department C | `eapp3.py` (includes the checks: minimum staffing, type 1, leave, clauses) | FigE_appendix_roster_C.png |

`e1c.py` is the earlier single-image version of Figure 27 (kept for reference).
