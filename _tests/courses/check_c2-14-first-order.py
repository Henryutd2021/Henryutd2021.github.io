"""Numbers of session 14 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The dispatch of two plants is run in fractions, so its iterates are exact; its bounds are the least values over the corners of the limits. The theorem and the
proposition are tried on random linear programs with rows of both kinds, with finite and infinite limits, and with optima from SciPy. The cost of a factorization is
counted on the graph of the balances (elimination tree and column counts), without any matrix, and compared with the cell of the page, which reads it off a factor.
For the largest grid several orders of elimination are tried, and the best of them is what the page reports.
The cells and the solution in code are run as they stand on the page; the runs of the regional model are repeated here with other code."""
import contextlib
import io
import json
import os
import re
from fractions import Fraction as F

import numpy as np
import scipy.sparse as sp
from page_numbers import SITE, Page, near
from scipy.optimize import linprog
from scipy.sparse.linalg import splu

import course_tools


def table(name):
    with open(os.path.join(SITE, "assets", "learn", "courses", "data", name + ".json"), encoding="utf8") as f:
        return json.load(f)


course_tools._table = table
os.environ["COURSE_NO_PLOT"] = "1"
P = Page("large-scale-optimization/14-first-order")
Page("large-scale-optimization/05-interior-point").says("minimize $10p_1 + 30p_2$ subject to $p_1 + p_2 = 100$, $0 \\le p_1 \\le 80$ and $p_2 \\ge 0$. The optimum is the vertex $(80, 20)$, at $1,400.")

# ------------------------------------------------------------------------------------------------ the dispatch, exact
COST, CAP, HALF = (F(1), F(3)), F(4, 5), F(1, 2)
show = lambda v, d=4: f"{round(float(v) + 1e-9, d):g}"                         # noqa: E731


def run(tau, sigma, rounds, ahead=True, load=F(1), top=(CAP, None)):
    """(x1, x2, announced, price) after every iteration, from zero"""
    x, y, out = [F(0), F(0)], F(0), []
    for _ in range(rounds):
        new = [max(F(0), q - tau * (c - y)) for c, q in zip(COST, x)]
        new = [v if u is None else min(v, u) for v, u in zip(new, top)]
        said = 2 * sum(new) - sum(x) if ahead else sum(new)
        x, y = new, y + sigma * (load - said)
        out.append((*x, said, y))
    return out


def g(y, load=F(1), top=(CAP, F(1))):
    """least value of cost + price times what is missing, over all outputs within the limits"""
    return min(a + 3 * b + y * (load - a - b) for a in (0, top[0]) for b in (0, top[1]))


def mended(x1):
    return 3 - 2 * x1                                                           # plant 1 as it is, plant 2 for the rest


def off(s):
    return max(abs(s[0] - CAP), abs(s[1] - F(1, 5)), abs(s[3] - 3))


r = linprog([1, 3], A_eq=[[1, 1]], b_eq=[1], bounds=[(0, 0.8), (0, None)])
near(r.x[0], 0.8), near(r.x[1], 0.2), near(r.fun, 1.4), near(r.eqlin.marginals[0], 3)
P.says("The optimum is $(0.8, 0.2)$ with a cost of 1.4, and the price of the balance is 3", "with outputs in units of 100 MWh, prices in units of $10/MWh and costs in units of $1,000")

log = run(HALF, HALF, 400)
for k, (x1, x2, said, y) in enumerate(log[:6], 1):
    P.says(f"| {k} | {show(x1)} | {show(x2)} | {show(said)} | {show(1 - said)} | {show(y)} |")
P.says("$1.7625 - 0.61 = 1.1525$", "The price 1.7625 leaves the reduced costs −0.7625 and 1.2375", "$1.7625 - 0.7625 \\cdot 0.8 = 1.1525$")
near(log[5][3], 1.7625), near(g(log[5][3]), 1.1525), near(3 - log[5][3], 1.2375), near(0.7625 * 0.8, 0.61), near(mended(log[5][0]), 1.4)
settled = next(k for k in range(1, 400) if all(off(s) <= F(1, 10000) for s in log[k - 1:]))
near(settled, 71)
P.says(f"from iteration {settled} on, its outputs and its price stay within")
s = log[17]
near(s[0], 0.8), near(s[1], 0), near(s[3], 2.9625), near(g(s[3]), 1.3925)
assert 1 - g(s[3]) / F(7, 5) < 0.01
P.says("the price is 2.9625. The bound is $2.9625 - 1.9625 \\cdot 0.8 = 1.3925$")
s = log[19]
near(s[3], 3.13125), near(g(s[3]), 1.295)
P.says("The price 3.1313 exceeds both costs: $3.1313 - 2.1313 \\cdot 0.8 - 0.1313 \\cdot 1 = 1.295$")
near(g(log[2][3]), 1.1), near(log[2][3], 1.5), near(g(log[70][3]), 1.3999, 5e-5)
P.says("At iteration 3 it is 1.5, more than the optimal cost of 1.4", "1.10 after three iterations, 1.1525 after six, 1.3999 after 71", "at iteration 25 the iterate costs 1.65")
near(log[24][0] + 3 * log[24][1], 1.65, 0.005)
assert all(min(mended(q[0]) for q in log[:k]) == F(7, 5) for k in range(6, 40)) and mended(log[4][0]) > F(7, 5)

