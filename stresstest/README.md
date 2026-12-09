# Stresstest RSV-piek (Case E, afdeling A)

Minimumbezetting in `data/input/Shift_system_dpt_A.txt` (regels 5-7) verhoogd, personeel ongewijzigd
(geen `assign`; alleen `./build/roster A` en `./build/roster A improve 1`). Cyclisch rooster gebouwd op 13/13/9.

| run | bezetting | shifts te weinig (van 84) | tekort (diensten) | max assignments geschonden | penalty |
|---|---|---|---|---|---|
| basis (main) | 10/10/7 | 0 | 0 | 0 | 8651 |
| run1 | 12/12/8 | 0 | 0 | 0 | 7721 |
| run4 | 13/13/9 | 11 | 13 | 0 | 7591 |
| run2 | 14/14/10 | 53 | 85 | 0 | 7719 |
| run3 | 16/16/11 | 67 | 225 | 0 | 7743 |

De penalty bevat geen term voor onderbezetting: het tekort staat alleen in Violations_dpt_A.txt.

## run5_combo: RSV-piek (12/12/8) + ziekte

Roster van run1, daarna `sickness_test` (500 runs) en `sickness_test_callin` (200 runs, max 2 calls) uit
`scripts/exact_roster.py` (python 3.11 met numpy). Basis: rij buffer 0.25, afdeling A in
`data/output/analysis/extension_grid.csv` (zelfde 70 verpleegkundigen, 100 runs).

| afwezigheid | onder minimum, geen call-in: basis -> RSV | onder minimum, max 2 calls: basis -> RSV | call-ins/maand: basis -> RSV |
|---|---|---|---|
| 8,57% | 53.8 -> 60.9 % | 0.0 -> 0.22 % | 63.5 -> 76.7 |
| 12% | 66.8 -> 73.6 % | 0.0 -> 3.78 % | 89.5 -> 102.6 |
