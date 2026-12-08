"""Exact monthly roster model (MILP, solved with HiGHS via scipy) for Case E - DMB Group 3.

Used next to the C++ code of the case procedure, as a benchmark and for our own analyses:
  solve_roster(...)   monthly roster for a given staff (same rules as the vertical approach in src/main.cpp)
  solve_hiring(...)   staffing and rostering in one model: how many nurses to hire (Maenhout & Vanhoucke 2013, Omega)
  kpis(...)           the quality measures of the case (section 6.2), in the priority order of the head nurse

Model (one department, 28 days, shifts s = E, L, N; x[n,d,s] = 1 if nurse n works shift s on day d):
  hard   at most one shift per day; leave (preference 100) is never scheduled
         rest time: no early/late after a night (case) and no early after a late: 11 h rest (Belgian law,
         KB 12/06/1987; group decision 21/11). Sensitivity rest_11h=False: case text only (late -> early allowed)
         at most 6 working days in every 7 consecutive days (case: at most six working days a week)
         minimum coverage per shift (Case C) and at least TYPE1_MIN type 1 nurses per shift
         12-16 shifts per 28 days, scaled by the employment rate (16 = a 36 h week, paid as 36 h: 1 FTE in Case D =
         one 4-on/3-off line, group decision 1 Dec; sensitivities 38 h = 17 and 40 h = 18 shifts, prof: "+-40 hrs")
  objective = penalty costs of table 9.18 (exhibit 5): wishes and leave = Table 20 scores (leave is also hard),
         surplus above the minimum 20 per nurse, fairness 5 per shift away from 16 x employment rate (36 h),
         compliance with the cyclical roster "to be decided" = lam per day that differs (our policy dial)
"""
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

INPUT = Path("data/input")
STEP4 = Path("data/output/step4_template_input")
DAYS, SHIFTS = 28, 3
PREF_COL = {0: 0, 1: 2, 2: 3}         # shift index (E, L, N) -> column in Table 20 (E D L N F)
FREE_COL = 4
TYPE1_MIN = 1
W_SURPLUS, W_FAIR = 20, 5            # table 9.18
WEEK_HOURS = 36                      # full-time week, paid as 36 h (1 FTE in Case D = one 4/3 line); sensitivity: 38 / 40 (prof: "+-40 hrs")
POSTULATED = WEEK_HOURS * 4 / 9      # 16 shifts of 9 h per 28 days for a full-time nurse
MIN_F, MAX_F = 12, 16                # agreed bounds (x employment rate); 16 = 36 h x 4 / 9
DAY_RATE_FROM_12 = True                 # 12:00-21:00 shift (C) at the day rate, as Case C and D in the report (classification in 4.4)
OVERHEAD = 180000                    # shift overhead per department per year: 3 shift types x EUR 60,000 (C_Input B9);
                                     # counted against budget B (group decision 1 Dec), as in Case D


def _round(x):
    """Round half up (as lround in the C++ code), so both codes give the same minimum / maximum per nurse."""
    import math
    return int(math.floor(x + 0.5))
LAMBDA = 1.0                         # compliance with the cyclical roster: "to be decided" (default, see policy dial)


def load(dept, personnel_folder=STEP4):
    """Staff of a department: personnel numbers, preferences, employment, type and cyclic pattern."""
    staff = []
    for l in (personnel_folder / f"Personnel_dpt_{dept}.txt").read_text().splitlines():
        f = l.split("\t")
        staff.append({"nurse": f[0], "pref": list(map(int, f[1:141])), "emp": float(f[141]), "type": int(f[142])})
    cyc = (personnel_folder / f"Cyclic_roster_dpt_{dept}.txt").read_text().split("\n")[1:]
    for n, l in enumerate(x for x in cyc if x.strip()):
        staff[n]["cyclic"] = [int(v) for v in l.split()]       # 0 = off, 1 = E, 2 = L, 3 = N
    v = list(map(int, (INPUT / f"Shift_system_dpt_{dept}.txt").read_text().split()))
    minimum = v[2 + v[0]:2 + 2 * v[0]]
    cyclical = list(map(int, (INPUT / f"Cyclic_coverage_dpt_{dept}.txt").read_text().split()))
    return staff, minimum, cyclical


