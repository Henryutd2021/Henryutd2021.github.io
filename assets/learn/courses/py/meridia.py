"""meridia: the planning model that the course "Large-Scale Optimization for Energy Systems" takes apart.

Meridia is a fictional nation of five regions. The model decides what to build (gas, wind and solar plants, stronger links)
before it knows the hours, and then runs the system in each of a few weeks. In matrix form:

    minimize   cx'x + sum over blocks b of  q_b'y_b
    subject to T_b x + W_b y_b >= h_b     for every block b (one week, or one week in one scenario)
               0 <= x <= ux,  y_b >= 0

x is what the blocks share: fix it and every week can be solved on its own.

    from meridia import mini, whole, lp
    m = mini(regions=3, weeks=4)         the data of an instance, small by default
    s = lp(*whole(m))                    the whole model in one piece: s.cost, s.x, s.dual
    b = m.blocks[0]
    r = lp(b.q, b.W, b.h - b.T @ x)      one week for a given plan x: r.cost, r.dual

Units: GW, GWh, million dollars, million tonnes. Then 1 $/MWh is 0.001 M$/GWh, and 1 thousand $/MW is 1 M$/GW.
Every block's cost is already multiplied by the number of weeks it stands for and by its probability.
Data: load("meridia_regions"), load("meridia_links"), load("cost_sheet"), load("island_2025").
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html
"""
import time
from types import SimpleNamespace

import highspy
import numpy as np
import scipy.sparse as sp
from course_tools import load

TECHS = ["gas", "wind", "solar"]
VOLL = 10_000.0                      # $ per MWh of load not served
WEEKS = [30, 3, 16, 42, 23, 49, 10, 36, 26, 6, 45, 13]    # July peak first, then January, April, October ...
HOURS = 168


