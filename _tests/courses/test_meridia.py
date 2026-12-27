"""Tests of assets/learn/courses/py/meridia.py, the planning model of the course on large-scale optimization.

uv run --no-project --python 3.14 --with-requirements ../../scripts/course_cells_requirements.txt python _tests/courses/test_meridia.py
(from the site folder; it takes about half a minute)"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "..", "assets", "learn", "courses")
sys.path.insert(0, os.path.join(BASE, "py"))
import course_tools   # noqa: E402


def table(name):
    with open(os.path.join(BASE, "data", name + ".json"), encoding="utf8") as f:
        return json.load(f)


course_tools._table = table
import cvxpy as cp   # noqa: E402
import numpy as np   # noqa: E402
from meridia import WEEKS, again, lp, mini, qp, whole   # noqa: E402

close = lambda a, b, tol=1e-6: abs(a - b) <= tol * max(1, abs(b))
done = []


def test(f):
    f()
    done.append(f.__name__)
    print("ok  ", f.__name__)


def parts(m, z):
    """the plan and the operation of each block"""
    n = len(m.cx)
    return z[:n], np.split(z[n:], len(m.blocks))


@test
def the_matrix_is_the_model():
    """the same model written hour by hour, straight from the data, has the same cost"""
    reg, lnk, sheet, year = (table(n)["columns"] for n in ("meridia_regions", "meridia_links", "cost_sheet", "island_2025"))
    R, weeks, step = 4, 2, 6
    names = reg["region"][:R]
    fix = dict(zip(sheet["plant"], sheet["fixed"]))
    load, wind, solar = (np.array(year[k]) for k in ("load", "wind", "solar"))
    links = [k for k in range(len(lnk["from"])) if lnk["from"][k] in names and lnk["to"][k] in names]
    gas, win, sun = (cp.Variable(R, nonneg=True) for _ in range(3))
    more = cp.Variable(len(links), nonneg=True)
    cost = 1.0 * (fix["Mid"] * cp.sum(gas) + fix["Wind"] * cp.sum(win) + fix["Solar"] * cp.sum(sun))
    cost += sum(lnk["fixed"][k] * more[i] for i, k in enumerate(links))
    con = [win <= np.array(reg["wind_max"][:R]), sun <= np.array(reg["solar_max"][:R]), more <= 10]
    for w in range(weeks):
        for t in range(168 // step):
            hrs = [168 * WEEKS[w] + t * step + i for i in range(step)]
            g, ww, ss, short = (cp.Variable(R, nonneg=True) for _ in range(4))
            f = cp.Variable(len(links))
            net = [0] * R
            for i, k in enumerate(links):
                net[names.index(lnk["to"][k])] += f[i]
                net[names.index(lnk["from"][k])] -= f[i]
            for r in range(R):
                need = reg["load"][r] * np.mean([load[h] for h in hrs]) / load.mean()
                cw = min(1, reg["wind"][r] * np.mean([wind[(h - int(reg["lag"][r])) % 8760] for h in hrs]) / wind.mean())
                cs = min(1, reg["solar"][r] * np.mean([solar[h] for h in hrs]) / solar.mean())
                con += [g[r] + ww[r] + ss[r] + short[r] + net[r] >= need, g[r] <= gas[r], ww[r] <= cw * win[r], ss[r] <= cs * sun[r]]
            con += [cp.abs(f) <= np.array([lnk["limit"][k] for k in links]) + more]
            cost += 52 / weeks * step / 1000 * (40 * cp.sum(g) + 10_000 * cp.sum(short) + 0.01 * cp.norm1(f))
    p = cp.Problem(cp.Minimize(cost), con)
    p.solve(solver=cp.HIGHS)
    s = lp(*whole(mini(R, weeks, step=step)))
    assert close(s.cost, p.value, 1e-6), (s.cost, p.value)


@test
def duality_and_reduced_costs():
    m = mini(3, 2, co2_price=50)
    c, A, b, ub = whole(m)
    s = lp(c, A, b, ub)
    full = np.isfinite(ub)
    assert s.status == "optimal" and s.dual.min() >= 0 and np.all(A @ s.x >= b - 1e-6)
    d = c - A.T @ s.dual
    assert np.allclose(d, s.reduced, atol=1e-7)
    assert close(b @ s.dual + np.minimum(d[full], 0) @ ub[full], s.cost, 1e-8)


@test
def one_block_at_a_time():
    """at the optimal plan the blocks, solved alone, give back the total cost"""
    m = mini(3, 3)
    s = lp(*whole(m))
    x, _ = parts(m, s.x)
    assert close(m.cx @ x + sum(lp(b.q, b.W, b.h - b.T @ x).cost for b in m.blocks), s.cost)


@test
def a_plan_that_is_too_small_has_a_proof():
    m = mini(3, 2, shed=False)
    b = m.blocks[0]
    x = np.zeros(len(m.cx))
    for x in (np.zeros(len(m.cx)), 0.8 * lp(*whole(m)).x[:len(m.cx)]):
        r = lp(b.q, b.W, b.h - b.T @ x)
        assert r.status == "infeasible" and r.ray is not None
        assert r.ray.min() >= 0 and (r.ray @ b.W).max() < 1e-9 and r.ray @ (b.h - b.T @ x) > 1e-6
    # with limits on the variables too
    r = lp([1, 1], [[1, 1]], [150], ub=[100, 30])
    assert r.status == "infeasible" and np.allclose(r.ray, [1])


@test
def benders_finds_the_plan():
    """cuts from duals and, without load shedding, from rays"""
    for shed in (True, False):
        m = mini(2, 2, shed=shed)
        best, n, B = lp(*whole(m)).cost, len(m.cx), len(m.blocks)
        rows, rhs, low, high = [], [], 0, np.inf
        for k in range(200):
            s = lp(np.r_[m.cx, np.ones(B)], np.array(rows or [np.zeros(n + B)]), rhs or [0], np.r_[m.ux, np.full(B, np.inf)])
            x, low, cost = s.x[:n], s.cost, m.cx @ s.x[:n]
            for i, b in enumerate(m.blocks):
                r = lp(b.q, b.W, b.h - b.T @ x)
                y = r.dual if r.status == "optimal" else r.ray
                rows.append(np.r_[y @ b.T, (np.arange(B) == i) * (r.status == "optimal")])
                rhs.append(y @ b.h)
                cost += r.cost if r.status == "optimal" else np.inf
            high = min(high, cost)
            assert low <= best * (1 + 1e-7) and high >= best * (1 - 1e-7)
            if high - low < 1e-6 * high:
                break
        assert close(high, best, 1e-5), (shed, k, low, high, best)


@test
def regions_as_columns():
    """five regions on their own share a CO2 cap: column generation ends at the cost of the whole model"""
    alone = [mini([r], 1, step=6) for r in ("Capital", "Plains", "Coast", "Ridge", "Highlands")]
    cap = 0.75 * sum(sum(b.co2 @ y for b, y in zip(m.blocks, parts(m, lp(*whole(m)).x)[1])) for m in alone)
    big = [whole(m) for m in alone]
    co2 = [np.concatenate([np.zeros(len(m.cx))] + [b.co2 for b in m.blocks]) for m in alone]
    import scipy.sparse as sp
    A = sp.vstack([sp.block_diag([w[1] for w in big]), sp.csr_matrix(-np.concatenate(co2))])
    truth = lp(np.concatenate([w[0] for w in big]), A, np.append(np.concatenate([w[2] for w in big]), -cap),
               np.concatenate([w[3] for w in big])).cost
    cols = [(r, w[0] @ z, e @ z) for lam in (0, 500) for r, (w, e) in enumerate(zip(big, co2)) for z in [lp(w[0] + lam * e, *w[1:]).x]]
    for _ in range(100):
        M = np.array([[float(r == i) for r, _, _ in cols] for i in range(5)] + [[-e for _, _, e in cols]])
        s = lp([k for _, k, _ in cols], M, [1] * 5 + [-cap], equal=range(5))
        assert s.status == "optimal"
        new = 0
        for r, (w, e) in enumerate(zip(big, co2)):
            z = lp(w[0] + s.dual[5] * e, *w[1:])
            if z.cost < s.dual[r] - 1e-7 * abs(s.dual[r]):
                cols.append((r, w[0] @ z.x, e @ z.x)); new += 1
        if not new:
            break
    assert close(s.cost, truth, 1e-6), (s.cost, truth)


@test
def a_cap_and_a_price_are_the_same_thing():
    m = mini(2, 2)
    tons = lambda m, s: sum(b.co2 @ y for b, y in zip(m.blocks, parts(m, s.x)[1]))
    free = lp(*whole(m))
    cap = 0.6 * tons(m, free)
    s = lp(*whole(m, cap=cap))
    price = s.dual[-1]                    # M$ per million tonnes = $ per tonne
    taxed = mini(2, 2, co2_price=price)
    assert price > 0 and close(tons(m, s), cap) and close(lp(*whole(taxed)).cost, s.cost + price * cap, 1e-6)


@test
def warm_starts():
    c, A, b, ub = [-30, -40], [[-1, -1], [-1, -2]], [-100, -160], [70, np.inf]
    s = lp(c, A, b, ub)
    assert np.allclose(s.x, [40, 60]) and close(s.cost, -3600)
    t = again(s, rows=([0, -1], -50))
    assert np.allclose(t.x, [50, 50]) and close(t.cost, -3500) and np.allclose(t.dual, [30, 0, 10]) and t.iterations == 1
    t = again(t, b=[-110, -160, -50])
    assert np.allclose(t.x, [60, 50]) and close(t.cost, -3800)
    t = again(t, c=[-50, -40])
    assert np.allclose(t.x, [70, 40]) and close(t.cost, -5100)
    m = mini(3, 2, co2_price=50)
    x = lp(*whole(m)).x[:len(m.cx)]
    w = m.blocks[0]
    s = lp(w.q, w.W, w.h - w.T @ x)
    warm, cold = again(s, b=w.h - w.T @ (1.05 * x)), lp(w.q, w.W, w.h - w.T @ (1.05 * x), presolve="off")
    assert close(warm.cost, cold.cost) and warm.iterations < cold.iterations


@test
def equal_rows_and_whole_numbers():
    s = lp([1, 3], [[1, 1]], [1], ub=[0.8, np.inf], equal=[0])
    assert np.allclose(s.x, [0.8, 0.2]) and np.allclose(s.dual, [3]) and np.allclose(s.reduced, [-2, 0])
    s = lp([-1, -1], [[-1, -2], [-3, -1]], [-4, -6], equal=[True, False])
    assert close(s.cost, -2.8) and s.dual[0] > 0
    s = lp([2, 1], [[1, 1]], [2], ub=1.0, equal=[0])
    assert np.allclose(s.x, [1, 1])
    s = lp([5, 4], [[1, 1]], [2.5], ub=2, integer=True)
    assert close(s.cost, 13) and s.gap < 1e-6 and s.bound <= 13 + 1e-9
    assert lp([1], [[1], [-1]], [2, -1]).ray is not None


@test
def quadratic_programs():
    s = qp([0, 0], [0.1, 0.05], [[1, 1]], [300])
    assert np.allclose(s.x, [100, 200], atol=1e-4) and close(s.dual[0], 10, 1e-5) and close(s.cost, 1500, 1e-6)
    m = mini(2, 2)
    c, A, b, ub = whole(m)
    n = len(m.cx)
    c2, d = c.copy(), np.zeros(len(c))
    d[:n], c2[:n] = 5.0, c[:n] - 5.0 * 10.0
    s = qp(c2, d, A, b, ub)
    z = cp.Variable(len(c), nonneg=True)
    p = cp.Problem(cp.Minimize(c @ z + 2.5 * cp.sum_squares(z[:n] - 10)), [A @ z >= b, z[:n] <= ub[:n]])
    p.solve(solver=cp.CLARABEL)
    assert close(s.cost + 2.5 * 100 * n, p.value, 1e-6) and np.allclose(s.x[:n], z.value[:n], atol=1e-3)


@test
def scenarios_and_solvers():
    m = mini(2, 2, scenarios=4)
    assert len(m.blocks) == 8 and close(sum(s[3] for s in m.scenarios), 1)
    a, b, c = (lp(*whole(m), solver=k) for k in ("simplex", "ipm", "pdlp"))
    assert close(a.cost, b.cost) and close(a.cost, c.cost, 1e-3)
    two = mini(2, 2, scenarios=[(1, 40, 1, 0.5)] * 2)
    assert close(lp(*whole(two)).cost, lp(*whole(mini(2, 2))).cost)


print("%d tests passed" % len(done))