def current_staff(dept):
    """Current nurses only (Table 20 preferences), without the hires of step 3."""
    staff = []
    for l in (INPUT / f"Nurses_dpt_{dept}.txt").read_text().splitlines():
        f = l.split("\t")
        staff.append({"nurse": f[0], "pref": list(map(int, f[1:141])), "emp": float(f[141]), "type": int(f[142]),
                      "cyclic": None})
    return staff


class _Model:
    """Builds the constraint matrix row by row."""

    def __init__(self, n_vars):
        self.rows, self.lb, self.ub = [], [], []
        self.n = n_vars

    def add(self, coefs, lo, hi):
        self.rows.append(coefs)
        self.lb.append(lo)
        self.ub.append(hi)

    def matrix(self):
        A = lil_matrix((len(self.rows), self.n))
        for r, coefs in enumerate(self.rows):
            for j, a in coefs.items():
                A[r, j] = a
        return A.tocsr()


def _deviation(staff, X):
    """Days that differ from the cyclic roster, as a linear expression: const + sum coefs * x.
    Cyclic working day: 1 - x[cyclic shift]; cyclic day off: sum over shifts of x."""
    coefs, const = {}, 0
    for n, st in enumerate(staff):
        if st.get("cyclic") is None:
            continue
        for d in range(DAYS):
            cy = st["cyclic"][d]
            if cy:
                const += 1
                coefs[X(n, d, cy - 1)] = coefs.get(X(n, d, cy - 1), 0) - 1
            else:
                for s in range(SHIFTS):
                    coefs[X(n, d, s)] = coefs.get(X(n, d, s), 0) + 1
    return coefs, const


def _build(staff, coverage, n_hire_vars=0, hire_of=None, min_f=MIN_F, max_f=MAX_F, rest_11h=True,
           type1_min=TYPE1_MIN, w_eff=W_SURPLUS, lam=LAMBDA, w_fair=W_FAIR, extra_obj=None, max_deviation=None):
    N = len(staff)
    X = lambda n, d, s: (n * DAYS + d) * SHIFTS + s
    nx = N * DAYS * SHIFTS
    n_over = DAYS * SHIFTS
    nf = 2 * N if w_fair else 0          # fairness: work - postulated x rate = plus - minus
    nv = nx + n_over + n_hire_vars + nf
    f0 = nx + n_over + n_hire_vars
    c = np.zeros(nv)
    ub = np.ones(nv)
    ub[nx:nx + n_over] = np.inf
    ub[f0:] = np.inf
    m = _Model(nv)
    for n, st in enumerate(staff):
        p = st["pref"]
        for d in range(DAYS):
            for s in range(SHIFTS):
                pw, pf = p[d * 5 + PREF_COL[s]], p[d * 5 + FREE_COL]
                c[X(n, d, s)] = pw - pf          # working instead of a day off (constant sum of pf added later)
                if pw >= 100:
                    ub[X(n, d, s)] = 0           # leave is always granted
            m.add({X(n, d, s): 1 for s in range(SHIFTS)}, 0, 1)
        for d in range(DAYS - 1):                # rest time
            m.add({X(n, d, 2): 1, X(n, d + 1, 0): 1}, 0, 1)
            m.add({X(n, d, 2): 1, X(n, d + 1, 1): 1}, 0, 1)
            if rest_11h:
                m.add({X(n, d, 1): 1, X(n, d + 1, 0): 1}, 0, 1)
        for d in range(DAYS - 6):                # at most 6 working days in 7 consecutive days
            m.add({X(n, d + k, s): 1 for k in range(7) for s in range(SHIFTS)}, 0, 6)
        total = {X(n, d, s): 1 for d in range(DAYS) for s in range(SHIFTS)}
        lo, hi = _round(min_f * st["emp"]), _round(max_f * st["emp"])
        if hire_of is not None and hire_of[n] is not None:   # candidate hire: works only if hired
            h = nx + n_over + hire_of[n]
            m.add({**total, h: -hi}, -np.inf, 0)
            m.add({**total, h: -lo}, 0, np.inf)
        else:
            m.add(total, lo, hi)
        if w_fair:
            m.add({**total, f0 + 2 * n: -1, f0 + 2 * n + 1: 1}, POSTULATED * st["emp"], POSTULATED * st["emp"])
            c[f0 + 2 * n] = c[f0 + 2 * n + 1] = w_fair
    for d in range(DAYS):
        for s in range(SHIFTS):
            o = nx + d * SHIFTS + s
            m.add({**{X(n, d, s): 1 for n in range(N)}, o: -1}, coverage[s], coverage[s])   # over = scheduled - req
            c[o] = w_eff
            m.add({X(n, d, s): 1 for n in range(N) if staff[n]["type"] == 1}, type1_min, np.inf)
    dev, dev_const = _deviation(staff, X)
    for j, a in dev.items():                 # compliance with the cyclical roster, weight lam
        c[j] += lam * a
    if max_deviation is not None:            # policy dial as a constraint: at most K days that differ
        m.add(dev, -np.inf, max_deviation - dev_const)
    if extra_obj:
        for j, a in extra_obj.items():
            c[j] += a
    integrality = np.r_[np.ones(nx), np.zeros(n_over), np.ones(n_hire_vars), np.zeros(nf)]
    return c, m, ub, integrality, X, nx, n_over