# ------------------------------------------------------------------------------------------------ the instance
def mini(regions=3, weeks=2, scenarios=1, step=3, co2_price=0.0, gas_price=40.0, shed=True, seed=1):
    """An instance.
    regions: how many (the first 1 to 5), or a list of names. weeks: 1 to 12 representative weeks, each standing for
    52/weeks weeks. step: hours per period (1, 2, 3, 4, 6, 8, 12 or 24). co2_price: $ per tonne. gas_price: $ per MWh made.
    shed: whether load may go unserved at 10,000 $/MWh; without it a plan that is too small has no solution.
    scenarios: 1 (none), a number (random years, drawn with seed), or a list of (load factor, gas price, wind factor,
    probability). A random year has a load factor between 0.85 and 1.25, a gas price between 25 and 65 $/MWh and a wind
    factor between 0.85 and 1.15, each uniform and independent."""
    if HOURS % step:
        raise ValueError("step must divide 168")
    reg, lnk, sheet, year = load("meridia_regions"), load("meridia_links"), load("cost_sheet"), load("island_2025")
    names = list(reg["region"][:regions]) if isinstance(regions, (int, np.integer)) else list(regions)
    at = [reg["region"].index(n) for n in names]
    links = [(names.index(a), names.index(b), lim, fix)
             for a, b, lim, fix in zip(lnk["from"], lnk["to"], lnk["limit"], lnk["fixed"]) if a in names and b in names]
    R, G, L, U, H = len(names), len(TECHS), len(links), len(names) if shed else 0, HOURS // step
    cost = {p: (f, e) for p, f, e in zip(sheet["plant"], sheet["fixed"], sheet["co2"])}
    fixed, co2_gas = {"gas": cost["Mid"][0], "wind": cost["Wind"][0], "solar": cost["Solar"][0]}, cost["Mid"][1]

    # what is decided first: plants by region, then added link limits
    pair = ["%s-%s" % (names[a], names[b]) for a, b, _, _ in links]
    x_names = [g + " " + r for r in names for g in TECHS] + ["link " + p for p in pair]
    cx = np.array([fixed[g] for _ in names for g in TECHS] + [k[3] for k in links])
    most = {"gas": 2.5 * reg["load"][at].sum(), "wind": reg["wind_max"], "solar": reg["solar_max"]}
    ux = np.array([most[g] if g == "gas" else most[g][r] for r in at for g in TECHS] + [10.0] * L)

    if isinstance(scenarios, (int, np.integer)):
        rng = np.random.default_rng(seed)
        S = [(1.0, float(gas_price), 1.0, 1.0)] if scenarios == 1 else [
            (rng.uniform(0.85, 1.25), rng.uniform(25, 65), rng.uniform(0.85, 1.15), 1 / scenarios) for _ in range(scenarios)]
    else:
        S = [tuple(map(float, s)) for s in scenarios]
        if abs(sum(s[3] for s in S) - 1) > 1e-9:
            raise ValueError("the probabilities must add up to 1")

    # one period of W. Columns: made (region by region), unserved, flow forward, flow back
    n1, m1 = R * G + U + 2 * L, R + R * G + 2 * L
    one = sp.lil_matrix((m1, n1))
    for r in range(R):                                      # balance: made + unserved + arriving - leaving >= load
        for g in range(G):
            one[r, r * G + g] = 1.0
            one[R + r * G + g, r * G + g] = -1.0            # capacity: available share x built - made >= 0
        if shed:
            one[r, R * G + r] = 1.0
    for k, (a, b, _, _) in enumerate(links):
        there, back = R * G + U + k, R * G + U + L + k
        one[b, there] = one[a, back] = 1.0
        one[a, there] = one[b, back] = -1.0
        one[R + R * G + k, there] = one[R + R * G + L + k, back] = -1.0      # link: limit + added - flow >= 0
    W = sp.kron(sp.identity(H), one.tocsr(), format="csr")

    mean = lambda a: a.reshape(-1, step).mean(axis=1)       # averages over a period
    blocks, times = [], 52 / weeks
    for s, (k_load, gas, k_wind, prob) in enumerate(S):
        scale = 1e-3 * prob * times * step
        q1 = np.concatenate([np.tile([gas + co2_price * co2_gas, 0.0, 0.0], R), np.full(U, VOLL), np.full(2 * L, 0.01)])
        e1 = np.concatenate([np.tile([co2_gas, 0.0, 0.0], R), np.zeros(U + 2 * L)])
        for w in range(weeks):
            hrs = np.arange(HOURS * WEEKS[w], HOURS * (WEEKS[w] + 1))
            share = np.ones((H, R, G))                      # available share of a plant, by period, region and technology
            h = np.zeros((H, m1))
            for i, r in enumerate(at):
                lag = int(reg["lag"][r])
                h[:, i] = k_load * reg["load"][r] * mean(year["load"][hrs]) / year["load"].mean()
                share[:, i, 1] = np.minimum(1, k_wind * reg["wind"][r] * mean(year["wind"][(hrs - lag) % 8760]) / year["wind"].mean())
                share[:, i, 2] = np.minimum(1, reg["solar"][r] * mean(year["solar"][hrs]) / year["solar"].mean())
            h[:, R + R * G:] = [-k[2] for k in links] * 2
            T = sp.vstack([sp.bmat([[sp.csr_matrix((R, R * G)), sp.csr_matrix((R, L))],
                                    [sp.diags(share[t].ravel()), None],
                                    [None, sp.vstack([sp.identity(L)] * 2)]] if L else
                                   [[sp.csr_matrix((R, R * G))], [sp.diags(share[t].ravel())]]) for t in range(H)], format="csr")
            name = "week %d" % (w + 1) + (", scenario %d" % (s + 1) if len(S) > 1 else "")
            blocks.append(SimpleNamespace(name=name, week=w, scenario=s, prob=prob, q=scale * np.tile(q1, H), W=W, T=T,
                                          h=h.ravel(), co2=scale * np.tile(e1, H)))
    return SimpleNamespace(
        regions=names, techs=TECHS, links=pair, x_names=x_names, cx=cx, ux=ux, blocks=blocks, scenarios=S, periods=H, step=step,
        row_names=["balance " + r for r in names] + [g + " " + r for r in names for g in TECHS]
        + ["link " + p + d for d in (" there", " back") for p in pair],
        col_names=[g + " " + r for r in names for g in TECHS] + (["unserved " + r for r in names] if shed else [])
        + ["flow " + p + d for d in (" there", " back") for p in pair])