# the pivots of HiGHS: the limit as a row, as a limit of the variable, and with presolve
from meridia import lp, mini, whole                                             # noqa: E402

near(lp([1, 3], [[1, 1], [-1, 0]], [1, -0.8], equal=[True, False], solver="simplex", presolve="off").iterations, 2)
near(lp([1, 3], [[1, 1]], [1], [0.8, np.inf], equal=True, solver="simplex", presolve="off").iterations, 1)
near(lp([1, 3], [[1, 1], [-1, 0]], [1, -0.8], equal=[True, False], solver="simplex").iterations, 0)

# ------------------------------------------------------------------------------------------------ steps
fall, comes = [run(F(str(t)), F(str(t)), 700) for t in (0.2, 0.5, 0.7, 0.8, 1, 1.15, 1.16)], {}
for t, path in zip((0.2, 0.5, 0.7, 0.8, 1, 1.15, 1.16), fall):
    ok = next((k for k in range(1, 690) if all(off(s) <= F(1, 10000) for s in path[k - 1:])), None)
    low, top, proof = F(-9), F(9), None
    for k, q in enumerate(path, 1):
        low, top = max(low, g(q[3])), min(top, mended(q[0]))
        if proof is None and 1 - low / top < F(1, 100):
            proof = k
    comes[t] = ok
    if t != 0.8:
        P.says(f"<tr><td>{t:g}</td><td>{2 * t * t:.3f}</td><td>{proof or 'never'}</td><td>{ok or 'never'}</td></tr>")
P.says(f"equal steps of 0.8 settle in {comes[0.8]} iterations and steps of 1 in {comes[1]}. A step of 1.15 needs {comes[1.15]}. Steps of 1.2, and all others on the slider above 1.15, never settle")
for t in (1.16, 1.2, 1.3):                                                      # the longer steps of the slider: as far away after 1,000 iterations as after 500
    assert min(max(off(q) for q in part) for path in [run(t, t, 1000)] for part in (path[480:500], path[980:])) > 0.1
near(2 * 0.707**2, 1, 1e-3), near((4 / 3) ** 0.5, 1.155, 5e-4), near(np.linalg.norm([[1, 1]], 2) ** 2, 2)
P.says("With $\\tau = \\sigma = 0.5$ the product is 0.5. Equal steps are safe below $1/\\sqrt 2 = 0.707$", "equal steps settle below $\\sqrt{4/3} = 1.155$")

# the last phase: twelve iterations are a turn and leave 18% of the error; without the announcement the size of the error stays
turn = lambda s, two=True: np.array([[1, s**0.5], [-(s**0.5), 1 - (2 if two else 1) * s]])                     # noqa: E731  (e and d, for equal steps)
w = np.linalg.eigvals(turn(0.25))
near(abs(np.degrees(np.angle(w[0]))), 30, 1e-6), near(abs(w[0]) ** 12, 0.178, 5e-4), near(abs(w[0]) ** 48, 1e-3, 1e-4)
near(np.abs(np.linalg.matrix_power(turn(0.25), 12) - 0.75**6 * np.eye(2)).max(), 0, 1e-12)
P.says("Twelve iterations make one turn of the spiral and leave 18% of the error, so four turns leave a thousandth")
for t in (0.05, 0.3, 0.8, 1.0, 1.2, 1.33, 1.34, 1.5):
    w = np.linalg.eigvals(turn(t))
    if t < 1:
        assert abs(w[0].imag) > 0
        near(abs(w[0]), (1 - t) ** 0.5), near(np.cos(np.angle(w[0])), (1 - t) ** 0.5)
    if t > 1:
        near(sorted(w.real)[0], 1 - t - (t * (t - 1)) ** 0.5), near(sorted(w.real)[1], 1 - t + (t * (t - 1)) ** 0.5)
        assert 0 < max(w.real) < 0.5 and abs(w.imag).max() == 0
    assert (np.abs(w).max() < 1) == (t < 4 / 3), t
    near(np.linalg.det(turn(t, False)), 1), near(np.linalg.det(turn(t)), 1 - t)
    if t < 4:
        near(np.abs(np.linalg.eigvals(turn(t, False))).max(), 1)
near(np.abs(np.linalg.matrix_power(turn(1.0), 2)).max(), 0, 1e-12)
P.answers("p-last", [100 * 0.75**6, (4 / 3) ** 0.5])
for (e, d), (e1, d1) in zip([(float(q[1]) - 0.2, float(q[3]) - 3) for q in log[25:60]], [(float(q[1]) - 0.2, float(q[3]) - 3) for q in log[26:61]]):
    near(e1, e + 0.5 * d), near(d1, 0.5 * d - 0.5 * e)