def _roster(x, N, X):
    """Decode x into codes per nurse and day: 0 = off, 1 = E, 2 = L, 3 = N."""
    r = np.zeros((N, DAYS), dtype=int)
    for n in range(N):
        for d in range(DAYS):
            for s in range(SHIFTS):
                if x[X(n, d, s)] > 0.5:
                    r[n, d] = s + 1
    return r


def solve_roster(dept, staff=None, coverage="minimum", time_limit=120, **kw):
    """Monthly roster for the staff of step 4 (current nurses + hires of step 3)."""
    st, minimum, cyclical = load(dept)
    staff = staff or st
    cov = minimum if coverage == "minimum" else cyclical
    c, m, ub, integ, X, nx, n_over = _build(staff, cov, **kw)
    res = milp(c, constraints=LinearConstraint(m.matrix(), m.lb, m.ub), integrality=integ,
               bounds=Bounds(0, ub), options={"time_limit": time_limit, "mip_rel_gap": 1e-4})
    if res.x is None:
        raise RuntimeError(res.message)
    return _roster(res.x, len(staff), X), staff, res


def solve_hiring(dept, coverage="cyclical", max_f=MAX_F, type1_min=2, buffer=None, candidates=((1.0, 1, 8), (1.0, 2, 45), (0.75, 2, 10), (0.5, 2, 10)),
                 w_hire=10000, time_limit=300, return_roster=False, rest_11h=True):
    """Staffing and rostering in one model. Candidates: (employment rate, type, how many) with preference 5 everywhere.
    Objective: hired FTE first (weight w_hire per FTE), then preferences. Coverage = cyclical level and 2 type 1 per
    shift (after the buffer, as Case D and Giano's budget)."""
    _, minimum, cyclical = load(dept)
    staff = current_staff(dept)
    n_cur = len(staff)
    hire_of = [None] * n_cur
    k = 0
    for emp, typ, count in candidates:
        for _ in range(count):
            staff.append({"nurse": f"cand{k}", "pref": [5] * 140, "emp": emp, "type": typ, "cyclic": None})
            hire_of.append(k)
            k += 1
    import math
    if buffer is not None:   # coverage = minimum (Case C) raised by a buffer, rounded up per shift (as in Case D)
        cov = [math.ceil(v * (1 + buffer) - 1e-9) for v in minimum]
        type1_min = math.ceil(1 * (1 + buffer) - 1e-9)
    else:
        cov = cyclical if coverage == "cyclical" else minimum
    extra = {}
    c, m, ub, integ, X, nx, n_over = _build(staff, cov, n_hire_vars=k, hire_of=hire_of, max_f=max_f, type1_min=type1_min,
                                            w_eff=0.01, lam=0, w_fair=0, rest_11h=rest_11h)
    for j in range(k):
        c[nx + n_over + j] = w_hire * staff[n_cur + j]["emp"]
    res = milp(c, constraints=LinearConstraint(m.matrix(), m.lb, m.ub), integrality=integ,
               bounds=Bounds(0, ub), options={"time_limit": time_limit, "mip_rel_gap": 1e-3})
    if res.x is None:
        raise RuntimeError(res.message)
    hired = [staff[n_cur + j] for j in range(k) if res.x[nx + n_over + j] > 0.5]
    keep = list(range(n_cur)) + [n_cur + j for j in range(k) if res.x[nx + n_over + j] > 0.5]
    roster = _roster(res.x, len(staff), X)[keep]
    out = {"dept": dept, "hires": len(hired), "hired FTE": sum(h["emp"] for h in hired),
           "type 1 hires": sum(h["type"] == 1 for h in hired), "coverage E/L/N": "/".join(map(str, cov)),
           "status": res.message.split(".")[0]}
    if return_roster:
        return out, roster, [staff[i] for i in keep]
    return out


