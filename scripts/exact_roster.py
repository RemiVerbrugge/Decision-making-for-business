"""Exact monthly roster model (MILP, solved with HiGHS via scipy) for Case E - DMB Group 3.

Used next to the C++ code of the case procedure, as a benchmark and for our own analyses:
  solve_roster(...)   monthly roster for a given staff (same rules as the vertical approach in src/main.cpp)
  solve_hiring(...)   staffing and rostering in one model: how many nurses to hire (Maenhout & Vanhoucke 2013, Omega)
  kpis(...)           the quality measures of the case (section 6.2), in the priority order of the head nurse

Model (one department, 28 days, shifts s = E, L, N; x[n,d,s] = 1 if nurse n works shift s on day d):
  hard   at most one shift per day; leave (preference 100) is never scheduled
         rest time: no early/late after a night (case); sensitivity rest_11h=True: also no early after a late
         (11 h rest, KB 12/06/1987)
         at most 6 working days in every 7 consecutive days (case: at most six working days a week)
         minimum coverage per shift (Case C) and at least TYPE1_MIN type 1 nurses per shift
         12-18 shifts per 28 days, scaled by the employment rate (18 = about 40 h per week, feedback prof)
  objective = penalty costs of table 9.18 (exhibit 5): wishes and leave = Table 20 scores (leave is also hard),
         surplus above the minimum 20 per nurse, fairness 5 per shift away from 17.8 x employment rate,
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
POSTULATED = 40 * 4 / 9              # +-40 h per week (feedback prof): 17.8 shifts of 9 h per 28 days
MIN_F, MAX_F = 12, 18                # agreed bounds (x employment rate)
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


def _build(staff, coverage, n_hire_vars=0, hire_of=None, min_f=MIN_F, max_f=MAX_F, rest_11h=False,
           type1_min=TYPE1_MIN, w_eff=W_SURPLUS, lam=LAMBDA, w_fair=W_FAIR, extra_obj=None, max_deviation=None):
    N = len(staff)
    X = lambda n, d, s: (n * DAYS + d) * SHIFTS + s
    nx = N * DAYS * SHIFTS
    n_over = DAYS * SHIFTS
    nf = 2 * N if w_fair else 0          # fairness: work - 17.8 x rate = plus - minus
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
        lo, hi = round(min_f * st["emp"]), round(max_f * st["emp"])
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
                 w_hire=10000, time_limit=300, return_roster=False):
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
                                            w_eff=0.01, lam=0, w_fair=0)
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
                late_early += a == 1 and b == 0         # 6 h rest: allowed by the case, not by KB 1987
        work = int((r > 0).sum())
        below_min += work < round(MIN_F * st["emp"])
        above_max += work > round(MAX_F * st["emp"])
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
            "5 fairness |shifts - 17.8 x rate|": round(fair, 1),
            "nurses below min / above max": f"{below_min} / {above_max}",
            "rest violations (night -> early/late)": int(rest),
            "late -> early (6 h rest, info)": int(late_early),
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
    """Wage per 9-hour shift by nurse type and shift, week and weekend (table 9.16, via D_Input)."""
    w = {}
    for l in (INPUT / "Wages_table_9_16.csv").read_text().splitlines()[1:]:
        t, sh, wk, we = l.split(",")
        w[(int(t), sh)] = (float(wk), float(we))
    return w


def budget_b():
    return {l.split(",")[0]: float(l.split(",")[1]) for l in (INPUT / "Budget_case_B.csv").read_text().splitlines()[1:]}


def personnel_cost(dept, roster, staff):
    """Yearly personnel cost (EUR). Scheduled: the shifts in the roster x table 9.16, x 365/28.
    Contract: every nurse is paid her contract (17.8 x rate shifts per 28 days) at the average wage of her own shifts."""
    w = wages()
    sched = contract = 0.0
    for n, st in enumerate(staff):
        r = roster[n]
        cost_n = sum(w[(st["type"], "ELN"[c - 1])][1 if d % 7 in (5, 6) else 0] for d, c in enumerate(r) if c)
        shifts = int((r > 0).sum())
        sched += cost_n
        if shifts:
            contract += cost_n / shifts * max(shifts, POSTULATED * st["emp"])
    f = 365 / DAYS
    return {"dept": dept, "scheduled shifts / year": round(sched * f), "contract / year": round(contract * f),
            "budget B": round(budget_b()[dept])}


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