# ------------------------------------------------------------------------------------------------ the figure of the two runs
svg = re.search(r'id="fig-spiral".*?</figure>', P.raw, re.S).group(0).split("<svg")[1:]
X, Y = (lambda q: 52 + 250 * (q - 0.7) / 0.6), (lambda p: 266 - 250 * (p - 2.6) / 0.8)
for look, picture in zip((True, False), svg):
    path = [(float(q[0] + q[1]), float(q[3])) for q in run(HALF, HALF, 60, look)]
    seen = [(X(q), Y(p)) for q, p in path if p > 2.6 or q > 0.81]
    dots = [(float(a), float(b)) for a, b in re.findall(r'<circle class="dt ink" cx="([\d.]+)" cy="([\d.]+)"', picture)]
    assert len(dots) >= 30 and len(seen) >= len(dots)
    for (a, b), (u, v) in zip(dots, seen):
        near(a, u, 0.06), near(b, v, 0.06)
    for k in (20, 32):                                                          # the label lies next to its dot
        a, b = re.search(r'<text class="tx" x="([\d.]+)" y="([\d.]+)"[^>]*>%d</text>' % k, picture).groups()
        assert abs(float(a) - X(path[k - 1][0])) < 10 and abs(float(b) - Y(path[k - 1][1])) < 16
one, two = ([(float(q[0] + q[1]) - 1, float(q[3]) - 3) for q in run(HALF, HALF, 400, a)] for a in (True, False))
assert max(p for _, p in one[:18]) < 0.063 and np.hypot(*one[31]) < 0.3 * np.hypot(*one[19]) and min(np.hypot(*q) for q in two[300:]) > 0.15

# ------------------------------------------------------------------------------------------------ the theorem and the proposition on random programs
rng = np.random.default_rng(14)


def program(m=4, n=7):
    """rows of both kinds, some limits infinite, and an optimal point built in by complementary slackness"""
    A, equal = np.round(rng.normal(size=(m, n)) * (rng.random((m, n)) < 0.7), 2), rng.random(m) < 0.4
    A[np.arange(m), np.arange(m)] += 1.0
    lo, hi = -rng.integers(0, 3, n).astype(float), rng.integers(1, 4, n).astype(float)
    at = rng.integers(0, 3, n)                                                  # 0: at the lower limit, 1: at the upper limit, 2: between
    x = np.where(at == 0, lo, np.where(at == 1, hi, (lo + hi) / 2))
    reduced = np.where(at == 0, 1, np.where(at == 1, -1, 0)) * rng.uniform(0.1, 2, n)
    lo, hi = np.where((at != 0) & (rng.random(n) < 0.4), -np.inf, lo), np.where((at != 1) & (rng.random(n) < 0.4), np.inf, hi)
    y = np.where(equal, rng.normal(size=m), rng.uniform(0, 2, m) * (rng.random(m) < 0.6))
    slack = np.where(equal | (y > 0), 0, rng.uniform(0, 1, m))
    return A.T @ y + reduced, A, A @ x - slack, equal, lo, hi


def least(y, c, A, b, lo, hi):
    """the bound of the proposition, by one small minimization for each variable"""
    total = b @ y
    for rj, a, u in zip(c - A.T @ y, lo, hi):
        s = linprog([rj], bounds=[(None if np.isinf(a) else a, None if np.isinf(u) else u)]) if rj else None
        if s is not None and s.status == 3:
            return -np.inf
        total += s.fun if s is not None else 0
    return total


def formula(y, c, A, b, lo, hi):
    q = c - A.T @ y
    with np.errstate(invalid="ignore"):
        return b @ y + np.where(q > 0, q * lo, np.where(q < 0, q * hi, 0)).sum()


def iterate(c, A, b, equal, lo, hi, tau, sigma, x, y, rounds):
    for _ in range(rounds):
        new = np.clip(x - tau * (c - A.T @ y), lo, hi)
        step = y + sigma * (b - A @ (2 * new - x))
        x, y = new, np.where(equal, step, np.maximum(0, step))
        yield x, y


for trial in range(12):
    c, A, b, equal, lo, hi = program()
    s = linprog(c, A_ub=-A[~equal], b_ub=-b[~equal], A_eq=A[equal] if equal.any() else None, b_eq=b[equal] if equal.any() else None, bounds=list(zip(lo, hi)))
    assert s.status == 0
    star = np.zeros(len(b))
    star[~equal] = -s.ineqlin.marginals
    if equal.any():
        star[equal] = s.eqlin.marginals
    size, ratio = np.linalg.norm(A, 2), rng.choice([0.3, 1.0, 3.0])
    for product in (0.95, 1.3):
        tau, sigma = ratio * product**0.5 / size, product**0.5 / size / ratio
        M = np.block([[np.eye(len(c)) / tau, A.T], [A, np.eye(len(b)) / sigma]])
        assert (np.linalg.eigvalsh(M)[0] > 0) == (product < 1)
        z = np.append(np.clip(rng.normal(size=len(c)), lo, hi), np.where(equal, 1, np.abs(rng.normal(size=len(b)))))
        goal, last = np.append(s.x, star), None
        for k, (x, y) in enumerate(iterate(c, A, b, equal, lo, hi, tau, sigma, z[:len(c)], z[len(c):], 60000)):
            new = np.append(x, y)
            if product < 1 and k < 60:                                          # line 5 of the proof, iteration by iteration, and the bound
                move = new - z
                assert (new - goal) @ M @ (new - goal) <= (z - goal) @ M @ (z - goal) - move @ M @ move + 1e-9
                L = lambda u, v: c @ u + v @ (b - A @ u)                        # noqa: E731
                assert move @ M @ (goal - new) >= L(x, star) - L(s.x, y) - 1e-9 and L(x, star) - L(s.x, y) >= -1e-8                         # line 4
                u, v = np.clip(rng.normal(size=len(c)) * 2, lo, hi), np.where(equal, rng.normal(size=len(b)), np.abs(rng.normal(size=len(b))))
                assert (c - A.T @ z[len(c):] + move[:len(c)] / tau) @ (u - x) >= -1e-9                                                       # line 2
                assert (A @ (2 * x - z[:len(c)]) - b + move[len(c):] / sigma) @ (v - y) >= -1e-9                                             # line 3
                bound = formula(y, c, A, b, lo, hi)
                assert bound <= s.fun + 1e-8
                if k < 6:
                    other = least(y, c, A, b, lo, hi)
                    assert bound == other or abs(bound - other) < 1e-7
            z = new
            if k % 200 == 0 and last is not None and np.abs(new - last).max() < 1e-11:
                break
            last = new
        near(c @ x, s.fun, 1e-6), near(formula(np.where(np.abs(y) < 1e-9, 0, y), np.round(c - A.T @ y, 7) + A.T @ y, A, b, lo, hi), s.fun, 1e-4)
        near(max(0, (b - A @ x)[~equal].max(initial=0), np.abs((b - A @ x)[equal]).max(initial=0)), 0, 1e-7)