def write_hire_plan(dept, buffer=0.25, max_f=MAX_F, time_limit=300, folder=Path("data/output/step3_hiring")):
    """Advised staffing -> input for the C++ pipeline. Runs the integrated model (current staff + as few hires as
    possible, minimum coverage + buffer) and writes Hire_plan_dpt_X.txt: one line per hire, "type employment".
    ./build/roster X assign 4 plan places these hires on the open lines of Giano's budget (step 3 PLAN)."""
    out, roster, staff = solve_hiring(dept, buffer=buffer, max_f=max_f, time_limit=time_limit, return_roster=True)
    hires = [st for st in staff if st["nurse"].startswith("cand")]
    hires.sort(key=lambda h: (h["type"], -h["emp"]))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"Hire_plan_dpt_{dept}.txt").write_text("".join(f"{h['type']}\t{h['emp']:.2f}\n" for h in hires))
    return out


def kpis(dept, roster, staff, label, lam=LAMBDA):
    """Quality of a monthly roster: the measures of the case (6.2) and the total penalty of table 9.18."""
    _, minimum, _ = load(dept)
    N = len(staff)
    cov = np.zeros((DAYS, SHIFTS), dtype=int)
    cov1 = np.zeros((DAYS, SHIFTS), dtype=int)
    pref = leave = deviation = below_min = above_max = rest = late_early = stretch = fair = 0
    for n, st in enumerate(staff):
        p, r = st["pref"], roster[n]
        for d in range(DAYS):
            code = r[d]
            col = FREE_COL if code == 0 else PREF_COL[code - 1]
            pref += p[d * 5 + col]
            if code:
                cov[d, code - 1] += 1
                cov1[d, code - 1] += st["type"] == 1
                leave += p[d * 5 + col] >= 100
            if st.get("cyclic") is not None:
                deviation += code != st["cyclic"][d]
            if d + 1 < DAYS and code and r[d + 1]:
                a, b = code - 1, r[d + 1] - 1
                rest += a == 2 and b in (0, 1)          # case: no early/late after a night
                late_early += a == 1 and b == 0         # 6 h rest: forbidden by KB 1987 (our base rule)
        work = int((r > 0).sum())
        below_min += work < _round(MIN_F * st["emp"])
        above_max += work > _round(MAX_F * st["emp"])
        fair += abs(work - POSTULATED * st["emp"])
        stretch += any((r[d:d + 7] > 0).sum() > 6 for d in range(DAYS - 6))
    req = np.array(minimum)
    surplus = int(np.maximum(cov - np.array(minimum), 0).sum())
    total = pref + W_SURPLUS * surplus + lam * deviation + W_FAIR * fair
    return {"method": label,
            "TOTAL penalty table 9.18": round(total),
            "1 under-staffed shifts": int(np.maximum(req - cov, 0).sum()),
            "1 type-1 short": int((cov1 < TYPE1_MIN).sum()),
            "2 preference score": int(pref),
            "2 shifts on leave": int(leave),
            "3 shifts above minimum": int(np.maximum(cov - req, 0).sum()),
            "4 deviations from cyclic roster": int(deviation),
            "5 fairness |shifts - postulated x rate|": round(fair, 1),
            "nurses below min / above max": f"{below_min} / {above_max}",
            "rest violations (night -> early/late)": int(rest),
            "late -> early (6 h rest)": int(late_early),
            ">6 days in 7": int(stretch)}


def read_roster(path, staff):
    """Read a Monthly_Roster file of the C++ program (codes 0..3 in our numbering) in the order of staff."""
    rows = {}
    for l in Path(path).read_text().splitlines():
        f = l.split("\t")
        rows[f[0]] = [int(v) for v in f[1:29]]
    return np.array([rows[st["nurse"]] for st in staff])