def whole(m, cap=None):
    """The model in one piece: c, A, b, ub for lp(). Columns: x first, then the blocks in order.
    cap: million tonnes of CO2 a year; it adds one last row that couples all blocks."""
    B = len(m.blocks)
    A = sp.bmat([[b.T] + [b.W if i == j else None for j in range(B)] for i, b in enumerate(m.blocks)], format="csr")
    h = np.concatenate([b.h for b in m.blocks])
    if cap is not None:
        A = sp.vstack([A, sp.csr_matrix(np.concatenate([np.zeros(len(m.cx))] + [-b.co2 for b in m.blocks]))], format="csr")
        h = np.append(h, -cap)
    c = np.concatenate([m.cx] + [b.q for b in m.blocks])
    return c, A, h, np.concatenate([m.ux, np.full(len(c) - len(m.cx), np.inf)])


# ------------------------------------------------------------------------------------------------ the solvers
def lp(c, A, b, ub=None, lb=0.0, equal=None, integer=None, **options):
    """Minimize c'z subject to A z >= b and lb <= z <= ub, with HiGHS.
    equal: rows that hold with "=" (True or False for each row, or row numbers). integer: the same for columns.
    options are HiGHS options, for example solver="ipm" or time_limit=10.
    Returns an object with status, cost, x, iterations and seconds, and
      for a linear program: dual (one per row, never negative on a ">=" row) and reduced (one per column);
      with integers: bound, gap and nodes;
      when no solution exists: ray, a proof y >= 0 that combines the rows into a contradiction: y @ b is larger than
      anything that y @ A @ z can reach within the limits of z (equal rows may have any sign)."""
    A = sp.csc_matrix(A)
    n, inf = A.shape[1], highspy.kHighsInf
    p = highspy.HighsLp()
    p.num_col_, p.num_row_ = n, A.shape[0]
    p.col_cost_ = np.asarray(c, float)
    p.col_lower_ = np.maximum(np.broadcast_to(np.asarray(lb, float), n), -inf)
    p.col_upper_ = np.minimum(np.broadcast_to(np.asarray(np.inf if ub is None else ub, float), n), inf)
    p.row_lower_ = np.asarray(b, float)
    p.row_upper_ = np.where(_mask(equal, A.shape[0]), p.row_lower_, inf)
    p.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    p.a_matrix_.start_, p.a_matrix_.index_, p.a_matrix_.value_ = A.indptr, A.indices, A.data
    if integer is not None:
        kind = highspy.HighsVarType
        p.integrality_ = [kind.kInteger if i else kind.kContinuous for i in _mask(integer, n)]
    H = highspy.Highs()
    H.setOptionValue("output_flag", False)
    for k, v in options.items():
        if H.setOptionValue(k, v) != highspy.HighsStatus.kOk:
            raise ValueError("HiGHS has no option %s=%r" % (k, v))
    H.passModel(p)
    return _run(H, integer is not None)


def again(s, b=None, c=None, rows=None):
    """Solve s once more after a change, starting from the basis where it stopped (a warm start). b: new right-hand sides,
    c: new costs, rows: (A, b), more rows A z >= b. Returns a new result; s.highs is changed in place."""
    H = s.highs
    if b is not None:
        up = np.array(H.getLp().row_upper_)
        b = np.asarray(b, float)
        for i in np.flatnonzero(b != np.array(H.getLp().row_lower_)):
            H.changeRowBounds(int(i), float(b[i]), float(b[i]) if up[i] < highspy.kHighsInf else highspy.kHighsInf)
    if c is not None:
        c = np.asarray(c, float)
        H.changeColsCost(len(c), np.arange(len(c), dtype=np.int32), c)
    if rows is not None:
        for a, beta in zip(np.atleast_2d(rows[0]), np.atleast_1d(rows[1])):
            j = np.flatnonzero(a)
            H.addRow(float(beta), highspy.kHighsInf, len(j), j.astype(np.int32), np.asarray(a, float)[j])
    return _run(H, len(H.getLp().integrality_) > 0)