x, y = 1.0, 1.0                                                                 # one free variable and one equation, x = 0: no convergence from 4/3 on
for _ in range(500):
    new = x + 1.16 * y
    x, y = new, y - 1.16 * (2 * new - x)
assert abs(x) > 1 and 1.16**2 > 4 / 3
P.says("the 1 in $\\eqref{eq-step}$ can be replaced by $4/3$ but by no larger number")

# ADMM with a copy of Ax and the extra charge is the same method with the announcement made by the prices
c, A, b, equal, lo, hi = program()
size = np.linalg.norm(A, 2)
tau, sigma = 0.9 / size, 0.9 / size
Q = np.eye(len(c)) / tau - sigma * A.T @ A
assert np.linalg.eigvalsh(Q)[0] > 0
x, y, z = np.clip(np.zeros(len(c)), lo, hi), np.zeros(len(b)), None
z, before, xx, yy = A @ x, y.copy(), x.copy(), y.copy()
for _ in range(40):
    # ADMM: x by projected coordinate descent on its own problem, then the copy z >= b (= b), then the price
    v = x.copy()
    for _ in range(400):
        slope = c - A.T @ y - sigma * A.T @ (z - A @ v) + Q @ (v - x)
        v = np.clip(v - tau * slope, lo, hi)
    x = v
    z = np.where(equal, b, np.maximum(b, A @ x - y / sigma))
    y = y + sigma * (z - A @ x)
    # PDHG with 2 y(k) - y(k-1)
    xx = np.clip(xx - tau * (c - A.T @ (2 * yy - before)), lo, hi)
    step = yy + sigma * (b - A @ xx)
    before, yy = yy, np.where(equal, step, np.maximum(0, step))
    near(np.abs(x - xx).max(), 0, 1e-9), near(np.abs(y - yy).max(), 0, 1e-9)

# a program without a solution: the price rises by 0.1 in every iteration, and the bound passes the largest cost
none = run(HALF, HALF, 80, load=F(2), top=(CAP, F(1)))
near(none[-1][3] - none[-2][3], 0.1), near(none[-1][0], 0.8), near(none[-1][1], 1)
for y in (F(4), F(7)):
    near(g(y, load=F(2)), 3.8 + 0.2 * float(y))
P.says("the price rises by 0.1 in every iteration. Above a price of 3 the bound is $3.8 + 0.2y$. No dispatch within the limits costs more than 3.8")
for trial in range(6):                                                          # all limits finite, one row asks for more than they can give: the bound passes every cost
    c, A, b, equal, lo, hi = program()
    lo, hi = np.where(np.isinf(lo), -3, lo), np.where(np.isinf(hi), 3, hi)
    b = np.append(np.maximum(A[0] * lo, A[0] * hi).sum() + 0.5, b[1:])
    size, bounds = np.linalg.norm(A, 2), []
    for x, y in iterate(c, A, b, equal, lo, hi, 0.9 / size, 0.9 / size, np.clip(np.zeros(len(c)), lo, hi), np.zeros(len(b)), 6000):
        bounds.append(formula(y, c, A, b, lo, hi))
    assert bounds[-1] > np.maximum(c * lo, c * hi).sum() and bounds[-1] > bounds[2999] + 1 and y[0] > 1
far = [y for _, y in iterate(np.array([1., -1]), np.array([[1., 0]]), np.ones(1), np.array([True]), np.zeros(2), np.array([0.8, np.inf]), 0.5, 0.5, np.zeros(2), np.zeros(1), 200)]
assert far[-1][0] > 15 and all(formula(y, np.array([1., -1]), np.array([[1., 0]]), np.ones(1), np.zeros(2), np.array([0.8, np.inf])) == -np.inf for y in far)     # one limit is missing
P.says("The size of some price grows without limit. If all limits are finite, the bound rises without limit as well")

# ------------------------------------------------------------------------------------------------ the cells, as they stand on the page
cells = re.findall(r"#(cell-[a-z]+) [^}]*\}\n```\{\.python\}\n(.*?)```", P.raw, re.S)
assert [n for n, _ in cells] == ["cell-pdhg", "cell-repair", "cell-meridia", "cell-fill"], [n for n, _ in cells]
code, box, said = dict(cells), {}, {}
for name, text in cells:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(text, name, "exec"), box)
    said[name] = out.getvalue()
    for line in filter(str.strip, said[name].split("\n")):
        assert line.rstrip() in P.raw, (name, line)
        P.count += 1