def fairness(dept, roster, staff, label):
    """Distribution of satisfaction (Karsu & Morton 2015; thresholds after Maenhout & Vanhoucke 2013).

    Per current nurse: realized average daily preference vs her own average preference over the options she can take
    (no leave). Demotivated if realized > own average, retention risk if realized > 1.5 x own average.
    Newcomers (hired, preference 5 everywhere) vs current nurses: nights and weekend shifts per FTE."""
    dem = ret = 0
    worst = 0.0
    load_ = {"current": [0.0, 0.0, 0.0], "hired": [0.0, 0.0, 0.0]}     # FTE, nights, weekend shifts
    for n, st in enumerate(staff):
        r, p = roster[n], st["pref"]
        hired = all(v == 5 for v in p)
        g = load_["hired" if hired else "current"]
        g[0] += st["emp"]
        g[1] += int((r == 3).sum())
        g[2] += sum(1 for d in range(DAYS) if d % 7 in (5, 6) and r[d] > 0)
        if hired:
            continue
        real, own = [], []
        for d in range(DAYS):
            opts = [p[d * 5 + c] for c in (0, 2, 3, 4) if p[d * 5 + c] < 100]
            own.append(sum(opts) / len(opts))
            code = r[d]
            real.append(p[d * 5 + (FREE_COL if code == 0 else PREF_COL[code - 1])])
        a, b = sum(real) / DAYS, sum(own) / DAYS
        dem += a > b
        ret += a > 1.5 * b
        worst = max(worst, a / b)
    out = {"method": label, "demotivated (current)": dem, "retention risk (current)": ret,
           "worst ratio realized/own": round(worst, 2)}
    for k, (fte, nights, wk) in load_.items():
        if fte:
            out[f"nights per FTE ({k})"] = round(nights / fte, 1)
            out[f"weekend shifts per FTE ({k})"] = round(wk / fte, 1)
    return out


def wages():
    """Wage per 9-hour shift by nurse type and shift (E, D, L, N), week and weekend (table 9.16, via D_Input)."""
    w = {}
    for l in (INPUT / "Wages_table_9_16.csv").read_text().splitlines()[1:]:
        t, sh, wk, we = l.split(",")
        w[(int(t), sh)] = (float(wk), float(we))
    return w


def wage_shifts(dept):
    """Table 9.16 shift name per roster code 1..3, from the start hours in Shift_system_dpt_X.txt:
    start < 9 -> early, 9-14 -> day (if DAY_RATE_FROM_12), 15-20 -> late, else night. The 12:00-21:00 shift of C
    is paid at the DAY rate, as Case C and D in the report; set DAY_RATE_FROM_12 = False for the late-rate variant (+EUR 80k a year)."""
    v = list(map(int, (INPUT / f"Shift_system_dpt_{dept}.txt").read_text().split()))
    starts = v[2:2 + v[0]]
    return ["E" if h < 9 else "D" if (h < 15 and DAY_RATE_FROM_12) else "L" if h < 21 else "N" for h in starts]


def budget_b():
    return {l.split(",")[0]: float(l.split(",")[1]) for l in (INPUT / "Budget_case_B.csv").read_text().splitlines()[1:]}


def personnel_cost(dept, roster, staff):
    """Yearly personnel cost (EUR). Scheduled: the shifts in the roster x table 9.16, x 365/28.
    Contract: every nurse is paid her contract (POSTULATED x rate shifts per 28 days) at the average wage of her own shifts.
    Total = contract + shift overhead (OVERHEAD per department), compared with budget B (group decision 1 Dec)."""
    w = wages()
    names = wage_shifts(dept)
    sched = contract = 0.0
    for n, st in enumerate(staff):
        r = roster[n]
        cost_n = sum(w[(st["type"], names[c - 1])][1 if d % 7 in (5, 6) else 0] for d, c in enumerate(r) if c)
        shifts = int((r > 0).sum())
        sched += cost_n
        if shifts:
            contract += cost_n / shifts * max(shifts, POSTULATED * st["emp"])
    f = 365 / DAYS
    return {"dept": dept, "scheduled shifts / year": round(sched * f), "contract / year": round(contract * f),
            "overhead / year": OVERHEAD, "total incl. overhead / year": round(contract * f) + OVERHEAD,
            "budget B": round(budget_b()[dept]), "margin incl. overhead": round(budget_b()[dept] - contract * f - OVERHEAD)}