def qp(c, d, A, b, ub=None, lb=0.0):
    """Minimize c'z + 1/2 sum of d_j z_j^2 subject to A z >= b and lb <= z <= ub, with Clarabel (interior point).
    d holds one number >= 0 per column. Returns status, cost, x, dual, iterations and seconds. The status "almost optimal"
    means that the method stopped short of its full accuracy: the numbers are there, but check them. Costs and quantities
    of very different size cause it, so choose the units first (million dollars and GW for a planning model)."""
    import clarabel
    c = np.asarray(c, float)
    n = len(c)
    I, lb = sp.identity(n, format="csr"), np.broadcast_to(np.asarray(lb, float), n)
    ub = np.broadcast_to(np.asarray(np.inf if ub is None else ub, float), n)
    low, high = np.isfinite(lb), np.isfinite(ub)
    K = sp.vstack([-sp.csr_matrix(A), -I[low], I[high]], format="csc")
    k = np.concatenate([-np.asarray(b, float), -lb[low], ub[high]])
    opt = clarabel.DefaultSettings()
    opt.verbose = False
    r = clarabel.DefaultSolver(sp.diags(np.broadcast_to(np.asarray(d, float), n), format="csc"), c, K, k,
                               [clarabel.NonnegativeConeT(len(k))], opt).solve()
    names = {"Solved": "optimal", "AlmostSolved": "almost optimal"}
    ok = str(r.status) in names
    return SimpleNamespace(status=names.get(str(r.status), str(r.status).lower()), cost=r.obj_val if ok else None,
                           x=np.array(r.x) if ok else None, dual=np.array(r.z)[:len(b)] if ok else None,
                           iterations=r.iterations, seconds=r.solve_time)


def _mask(which, n):
    """which rows or columns, as True and False: from None, True, a mask or a list of numbers"""
    out = np.zeros(n, bool)
    if which is None or np.size(which) == 0:
        return out
    which = np.asarray(which)
    if which.dtype == bool:
        out[:] = which
    else:
        out[which] = True
    return out


def _run(H, mip):
    t = time.perf_counter()
    H.run()
    out = SimpleNamespace(seconds=time.perf_counter() - t, status=H.modelStatusToString(H.getModelStatus()).lower(),
                          cost=None, x=None, dual=None, reduced=None, ray=None, highs=H)
    info, sol = H.getInfo(), H.getSolution()
    out.iterations = sum(max(getattr(info, k, 0), 0) for k in (
        "simplex_iteration_count", "ipm_iteration_count", "crossover_iteration_count", "pdlp_iteration_count"))
    if info.primal_solution_status == 2 and (mip or out.status == "optimal"):
        out.cost, out.x = info.objective_function_value, np.array(sol.col_value)
        if not mip:
            free = np.array(H.getLp().row_upper_) < highspy.kHighsInf           # "=" rows keep their sign
            dual = np.array(sol.row_dual)
            out.dual, out.reduced = np.where(free, dual, np.maximum(dual, 0.0)), np.array(sol.col_dual)
    if mip:
        out.bound, out.gap, out.nodes = info.mip_dual_bound, info.mip_gap, info.mip_node_count
    elif "infeasible" in out.status:
        out.ray = _ray(H)
    return out


def _ray(H):
    """HiGHS's proof of infeasibility as y >= 0 with a largest entry of 1; None when it has none that checks."""
    has, y = H.getDualRay()[1:]
    if not has:                                             # presolve found it: solve once more without presolve
        keep = [H.getOptionValue(k)[1] for k in ("presolve", "solver")]
        H.setOptionValue("presolve", "off")
        H.setOptionValue("solver", "simplex")
        H.run()
        has, y = H.getDualRay()[1:]
        H.setOptionValue("presolve", keep[0])
        H.setOptionValue("solver", keep[1])
    if not has:
        return None
    p, y = H.getLp(), np.array(y)
    a, inf = p.a_matrix_, highspy.kHighsInf
    A = sp.csc_matrix((a.value_, a.index_, a.start_), shape=(p.num_row_, p.num_col_))
    if a.format_ == highspy.MatrixFormat.kRowwise:
        A = sp.csr_matrix((a.value_, a.index_, a.start_), shape=(p.num_row_, p.num_col_))
    b, low, high, free = map(np.array, (p.row_lower_, p.col_lower_, p.col_upper_, p.row_upper_))
    for v in (y, -y):
        v = np.where(free < inf, v, np.maximum(v, 0.0))
        v = v / max(np.abs(v).max(), 1e-12)
        d = v @ A
        d[np.abs(d) < 1e-9] = 0.0
        if np.any((d > 0) & (high >= inf)) or np.any((d < 0) & (low <= -inf)):
            continue
        reach = d[d > 0] @ high[d > 0] + d[d < 0] @ low[d < 0]
        if v @ b - reach > 1e-9:
            return v
    return None