m = mini(regions=3, weeks=4, step=6)
c, A, b, ub = whole(m)
top, A = np.minimum(ub, max(m.ux)), sp.csr_array(A)
best = linprog(c, A_ub=-sp.csr_matrix(A), b_ub=-b, bounds=np.column_stack([np.zeros(len(c)), np.where(np.isinf(ub), 1e9, ub)]), method="highs").fun
near(lp(c, A, b, top).cost, best, 0.02), near(best, 9335.76, 0.02)               # the limits of `top` do not raise the least cost
rows, cols, vals = sp.find(A)
tau, sigma = 1 / np.bincount(cols, np.abs(vals), len(c)), 1 / np.bincount(rows, np.abs(vals), len(b))
names, needs = np.tile(m.row_names, m.periods * 4), np.tile([n.startswith("balance") for n in m.row_names], m.periods * 4)


def follow(tau, sigma, marks, mean=0):
    """cost, best bound and best plan at the marks, with bounds every 100 iterations; the plan comes from the repair of the page"""
    x, y, low, high, sx, sy, out = np.zeros(len(c)), np.zeros(len(b)), -np.inf, np.inf, 0, 0, {}
    At = sp.csr_array(A.T)
    for k in range(1, max(marks) + 1):
        new = np.minimum(top, np.maximum(0, x + tau * (At @ y - c)))
        y = np.maximum(0, y - sigma * (A @ (new + (new - x)) - b))
        x = new
        if mean:
            sx, sy = sx + x, sy + y
            if k % mean == 0:
                x, y, sx, sy = sx / mean, sy / mean, 0, 0
        if k % 100 == 0:
            q = c - At @ y
            low = max(low, b @ y + sum(np.where(q < 0, q, 0) * top))
            plan = box["repair"](x)
            assert (A @ plan - b).min() > -1e-6 and plan.min() > -1e-9 and (plan <= ub + 1e-6).all()
            high = min(high, c @ plan)
            assert low <= best + 0.01 and high >= best - 0.01
        if k in marks:
            out[k] = (c @ x, low, high, x.copy())
    return out


seen = follow(tau, sigma, (100, 300, 1000, 3000, 9000))
for k, (cost, low, high, x) in seen.items():
    P.says(f"{k:,} {cost:,.0f} {low:,.0f} {high:,.0f} {1 - low / high:.2%}")
P.says(f"{best:,.0f} M$, optimal cost (HiGHS)")
x = seen[300][3]
short = np.maximum(0, b - A @ x)[needs] / b[needs]
P.says(f"The iterate costs {seen[300][0]:,.0f} M$, less than the {seen[300][1]:,.0f} M$ that no plan can beat. It is not a plan: in one region and period, {short.max():.0%} of the load is missing")
size = np.linalg.norm((A.T @ A).toarray(), 2) ** 0.5
near(size, 15, 0.05), near(np.bincount(cols).max(), 224), near(np.median(np.bincount(cols)), 2, 1)
assert (np.bincount(cols) <= 3).mean() > 0.9
P.says("In Meridia, $\\lVert A \\rVert_2 = 15$, because the capacity of a link appears in 224 rows")
near(m.periods * 4 * 2, 224)

# ------------------------------------------------------------------------------------------------ one factorization, counted in iterations


def links(near_, order):
    """for each pivot the number of rows that are linked to it when its turn comes (elimination tree, then column counts)"""
    n = len(order)
    pos = np.empty(n, int)
    pos[order] = np.arange(n)
    pos = pos.tolist()
    parent, anc, later = [-1] * n, [-1] * n, []
    for k, i in enumerate(order):
        later.append([pos[q] for q in near_[i] if pos[q] > k])
        for j in (pos[q] for q in near_[i]):
            while j != -1 and j < k:
                up = anc[j]
                anc[j] = k
                if up == -1:
                    parent[j] = k
                j = up
    head, after, post = [-1] * n, [-1] * n, []
    for j in range(n - 1, -1, -1):
        if parent[j] != -1:
            after[j], head[parent[j]] = head[parent[j]], j
    for root in (j for j in range(n) if parent[j] == -1):
        stack = [root]
        while stack:
            j = stack[-1]
            if head[j] == -1:
                post.append(stack.pop())
            else:
                stack.append(head[j])
                head[j] = after[head[j]]
    first, count, top_, last, up = [-1] * n, [0] * n, [-1] * n, [-1] * n, list(range(n))
    for k, j in enumerate(post):
        count[j] = 1 if first[j] == -1 else 0
        while j != -1 and first[j] == -1:
            first[j] = k
            j = parent[j]
    for j in post:
        if parent[j] != -1:
            count[parent[j]] -= 1
        for i in later[j]:
            if first[j] > top_[i]:
                top_[i], before, last[i] = first[j], last[i], j
                count[j] += 1
                if before != -1:
                    q = before
                    while q != up[q]:
                        q = up[q]
                    while before != q:
                        before, up[before] = up[before], q
                    count[q] -= 1
        if parent[j] != -1:
            up[j] = parent[j]
    for j in range(n):
        if parent[j] != -1:
            count[parent[j]] += count[j]
    return np.array(count, float) - 1