def sickness_test(dept, roster, staff, absence=0.0857, runs=500, seed=1):
    """Buffer test (prof: "you'll only know when solving case E"): every scheduled shift is lost with probability
    `absence` (Securex 2024: 8.57% sickness on an average working day), without rescheduling. Returns the share of
    shift-days below the minimum coverage and the average number of missing nurses per month."""
    _, minimum, _ = load(dept)
    rng = np.random.default_rng(seed)
    work = (roster > 0)
    below = missing = 0
    for _ in range(runs):
        present = work & (rng.random(roster.shape) >= absence)
        for d in range(DAYS):
            for s in range(SHIFTS):
                c = int((present[:, d] & (roster[:, d] == s + 1)).sum())
                if c < minimum[s]:
                    below += 1
                    missing += minimum[s] - c
    return {"dept": dept, "shift-days below minimum (%)": round(100 * below / (runs * DAYS * SHIFTS), 1),
            "missing nurses per month": round(missing / runs, 1)}


def sickness_test_callin(dept, roster, staff, absence=0.0857, runs=200, seed=1, rest_11h=True, max_calls=2, accept=1.0):
    """Buffer test WITH call-in. The monthly roster schedules the minimum; the buffer sits in the contract hours that are
    not scheduled (nurses below POSTULATED x rate shifts). Every scheduled shift is lost with probability `absence`; day by day,
    each shift below the minimum is filled by calling in a nurse who is off that day and may legally work it:
    no leave (preference < 100), rest time (no E/L after N, no E after L when rest_11h), at most 6 days in 7, at most
    MAX_F x rate shifts, at most max_calls call-ins per nurse per month (protects the days off of the nurses).
    Among those, the nurse with the fewest shifts compared with her contract is called first.
    accept < 1: a nurse may refuse. Each nurse who is asked says yes with probability `accept`; after a no the next
    candidate is asked, and she is not asked again that day. max_calls counts the call-ins she accepted.
    Returns the shift-days still below the minimum (%), the call-ins per month and the phone calls per month."""
    _, minimum, _ = load(dept)
    rng = np.random.default_rng(seed)
    N = len(staff)
    maxs = [_round(MAX_F * st["emp"]) for st in staff]
    below = calls = asked = 0
    rng2 = np.random.default_rng(seed + 1)                # separate stream: results for accept = 1 do not change

    def ok(r, n, d, code):
        if r[n, d] or staff[n]["pref"][d * 5 + PREF_COL[code - 1]] >= 100 or (r[n] > 0).sum() >= maxs[n]:
            return False
        prev, nxt = (r[n, d - 1] if d else 0), (r[n, d + 1] if d + 1 < DAYS else 0)
        if prev == 3 and code in (1, 2) or code == 3 and nxt in (1, 2):
            return False
        if rest_11h and (prev == 2 and code == 1 or code == 2 and nxt == 1):
            return False
        r[n, d] = code
        bad = any((r[n, a:a + 7] > 0).sum() > 6 for a in range(max(0, d - 6), min(d, DAYS - 7) + 1))
        r[n, d] = 0
        return not bad

    for _ in range(runs):
        r = roster.copy()
        called = np.zeros(N, dtype=int)
        sick = (r > 0) & (rng.random(r.shape) < absence)
        for d in range(DAYS):
            r[sick[:, d], d] = 0
            refused = set()
            for s in (3, 1, 2):                           # nights first, as in the vertical approach
                while (r[:, d] == s).sum() < minimum[s - 1]:
                    cand = [n for n in range(N) if not sick[n, d] and n not in refused and called[n] < max_calls
                            and ok(r, n, d, s)]
                    if not cand:
                        below += 1
                        break
                    n = min(cand, key=lambda n: (r[n] > 0).sum() - POSTULATED * staff[n]["emp"])
                    asked += 1
                    if accept < 1 and rng2.random() >= accept:
                        refused.add(n)
                        continue
                    r[n, d] = s
                    called[n] += 1
                    calls += 1
    return {"dept": dept, "shift-days below minimum after call-in (%)": round(100 * below / (runs * DAYS * SHIFTS), 2),
            "call-ins per month": round(calls / runs, 1), "phone calls per month": round(asked / runs, 1)}