def grid(n, hours, lines=True, storage=True):
    """the balances of n x n regions: neighbors within the hour, and the same region an hour later; with the entries of the model"""
    at = np.arange(n * n * hours).reshape(hours, n, n)
    out, entries = [[] for _ in range(at.size)], at.size
    for used, u, v in ((lines, at[:, 1:], at[:, :-1]), (lines, at[:, :, 1:], at[:, :, :-1]), (storage, at[1:], at[:-1])):
        if used:
            entries += 2 * u.size
            for i, j in zip(u.ravel().tolist(), v.ravel().tolist()):
                out[i].append(j), out[j].append(i)
    return out, at, entries


def halves(at):
    """a block of rows by nested dissection: two halves, then the plane between them"""
    if min(at.shape) == 0:
        return []
    if max(at.shape) <= 3:
        return at.ravel().tolist()
    side = int(np.argmax(at.shape))
    k = at.shape[side] // 2
    a, mid, z = np.split(at, [k, k + 1], side)
    return halves(a) + halves(z) + halves(mid)


def slabs(at, h):
    """slabs of h hours by nested dissection, one after the other, each with the hour that separates it from the next"""
    parts = [(at[t:t + h], at[t + h:t + h + 1]) for t in range(0, len(at), h + 1)]
    order = halves(parts[0][0])
    for k, (_, mid) in enumerate(parts):
        order += (halves(parts[k + 1][0]) if k + 1 < len(parts) else []) + mid.ravel().tolist()
    return order


def parted(cells):
    """rows (hour, i, j, number) by nested dissection: last the plane with the fewest rows for the balance of its two sides"""
    best = None
    for axis in range(3):
        v = cells[:, axis] - cells[:, axis].min()
        on = np.bincount(v)
        low = np.cumsum(on) - on
        high = len(cells) - low - on
        price = np.where((low > 0) & (high > 0), on * np.maximum(low, high) / np.maximum(1, np.minimum(low, high)), np.inf)
        k = int(np.argmin(price))
        if price[k] < np.inf and (best is None or price[k] < best[0]):
            best = price[k], v, k
    if len(cells) <= 6 or best is None:
        return cells[:, 3].tolist()
    _, v, k = best
    return parted(cells[v < k]) + parted(cells[v > k]) + cells[v == k][:, 3].tolist()


def bent(at, a, b):
    """cuts through all regions that rise or fall by an hour from one region to the next, in waves of height a and b along the two sides, every second cut upside
    down. Between two cuts lie pockets. The pockets on both sides of a cut go first, then the cut"""
    n = at.shape[1]
    wave = lambda h: abs((np.arange(n) + h) % (2 * h) - h) if h else np.zeros(n, int)                     # noqa: E731
    rise = wave(a)[:, None] + wave(b)[None, :]
    top_ = rise.max()
    cells = np.stack([*np.indices(at.shape).reshape(3, -1), at.ravel()], axis=1)
    t, order, left, cut, k = cells[:, 0], [], np.full(at.size, True), [], 0
    while left.any() or cut:
        s = (k * (top_ + 1) - top_ + (rise if k % 2 == 0 else top_ - rise))[cells[:, 1], cells[:, 2]]
        pockets = cells[left & (t < s)]
        order += (parted(pockets) if len(pockets) else []) + cut
        cut, left, k = cells[left & (t == s)][:, 3].tolist(), left & (t > s), k + 1
    return order


def exact(near_, order):
    """the same count by eliminating row after row on sets"""
    left, count = [set(v) for v in near_], np.zeros(len(order))
    for k, i in enumerate(order):
        count[k] = len(left[i])
        for j in left[i]:
            left[j] |= left[i]
            left[j] -= {i, j}
    return count


worth = lambda p, entries: float((p * (p + 1) / 2).sum() / (2 * entries))      # noqa: E731
for shape in ((3, 5), (4, 6), (6, 14)):                                         # every order names each row once, and the fast count is the one on sets
    nb, at, _ = grid(*shape)
    for order in (at.ravel().tolist(), halves(at), slabs(at, 2), bent(at, 2, 0), bent(at, 3, 2)):
        assert sorted(order) == list(range(at.size))
        near(np.abs(links(nb, order) - exact(nb, order)).max(), 0)
rowsof = {}
for name, kinds in (("Lines, no storage", (1, 0)), ("Storage, no lines", (0, 1)), ("Lines and storage", (1, 1))):
    got = []
    for n in (2, 4, 6, 8, 10):
        nb, at, entries = grid(n, 24, *kinds)
        got.append(worth(links(nb, at.ravel().tolist()), entries))
    rowsof[name] = got
    P.says(f"| {name} | " + " | ".join(f"{v:.0f}" if all(kinds) else f"{v:.1f}" for v in got) + " |")
both = rowsof["Lines and storage"]
nb, at, entries = grid(10, 168)
near(worth(links(nb, at.ravel().tolist()), entries) / both[-1], 1, 0.05), near(100**2 / 28 / both[-1], 1, 0.05)     # more hours change little; R^2/28
near(grid(30, 40)[2] / (30 * 30 * 40), 7, 0.25)                                 # seven entries in a row