def release_capacity(dept, buffer=0.25, max_f=MAX_F, time_limit=300,
                     candidates=((1.0, 1, 8), (1.0, 2, 45), (0.75, 2, 10), (0.5, 2, 10))):
    """How many current nurses could a department release (e.g. a permanent transfer to another department) without
    hiring more? Same model as solve_hiring, but every current nurse also gets a 'stays' variable.
    Lexicographic: first the minimum hired FTE H* (solve_hiring); then, with at most H* hired FTE, as few staying FTE
    as possible. So a release never costs an extra hire."""
    import math
    _, minimum, _ = load(dept)
    staff = current_staff(dept)
    n_cur = len(staff)
    k = 0
    for emp, typ, count in candidates:
        for _ in range(count):
            staff.append({"nurse": f"cand{k}", "pref": [5] * 140, "emp": emp, "type": typ, "cyclic": None})
            k += 1
    hire_of = list(range(len(staff)))                    # variable per person: stays (current) / hired (candidate)
    cov = [math.ceil(v * (1 + buffer) - 1e-9) for v in minimum]
    type1_min = math.ceil(1 * (1 + buffer) - 1e-9)
    c, m, ub, integ, X, nx, n_over = _build(staff, cov, n_hire_vars=len(staff), hire_of=hire_of, max_f=max_f,
                                            type1_min=type1_min, w_eff=0.01, lam=0, w_fair=0)
    h_star = solve_hiring(dept, buffer=buffer, max_f=max_f, time_limit=time_limit, candidates=candidates)["hired FTE"]
    for j, st in enumerate(staff):
        c[nx + n_over + j] = 10000 * st["emp"] if j < n_cur else 0
    m.add({nx + n_over + j: staff[j]["emp"] for j in range(n_cur, len(staff))}, 0, h_star + 1e-6)
    res = milp(c, constraints=LinearConstraint(m.matrix(), m.lb, m.ub), integrality=integ,
               bounds=Bounds(0, ub), options={"time_limit": time_limit, "mip_rel_gap": 1e-3})
    if res.x is None:
        raise RuntimeError(res.message)
    y = res.x[nx + n_over: nx + n_over + len(staff)] > 0.5
    released = [staff[j] for j in range(n_cur) if not y[j]]
    hired = [staff[j] for j in range(n_cur, len(staff)) if y[j]]
    return {"dept": dept, "hires": len(hired), "hired FTE": sum(h["emp"] for h in hired),
            "released": len(released), "released FTE": sum(r["emp"] for r in released),
            "released type 1 / type 2": f"{sum(r['type'] == 1 for r in released)} / {sum(r['type'] == 2 for r in released)}",
            "released nurses": " ".join(r["nurse"] for r in released), "status": res.message.split(".")[0]}


def margin(dept, roster, staff):
    """Unscheduled contract time in the monthly roster = the reserve of Case D made concrete.
    Per nurse: contract shifts (POSTULATED x rate) - scheduled shifts, never below 0. Returned per department:
    shifts per month, per nurse per month, and the yearly value at the department's average wage per shift."""
    c = personnel_cost(dept, roster, staff)
    free = sum(max(0.0, POSTULATED * st["emp"] - int((roster[n] > 0).sum())) for n, st in enumerate(staff))
    sched = int((roster > 0).sum())
    return {"dept": dept, "nurses": len(staff), "scheduled shifts / month": sched,
            "contract shifts / month": round(sum(POSTULATED * st["emp"] for st in staff), 1),
            "unscheduled shifts / month": round(free, 1), "per nurse / month": round(free / len(staff), 2),
            "unscheduled (% of contract)": round(100 * free / sum(POSTULATED * st["emp"] for st in staff), 1),
            "value / year (EUR)": c["contract / year"] - c["scheduled shifts / year"]}


def weekend_fairness(dept, roster, staff, label):
    """Weekend days worked per nurse (Sat/Sun, days 5-6 of each week): distribution over the team.
    Spread = max - min; Gini over the nurses (0 = everyone the same)."""
    wk = np.array([sum(1 for d in range(DAYS) if d % 7 in (5, 6) and roster[n][d] > 0) for n in range(len(staff))], dtype=float)
    per_fte = wk / np.array([st["emp"] for st in staff])
    srt = np.sort(wk)
    n = len(wk)
    gini = 0.0 if wk.sum() == 0 else (2 * np.sum((np.arange(1, n + 1)) * srt) / (n * srt.sum()) - (n + 1) / n)
    return {"dept": dept, "method": label, "weekend days: min": int(wk.min()), "mean": round(wk.mean(), 1),
            "max": int(wk.max()), "nurses with 0": int((wk == 0).sum()), "nurses with >= 4": int((wk >= 4).sum()),
            "max - min": int(wk.max() - wk.min()), "Gini": round(float(gini), 2), "per FTE (mean)": round(per_fte.mean(), 1)}