def later(order, period):
    """32 x 32 regions: the work of an hour in the middle of a long horizon, five periods of the order against four"""
    a, b = [(float((p * (p + 1) / 2).sum()), e) for nb, at, e in (grid(32, k * period) for k in (4, 5)) for p in [links(nb, order(at))]]
    return (b[0] - a[0]) / (2 * (b[1] - a[1]))


by_hour = lambda at: at.ravel().tolist()                                       # noqa: E731
nb, at, entries = grid(32, 24)
day = {name: worth(links(nb, o), entries) for name, o in (("hour by hour", by_hour(at)), ("halves", halves(at)), ("slabs", slabs(at, 12)), ("bent", bent(at, 8, 4)))}
year = {"hour by hour": later(by_hour, 26), "slabs": later(lambda at: slabs(at, 12), 26), "bent": later(lambda at: bent(at, 8, 4), 26)}
near(1024**2 / 28 / 1000, 37, 0.5), near(day["hour by hour"] / 37000, 1, 0.05), near(year["hour by hour"] / 37000, 1, 0.05)
near(min(day.values()), 4200, 50), near(min(year.values()), 12000, 250), near(min(year.values()) * (1000 / 1024) ** 1.5, 12000, 250)
assert all(1 - min(v.values()) / v["hour by hour"] > 0.6 for v in (day, year))
P.says("So in this order, one factorization is worth about $R^2/28$ iterations, however many hours the model has", "For 1,024 regions, that is 37,000. A better order of elimination saves most of them: the best one tried for this page leaves 4,200 for 24 hours and 12,000 for a year",
       "For 1,000 regions with lines and storage over a year, it costs about as many as 12,000 iterations, in the best of the ways tried for this page", "In model 3, one factorization is worth about 12,000 iterations in the best order tried for this page")

inner = {}
for regions, weeks, step in ((5, 1, 3), (5, 12, 3), (3, 4, 6)):
    mm = mini(regions=regions, weeks=weeks, step=step)
    N = sp.csc_matrix(whole(mm)[1])
    N.eliminate_zeros()
    n, rows_ = len(mm.cx), N.shape[0]
    W = sp.csr_matrix(abs(N[:, n:]))
    K = sp.csr_matrix(sp.bmat([[W @ W.T, abs(N[:, :n])], [abs(N[:, :n]).T, None]]))
    nb = [[j for j in K.indices[K.indptr[i]:K.indptr[i + 1]].tolist() if j != i] for i in range(K.shape[0])]
    lu = splu(sp.csc_matrix(sp.bmat([[W @ W.T + sp.identity(rows_), N[:, :n]], [N[:, :n].T, -sp.identity(n)]])), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0, options=dict(SymmetricMode=True))
    inner[regions, weeks] = worth(links(nb, np.argsort(lu.perm_c).tolist()), N.nnz)
    if weeks == 12:
        shared = np.diff(N[:, :n].indptr)                                       # rows of a capacity
        assert 400 < shared.min() and shared.max() < 1400
        P.says("The capacity of a plant appears in hundreds of rows and would link them all, so it is kept as an unknown of its own and eliminated last")
        P.says(f"{inner[regions, weeks]:.1f} in Meridia, {rows_:,} rows", f"{rows_:,} rows")
near(round(inner[5, 1]), 3), near(round(inner[5, 12]), 3)
P.says("one factorization costs as many multiplications as three iterations, for one week and for twelve")

# model 2 of the discussion: steps of an interior-point method, iterations of the page's method
big = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(code["cell-pdhg"], big)
    exec(code["cell-repair"].replace("mini(regions=3, weeks=4, step=6)", "mini(regions=5, weeks=12)"), big)
low, high = -np.inf, np.inf
for k, (x, y) in enumerate(big["pdhg"](big["c"], big["A"], big["b"], big["top"], big["tau"], big["sigma"]), 1):
    if k % 100 == 0:
        low, high = max(low, big["bound"](y, big["c"], big["A"], big["b"], big["top"])), min(high, big["c"] @ big["repair"](x))
        if 1 - low / high <= 0.01:
            break
steps = lp(big["c"], big["A"], big["b"], whole(big["m"])[3], solver="ipm", run_crossover="off").iterations
assert 45 <= steps <= 55 and abs(steps * inner[5, 12] - 150) < 10, (steps, inner)
pivots = lp(big["c"], big["A"], big["b"], whole(big["m"])[3], solver="simplex").iterations
drawn = json.loads(re.search(r'"Simplex":(\[[\d,]+\])', Page("large-scale-optimization/01-draw-the-matrix").raw).group(1))[-1]            # the chart of session 1
near(pivots, 14500, 150), near(drawn, 14500, 150)
P.says(f"For model 2, an interior-point method needs about 50 steps, worth 150 iterations, and PDHG needs {k:,} to reach a gap of 1%", "after about 14,500 pivots, as in [session 1](01-draw-the-matrix.html#cell-horizon), it ends with exact prices")

# ------------------------------------------------------------------------------------------------ the exercises
hand = run(F(1, 4), F(1), 5)
for k, (x1, x2, a, y) in enumerate(hand, 1):
    P.says(f"| {k} | {show(x1)} | {show(a)} | {show(y)} | {float(g(y)):.3f} |")
    assert x2 == 0 and y < 3
gap = 1 - g(hand[-1][3]) / mended(hand[-1][0])
P.answers("p-steps", [hand[-1][3], 100 * gap, 0.1])
five = log[4]
near(mended(five[0]), 1.75), near(g(five[3]), 1.15), near(1 - g(five[3]) / mended(five[0]), 0.34, 0.005), near(gap * 1.4, 0.095)
P.says("their repair costs 1.75, the bound is 1.15, and the gap is 34%", "The gap is $0.095/1.4 = 6.8\\%$")
near(0.5 * 100 / 10, 5), near(0.5 * 10 / 100, 0.05), near(0.25 * 100 / 10, 2.5), near(1 * 10 / 100, 0.1)                                       # MWh per $/MWh and back

norm = (23 * 1000**2 + 1500**2) ** 0.5
P.answers("p-tolerance", [0.01 * (1 + norm), 45 * 10000])
P.says(f"= {norm:,.0f}$ MW", "45 MW are 3% of 1,500 MW", "$450,000, three quarters of the reported cost")
near(45 / 1500, 0.03), near(450 / 612, 0.75, 0.02)

per = [round(v) for v in both]
P.says(f"One factorization costs as much as {per[3]} iterations of PDHG", f"$45 \\cdot {per[3]} = {45 * per[3]:,}$ iterations", f"$45 \\cdot {per[4]} = {45 * per[4]:,}$ iterations", "${368\\,(n/100)^2 = 889}$ gives ${n = 155.4}$, so PDHG needs less from 156 regions on")
many = 100 * (40000 / 45 / per[4]) ** 0.5
near(many, 155.4, 0.05)
P.answers("p-work", [45 * per[3], np.ceil(many)])
assert box["worth"](box["network"](10, 24, 1, 1), order="MMD_AT_PLUS_A") < 0.5 * both[4]
P.says("a better order of elimination saves multiplications, more than half of them for the 100 regions")
near(2500 / (45 * per[3]), 1 / 3, 0.04), near(40000 / (45 * per[3]), 5.8, 0.05), near(2500 / (45 * per[4]), 0.15, 0.002), near(40000 / (45 * per[4]), 2.4, 0.05), near(40000 / 45, 889, 0.5)

text = re.search(r"\{#p-scaling\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(compile(text, "p-scaling", "exec"), box)
got = [tuple(json.loads(line[line.index("["):])) for line in out.getvalue().strip().split("\n")]
for name, (a, z) in zip(("one for all, $0.99/15$", "$\\tau_j$ and $\\sigma_i$", "$\\tau_j/3$ and $3\\sigma_i$", "the same with restarts"), got):
    P.says(f"| {name} | {a:,} | {z:,} |")
P.answers("p-scaling", [got[0][0], got[3][1]])
for args, goals in zip(((0.99 / size, 0.99 / size), (tau, sigma), (tau / 3, 3 * sigma), (tau / 3, 3 * sigma, 500)), got):                # the same with other code
    for goal, k in zip((0.01, 0.001), goals):
        both_ = follow(args[0], args[1], (k - 100, k), *args[2:])
        assert 1 - both_[k][1] / both_[k][2] <= goal < 1 - both_[k - 100][1] / both_[k - 100][2], (args[2:], goal, k)
near(1 - got[1][0] / got[0][0], 0.75, 0.03), near(got[3][1] / got[2][1], 0.5, 0.02)
scaled = sp.diags(np.sqrt(sigma)) @ A @ sp.diags(np.sqrt(tau))
assert np.linalg.norm((scaled.T @ scaled).toarray(), 2) <= 1
for _ in range(5):
    R = rng.normal(size=(5, 8)) * (rng.random((5, 8)) < 0.6) + 1e-9
    assert np.linalg.norm(np.diag(np.abs(R).sum(1) ** -0.5) @ R @ np.diag(np.abs(R).sum(0) ** -0.5), 2) <= 1 + 1e-12
fourth = box["iterations"](tau, sigma, 0, (0.01, 0.001, 0.0001))
P.says("Meridia with three regions takes {:,} iterations to reach a gap of 1%, {:,} to 0.1% and {:,} to 0.01%".format(*fourth), f"then even 1% takes {got[0][0]:,}")
inside = lp(c, A, b, ub, solver="ipm", run_crossover="off").iterations * inner[3, 4]
near(inside, 40, 5)
P.says("reaches eight digits with the work of about 40 iterations")
for u, bound_ in ((ub, 9078), (top, 9334)):
    s = lp(c, A, b, u, solver="pdlp", kkt_tolerance=1e-4)
    assert s.status == "optimal"
    near(s.cost, 9335.9, 0.1), near(box["bound"](s.dual, c, A, b, top), bound_, 1.5)
    if u is ub:                                                                 # negative reduced costs of outputs without an upper limit
        assert box["bound"](s.dual, c, A, b, ub) == -np.inf == formula(s.dual, c, A, b, np.zeros(len(c)), ub)
near(1 - 9078 / best, 0.028, 5e-4)
P.says("a cost of about 9,335.9 M$, close to the optimal 9,335.8", "With these limits its prices prove nothing", "the same prices prove 9,078 M$, 2.8% less than the optimum", "its prices prove about 9,334 M$")
near(34670 / 854, 40, 1), near(32004 / 3061, 10, 0.5)                           # Zittel and others, table A.1: seconds of the fastest interior-point and first-order solver, and the other way round
P.says("the first-order side was 40 times faster on one program and ten times slower on another")
P.done()
