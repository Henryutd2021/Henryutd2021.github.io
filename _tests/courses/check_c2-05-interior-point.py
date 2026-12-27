"""Numbers of session 5 of the second course: each is computed here from the statement of the problem, by another method than on the page, then looked for there."""
import contextlib
import io
import json
import re
from fractions import Fraction as Fr

import cvxpy as cp
import numpy as np
from meridia import lp, mini, whole
from page_numbers import Page, near
from scipy.optimize import minimize_scalar

P = Page("large-scale-optimization/05-interior-point")
rng = np.random.default_rng(5)


def newton(problem, x, lam, s, z, mu):
    """the changes of all variables from the whole linear system: three linear equations and the products, nothing eliminated"""
    Q, c, A, b, G, h = problem
    n, k, m = len(c), len(b), len(h)
    M = np.block([[Q, -A.T, np.zeros((n, m)), G.T], [A, np.zeros((k, k + 2 * m))], [G, np.zeros((m, k)), np.eye(m), np.zeros((m, m))],
                  [np.zeros((m, n + k)), np.diag(z), np.diag(s)]])
    r = np.concatenate([A.T @ lam - Q @ x - c - G.T @ z, b - A @ x, h - G @ x - s, mu - s * z])
    return np.split(np.linalg.solve(M, r), [n, n + k, n + k + m])


def method(problem, sigma, x, lam, s, z, small, most=200):
    """the algorithm of the page; sigma: a list, its last entry is repeated; returns the points and the shares"""
    Q, c, A, b, G, h = problem
    log = []
    while len(log) < most and not small(x, lam, s, z):
        d = newton(problem, x, lam, s, z, sigma[min(len(log), len(sigma) - 1)] * (s @ z) / len(s))
        far = min([-v / w for v, w in zip(np.r_[s, z], np.r_[d[2], d[3]]) if w < 0], default=np.inf)
        a = min(1.0, 0.99 * far)
        x, lam, s, z = (v + a * w for v, w in zip((x, lam, s, z), d))
        log.append((a, x, lam, s, z))
    return log


def violation(problem, x, lam, s, z):
    Q, c, A, b, G, h = problem
    return max(np.abs(Q @ x + c + G.T @ z - A.T @ lam).max(), np.abs(A @ x - b).max(initial=0), np.abs(G @ x + s - h).max())


def cold(problem, sigma, tol=1e-8):
    """the start of the cells: x = 0, slacks of at least 1, multipliers 1"""
    Q, c, A, b, G, h = problem
    return method(problem, [sigma], np.zeros(len(c)), np.zeros(len(b)), np.maximum(h, 1.0), np.ones(len(h)), lambda *v: max(v[2] @ v[3], violation(problem, *v)) <= tol)


# the opening vote
model = whole(mini(regions=5, weeks=4, step=3))
rows = model[1].shape[0]
walk, inside = lp(*model, solver="simplex"), lp(*model, solver="ipm", run_crossover="off")
assert rows == 7616 and 4500 < walk.iterations < 5800 and 38 <= inside.iterations <= 52, (walk.iterations, inside.iterations)
near(inside.cost / walk.cost, 1, 1e-6)
half = next(k for k in range(100) if 2 ** k > 1e8)
P.says(f"A planning model with {rows:,} rows", "needs about 5,000 pivots", f"{half} steps divide it by more than $10^8$", "HiGHS needs about 45 steps")

# the path of a dispatch: the barrier problem is minimized, no equation is solved
two = lambda c2: (np.zeros((2, 2)), np.array([10.0, c2]), np.array([[1.0, 1]]), np.array([100.0]), np.array([[-1.0, 0], [1, 0], [0, -1]]), np.array([0.0, 80, 0]))
best = lp([10, 30], [[1, 1]], [100], [80, np.inf], equal=[True])
assert np.allclose(best.x, [80, 20])
P.says(f"The optimum is the vertex $(80, 20)$, at ${best.cost:,.0f}")
phi = lambda p: -np.log(p) - np.log(80 - p) - np.log(100 - p)
low = lambda f: minimize_scalar(f, bounds=(1e-9, 80 - 1e-9), method="bounded", options={"xatol": 1e-11}).x
path = {}
for mu in (1000, 100, 10, 1):
    p = low(lambda p: (3000 - 20 * p) / mu + phi(p))
    path[mu] = p
    near(mu / (80 - p) + mu / (100 - p) - mu / p, 20, 2e-3)
P.says("For $\\mu = 1{,}000$, 100, 10 and 1, plant 1 produces " + "{:.2f}, {:.2f}, {:.2f} and {:.2f} MW".format(*path.values()))
P.says("The costs are " + "${:,.2f}, ${:,.2f}, ${:,.2f} and ${:,.2f}".format(*(3000 - 20 * p for p in path.values())))
P.says(r"${\mu/(80 - p_1)} + {\mu/(100 - p_1)} - {\mu/p_1} = 20$")
P.says("The ratio ${\\mu/(80 - p_1)}$ is " + "{:.2f}, {:.2f}, {:.2f} and {:.2f}".format(*(mu / (80 - p) for mu, p in path.items())))
near(best.cost - lp([10, 30], [[1, 1]], [100], [81, np.inf], equal=[True]).cost, 20)

# the figure: 308 px for 86 MW, 230 px for 2,000 dollars; every point of the three curves, the dots, the line of the cost
svg = re.search(r'id="fig-barrier">(.*?)</figure>', P.raw, re.S).group(1)
back = lambda x, y: ((x - 58) / 308 * 86, 1200 + (246 - y) / 230 * 2000)
p0 = low(phi)
curves = [np.array(re.findall(r"([\d.]+) ([\d.]+)", d), float) for d in re.findall(r'class="ln cx[^"]*" d="([^"]+)"', svg)]
dots = np.array(re.findall(r'cx="([\d.]+)" cy="([\d.]+)"', svg), float)
assert len(curves) == 3 and len(dots) == 3
for mu, curve, dot in zip((1000, 100, 10), curves, dots):
    f = lambda p: 3000 - 20 * p + mu * (phi(p) - phi(p0))
    for x, y in curve:
        p, v = back(x, y)
        q = np.linspace(p - 0.03, p + 0.03, 61)                                           # a tenth of a pixel to both sides
        w = [f(r) for r in q if 0 < r < 80] + [np.inf] * bool(q[0] <= 0 or q[-1] >= 80)
        assert min(w) - 1 <= v <= max(w) + 1, (mu, p, v)
    p, v = back(*dot)
    near(p, path[mu], 0.03)
    near(v, f(path[mu]), 1)
    near(f(p0), 3000 - 20 * p0, 1e-9)
    assert (f(np.linspace(0.5, 79.5, 400)) >= 3000 - 20 * np.linspace(0.5, 79.5, 400) - 1e-9).all()
line = [back(*map(float, q)) for q in re.findall(r"([\d.]+) ([\d.]+)", re.search(r'class="ln ink[^"]*" d="([^"]+)"', svg).group(1))]
near(np.abs(np.array(line) - [[0, 3000], [80, 1400]]).max(), 0, 1)

# the gap on the path: random quadratic programs with bounded sets; the barrier problem by a conic solver, the dual function as a minimum over all x
for _ in range(12):
    n, k = 4, 1
    F = rng.normal(size=(n, rng.integers(0, n + 1)))
    Q, c, A = F @ F.T, rng.normal(size=n), rng.normal(size=(k, n))
    G = np.vstack([rng.normal(size=(2, n)), np.eye(n), -np.eye(n)])
    inner = rng.uniform(-0.5, 0.5, n)
    h, b, m = np.r_[G[:2] @ inner + rng.uniform(0.2, 1, 2), np.ones(2 * n)], A @ inner, 2 + 2 * n
    mu, x = 10.0 ** rng.uniform(-2, 0), cp.Variable(n)
    cost = cp.quad_form(x, cp.psd_wrap(Q)) / 2 + c @ x
    q = cp.Problem(cp.Minimize(cost - mu * cp.sum(cp.log(h - G @ x))), [A @ x == b])
    q.solve(solver=cp.CLARABEL, tol_gap_abs=1e-11, tol_gap_rel=1e-11, tol_feas=1e-11)
    point, value = x.value, cost.value
    s = h - G @ point
    z = mu / s
    lam, off = np.linalg.lstsq(A.T, Q @ point + c + G.T @ z, rcond=None)[:2]
    near(np.abs(Q @ point + c + G.T @ z - A.T @ lam).max(), 0, 1e-4)                      # the perturbed KKT conditions
    L = lambda y: y @ Q @ y / 2 + c @ y + z @ (G @ y - h) + lam @ (b - A @ y)
    dual = min(L(point + 0.5 * rng.normal(size=n)) for _ in range(300))
    near(L(point), value - m * mu, 1e-6)
    assert dual >= L(point) - 1e-3
    star = cp.Problem(cp.Minimize(cost), [A @ x == b, G @ x <= h]).solve(solver=cp.CLARABEL)
    assert -1e-6 <= value - star <= m * mu + 1e-6
c100 = 3000 - 20 * path[100]
P.says(f"the dispatch costs ${c100:,.2f} and proves that none costs less than ${c100 - 300:,.2f}", f"Its true distance from the optimal cost is ${c100 - 1400:.2f}")

# equal costs: the largest product of slacks; the vertex and the two outputs between their limits
near(p0, (360 - np.sqrt(33600)) / 6, 1e-5)
near(1 / (80 - p0) + 1 / (100 - p0) - 1 / p0, 0, 1e-6)
for mu in (1000, 1, 0.01):
    near(low(lambda p: 1000 / mu + phi(p)), p0, 1e-4)
P.says(f"gives $p_1 = {p0:.2f}$ and $p_2 = {100 - p0:.2f}$, and the path stays there", "so every split with $0 \\le p_1 \\le 80$ costs $1,000")
tie = [lp([10 + e, 10], [[1, 1]], [100], [80, np.inf], equal=[True]).x for e in (-0.001, 0.001)]
assert np.allclose(tie, [[80, 20], [0, 100]])

# the KKT system: positive semidefinite on the null space only, negative curvature, exactly one solution
for turn in range(60):
    n, k = int(rng.integers(3, 6)), int(rng.integers(1, 3))
    A = rng.normal(size=(k, n))
    N = np.linalg.svd(A)[2][k:].T                                                        # a basis of the directions with A d = 0
    B, w = rng.normal(size=(n, n)), rng.uniform(0.2, 2, n - k) * (-1 if turn % 3 == 2 else 1)
    if turn % 3 == 2:
        w[1:] *= -1
    Y = A.T @ rng.normal(size=(k, n))
    R = np.linalg.qr(rng.normal(size=(n - k, n - k)))[0]
    Q = N @ R @ np.diag(w) @ R.T @ N.T - 3 * A.T @ A + Y + Y.T                             # not positive semidefinite in general
    c, b = rng.normal(size=n), rng.normal(size=k)
    K = np.block([[Q, -A.T], [A, np.zeros((k, k))]])
    x, lam = np.split(np.linalg.solve(K, np.r_[-c, b]), [n])
    f = lambda y: y @ Q @ y / 2 + c @ y
    assert np.linalg.eigvalsh(Q).min() < 0 and np.allclose(A @ x, b)
    others = x[:, None] + N @ rng.normal(size=(n - k, 400)) * 3
    values = np.array([f(y) for y in others.T])
    if turn % 3 == 2:
        d = N @ R[:, 0]
        assert d @ Q @ d < 0 and values.min() < f(x) and f(x + 1e4 * d) < -1e6
    else:
        assert values.min() >= f(x) - 1e-9
g = np.linalg.solve([[0.2, 0, -1], [0, 0.05, -1], [1, 1, 0]], [0, 0, 400])
P.says(f"$\\lambda = {g[2]:.0f}$ $/MWh, $p_1 = {g[0]:.0f}$ MW and $p_2 = {g[1]:.0f}$ MW, as in session 2", r"\begin{bmatrix} 0.2 & 0 & -1 \\ 0 & 0.05 & -1 \\ 1 & 1 & 0 \end{bmatrix}", f"{g[0]:.0f} and {g[1]:.0f} MW at {g[2]:.0f} $/MWh")
u, v = cp.Variable(nonneg=True), cp.Variable(nonneg=True)
cp.Problem(cp.Minimize(0.1 * u ** 2 + 0.025 * v ** 2), [u + v == 400]).solve(solver=cp.CLARABEL)
near(u.value, g[0], 1e-3)

# the reduced system against the whole one, at points that satisfy nothing; what a part of the step leaves of the violations
for _ in range(40):
    n, k, m = 4, 2, 7
    F = rng.normal(size=(n, 2))
    data = Q, c, A, b, G, h = F @ F.T, rng.normal(size=n), rng.normal(size=(k, n)), rng.normal(size=k), rng.normal(size=(m, n)), rng.normal(size=m)
    x, lam, s, z, mu = rng.normal(size=n), rng.normal(size=k), rng.uniform(0.1, 3, m), rng.uniform(0.1, 3, m), rng.uniform(0, 1)
    D, bar = np.diag(z / s), z + (mu - z * (h - G @ x)) / s
    d = np.linalg.solve(np.block([[Q + G.T @ D @ G, -A.T], [A, np.zeros((k, k))]]), np.r_[A.T @ lam - Q @ x - c - G.T @ bar, b - A @ x])
    ds = h - G @ x - s - G @ d[:n]
    dz = (mu - z * (s + ds)) / s
    full = newton(data, x, lam, s, z, mu)
    near(max(np.abs(np.r_[d, ds, dz] - np.concatenate([full[0], full[1], full[2], full[3]])).max(), 0), 0, 1e-7)
    a = rng.random()
    moved = [p + a * q for p, q in zip((x, lam, s, z), full)]
    near(violation(data, *moved) / violation(data, x, lam, s, z), 1 - a, 1e-7)
P.says("the fraction $1 - \\alpha$ of every violation of a linear equation remains")

# the steps that session 1 counted
one = Page("large-scale-optimization/01-draw-the-matrix").raw
chart = json.loads(re.search(r'<script type="application/json" class="cx-chart">(\{"kind":"line","x":\[1904.*?\})</script>', one).group(1))
steps = chart["series"]["Interior point"]
assert round(chart["x"][-1] / chart["x"][0]) == 12 and "7,616 rows" in one and abs(steps[chart["x"].index(7616)] - 45) <= 3
assert steps[-1] < 2 * steps[0]
P.says("their number less than doubled while the model grew twelvefold")

# the table behind the lab, in three outputs with their balance
lab = np.zeros((3, 3)), np.array([10.0, 30, 50]), np.ones((1, 3)), np.array([100.0]), np.vstack([-np.eye(3), np.eye(3)]), np.array([0.0, 0, 0, 80, 60, 60])
q3 = cp.Variable(3)
barrier = lambda mu: cp.Problem(cp.Minimize(lab[1] @ q3 / mu - cp.sum(cp.log(lab[5] - lab[4] @ q3))), [cp.sum(q3) == 100])
barrier(1000).solve(solver=cp.CLARABEL, tol_gap_abs=1e-12, tol_gap_rel=1e-12, tol_feas=1e-12)
z0, x0 = 1000 / (lab[5] - lab[4] @ q3.value), np.array([2.0, 58, 40])
lam0 = np.array([np.mean(lab[1] + lab[4].T @ z0)])
s0 = lab[5] - lab[4] @ x0
near(violation(lab, x0, lam0, s0, z0), 0, 1e-3)
near(s0 @ z0, 7386.6, 0.5)
words = {(0,): "0 in every step", (0.1,): "0.1 in every step", (0.5,): "0.5 in every step", (1, 0): "1 in the first step, then 0"}
for sigma, text in words.items():
    log = method(lab, sigma, x0, lam0, s0, z0, lambda x, lam, s, z: s @ z < 1, 60)
    P.says(f"<td>{text}</td><td>{', '.join(f'{100 * r[0]:.0f}%' for r in log[:3])}</td><td>{len(log)}</td>")
    near(np.abs(log[-1][1] - [80, 20, 0]).max(), 0, 0.1)
    if sigma == (1, 0):
        near(log[0][3] @ log[0][4], s0 @ z0, 1e-6)                                        # a step with sigma 1 leaves the gap where it is
P.says("The optimum is $(80, 20, 0)$", "can produce 80, 60 and 60 MW, and serve 100 MW")

# the answer to the discussion after the lab: the products relative to their mean, and the number that ends each step (it keeps one percent of its value)
straight, centered = (method(lab, sigma, x0, lam0, s0, z0, lambda x, lam, s, z: s @ z < 1, 60) for sigma in ((0,), (1, 0)))
relative = lambda s, z: 6 * s * z / (s @ z)
little = np.flatnonzero(relative(s0, z0) < 0.06)
assert list(little) == [0, 4], little                                                 # plant 1 at least 0, plant 2 at most 60
points = [(None, x0, lam0, s0, z0)] + straight
ended = [np.flatnonzero(np.abs(np.r_[q[3] / p[3], q[4] / p[4]] - 0.01) < 1e-6) for p, q in zip(points, straight)]
assert all(len(e) == 1 and e[0] - 6 in little for e in ended[:9]) and ended[9][0] < 6, ended
even = relative(*centered[0][3:])
assert 0.6 < even.min() < 0.65 and 1.5 < even.max() < 1.6, even
left = lambda log: 100 * (log[2][3] @ log[2][4]) / (s0 @ z0)
P.says("two of the six products are below 6% of the mean", "their multipliers cut the first nine steps short, and the first three steps go only {:.0f}%, {:.0f}% and {:.0f}% of the way".format(*(100 * r[0] for r in straight[:3])),
       "brings all six products to between 60% and 160% of the mean", "The next two, with $\\sigma = 0$, go {:.0f}% and {:.0f}% of the way".format(*(100 * r[0] for r in centered[1:3])),
       f"After three steps {left(centered):.0f}% of the gap is left, against {left(straight):.0f}% without centering")

# the cells: the dispatch of two plants, the two plants with equal costs, the planning models
run = cold(two(30.0), 0.1)
a, x, lam, s, z = run[-1]
near(x[0], 80, 1e-6), near(lam[0], 30, 1e-6), near(z[1], 20, 1e-6)
P.says(f" {len(run)} {x[0]:.2f} lam {lam[0]:.2f}, z2 {z[1]:.2f}", f"$\\lambda = {lam[0]:.0f}$ $/MWh for the load and $z_2 = {z[1]:.0f}$ $/MWh for the limit of plant 1")
start = [(None, np.zeros(2), None, np.array([1.0, 80, 1]), np.ones(3))] + run
for k in (0, 4, 8):
    P.says(f"{k} {start[k][1][0]:.2f} {start[k][3] @ start[k][4]:.2g} {run[k][0]:.2f}")
ends = {}
for sigma in (0.1, 0.5):
    ends[sigma] = cold(two(10.0), sigma)[-1][1]
    P.says(f"sigma {sigma}: {ends[sigma][0]:.2f} and {ends[sigma][1]:.2f} MW")
near(ends[0.5][0], p0, 0.005)
assert p0 - ends[0.1][0] > 3 and 0 < ends[0.1][0] < 80
P.says(f"the method stops at $({ends[0.1][0]:.2f}, {ends[0.1][1]:.2f})$, which is not the end of the path")
for size, m in (((3, 1), 1814), ((5, 1), 3852), ((5, 2), 7660)):
    c, A, b, ub = whole(mini(regions=size[0], weeks=size[1], step=3))
    v = lp(c, A, b, ub, solver="simplex").cost
    assert A.shape[0] + len(c) + np.isfinite(ub).sum() == m
    P.says(f"{m:,} {v:,.2f} {v:,.0f}")

# the error analysis
P.says("the cheap plant produces " + "{:.2f}, {:.2f}, {:.2f} and {:.2f} MW".format(*path.values()), "so at $\\mu = 1$ the cost is within $3 of the optimum", f"the path ends at $({p0:.2f}, {100 - p0:.2f})$")
assert 3000 - 20 * path[1] - 1400 < 3

# the path of one variable
wind = {mu: minimize_scalar(lambda p: -15 * p / mu - np.log(p) - np.log(50 - p), bounds=(1e-9, 50 - 1e-9), method="bounded", options={"xatol": 1e-11}).x for mu in (1e9, 900, 200, 0.5, 1e-6)}
P.answers("p-one", [wind[200], wind[900], 1 / 2])
near(wind[1e9], 25, 1e-3), near(wind[1e-6], 50, 1e-3)
near(200 / wind[200], 5, 1e-4), near(200 / (50 - wind[200]), 20, 1e-4)
near(-15 * wind[200] - 2 * 200, -1000, 1e-3), near(-15 * wind[200] + 750, 150, 1e-3)
assert -15 * wind[0.5] + 750 <= 1
far = lambda mu: 15 * minimize_scalar(lambda q: 15 * q / mu - np.log(q) - np.log(50 - q), bounds=(1e-9, 25), method="bounded", options={"xatol": 1e-13}).x      # q: the distance to 50 MW
assert far(1.001) < 1 < far(1.002) and all(far(a) < far(b) for a, b in zip((0.1, 0.5, 0.9), (0.5, 0.9, 1.001)))
P.says("For which $\\mu$ does [Proposition 5.2](#prop-gap-central-path){.cx-ref} guarantee a cost within $1 of the optimum?", "The cost itself is that close for every $\\mu \\le 1.001$")
P.says("$200/40 = 5$ for $p \\ge 0$ and $200/10 = 20$ for $p \\le 50$", "The cost is $-600$ and the gap $2 \\cdot 200 = 400$, so no output costs less than $-1{,}000$", "The point is $150 away from it", "at 25 MW. It ends at 50 MW")

# one step by hand, in the whole system; the optimum by another solver
hand = np.diag([1.0, 2]), np.zeros(2), np.array([[1.0, 1]]), np.array([30.0]), np.array([[1.0, 0]]), np.array([16.0])
now = np.array([10.0, 20]), np.array([40.0]), np.array([6.0]), np.array([30.0])
f = lambda p: p[0] ** 2 / 2 + p[1] ** 2
near(violation(hand, *now), 0)
d = newton(hand, *now, 36.0)
new = [p + q for p, q in zip(now, d)]
near(np.abs(d[0] - [3, -3]).max(), 0), near(d[1][0], -6), near(d[2][0], -3), near(d[3][0], -9)
near(6 / 3, 2), near(new[2] @ new[3], 63), near(violation(hand, *new), 0)
P.answers("p-step", [d[0][0], new[2] @ new[3], f(new[0]) - new[2] @ new[3]])
near(f(now[0]), 450), near(d[2][0] * d[3][0], 27)
near(np.abs(np.concatenate(newton(hand, *now, 180.0))).max(), 0)
e = cp.Variable(2)
near(cp.Problem(cp.Minimize(cp.square(e[0]) / 2 + cp.square(e[1])), [cp.sum(e) == 30, e[0] <= 16]).solve(solver=cp.CLARABEL), 324, 1e-4)
dual = lambda z, l: min(0.5 * p ** 2 + (z - l) * p for p in np.linspace(-60, 60, 120001)) + min(p ** 2 - l * p for p in np.linspace(-60, 60, 120001)) + 30 * l - 16 * z
near(dual(30, 40), 270, 1e-3), near(dual(21, 34), 310.5, 1e-3)
P.says("so the lower bound is 270", "$p = (13, 17)$, $\\lambda = 34$, $s = 3$ and $z = 21$. Its gap is 63, its cost 373.5 and its lower bound 310.5", "The optimal cost is 324, at $p = (16, 14)$", r"\begin{bmatrix} 24 \\ 0 \\ 0 \end{bmatrix}")

# a plan that serves too little: the program of the exercise in exact fractions
c, A, b, G, h = [10, 30], [1, 1], 100, [[-1, 0], [1, 0], [0, -1]], [0, 80, 0]


def gauss(M, r):
    n, M = len(r), [[Fr(v) for v in row] + [Fr(w)] for row, w in zip(M, r)]
    for i in range(n):
        p = next(j for j in range(i, n) if M[j][i] != 0)
        M[i], M[p] = M[p], M[i]
        M[i] = [v / M[i][i] for v in M[i]]
        M = [row if j == i else [v - row[i] * w for v, w in zip(row, M[i])] for j, row in enumerate(M)]
    return [row[-1] for row in M]


x, lam, s, z, table = [Fr(0)] * 2, Fr(0), [Fr(1), Fr(80), Fr(1)], [Fr(1)] * 3, []
while sum(p * q for p, q in zip(s, z)) > 0:
    M = [[0, 0, -1, 0, 0, 0] + [G[i][0] for i in range(3)], [0, 0, -1, 0, 0, 0] + [G[i][1] for i in range(3)], [1, 1, 0, 0, 0, 0, 0, 0, 0]]
    r = [lam - c[j] - sum(G[i][j] * z[i] for i in range(3)) for j in range(2)] + [b - x[0] - x[1]]
    for i in range(3):
        M.append([G[i][0], G[i][1], 0] + [int(i == j) for j in range(3)] + [0] * 3)
        r.append(h[i] - G[i][0] * x[0] - G[i][1] * x[1] - s[i])
    for i in range(3):
        M.append([0, 0, 0] + [z[i] if i == j else 0 for j in range(3)] + [s[i] if i == j else 0 for j in range(3)])
        r.append(-s[i] * z[i])
    d = gauss(M, r)
    a = min([Fr(1)] + [-p / q for p, q in zip(s + z, d[3:]) if q < 0])
    x, lam = [x[0] + a * d[0], x[1] + a * d[1]], lam + a * d[2]
    s, z = [p + a * q for p, q in zip(s, d[3:6])], [p + a * q for p, q in zip(z, d[6:9])]
    table.append((a, list(x), list(s), list(z)))
    if len(table) == 2:
        assert s[2] == 0 and z[2] > 0
assert len(table) == 3 and s[1] == s[2] == z[0] == 0
assert table[2][1][1] == (1 - table[2][0]) * table[1][1][1] < 0                        # with the slack at zero this output returns to its limit and goes no further
P.says("in one system, so it never divides by a slack", "So $p_2$ can return to 0 but never become positive", "In the code of this page $z_3/s_3$ would be a division by zero")
number = lambda v, n: "0" if v == 0 else f"{float(v):.{n}f}"
P.says(f"| 1 | {float(table[0][0]):.4f} | $({number(table[0][1][0], 2)}, {number(table[0][1][1], 2)})$ | $({number(table[0][2][0], 2)}, {number(table[0][2][1], 1)}, {number(table[0][2][2], 2)})$ | $(0, {number(table[0][3][1], 2)}, {number(table[0][3][2], 2)})$ |")
P.says(f"| 2 | {float(table[1][0]):.4f} | $({number(table[1][1][0], 2)}, {number(table[1][1][1], 2)})$ | $({number(table[1][2][0], 2)}, {number(table[1][2][1], 1)}, 0)$ | $(0, {number(table[1][3][1], 2)}, {number(table[1][3][2], 2)})$ |")
P.says(f"| 3 | {float(table[2][0]):.4f} | $({number(table[2][1][0], 1)}, {number(table[2][1][1], 2)})$ | $({number(table[2][2][0], 1)}, 0, 0)$ | $(0, {number(table[2][3][1], 2)}, {number(table[2][3][2], 1)})$ |")
left = 1
for a, *_ in table:
    left *= 1 - a
near(100 - x[0] - x[1], 100 * left, 1e-12)
P.answers("p-wall", [100 - x[0] - x[1]])
P.says(f"it reports $(80, -0.2)$ with a cost of ${float(10 * x[0] + 30 * x[1]):.0f}", "The outputs add up to %.1f MW" % float(x[0] + x[1]), "$100 \\cdot %.4f \\cdot %.4f \\cdot %.4f = 20.2$ MW" % tuple(float(1 - a) for a, *_ in table))

# the start from an old solution: the cells and the solution as printed; the counts of the text hold with room for another computer
cells = re.findall(r"::: \{\.cx-py[^\n]*\n```\{\.python\}\n(.*?)\n```", P.raw, re.S)
answer = re.search(r"\{#p-restart\}.*?::: cx-sol\n```\{\.python\}\n(.*?)\n```", P.raw, re.S).group(1)
space, out = {}, io.StringIO()
with contextlib.redirect_stdout(out):
    for code in cells + [answer]:
        exec(compile(code, "cell", "exec"), space)
grown = [[int(v) for v in row.split()[1:]] for row in out.getvalue().strip().split("\n")[-4:-1]]
assert all(38 <= r[0] <= 44 for r in grown) and 3 <= grown[0][1] <= 7 and 5 <= grown[1][1] <= 14 and 75 <= grown[2][1] <= 125 and all(9 <= r[2] <= 13 for r in grown), grown
try:                                                                                  # a run that does not meet the test returns no point
    space["interior_point"](space["planning"](3, 1)[0], sigma=0.5, tol=1e-4)
    raise AssertionError("200 steps are enough")
except RuntimeError as e:
    assert str(e) == "200 steps, and the test is not met"
short = [a < 0.05 for _, _, a in space["logs"][1][:10]]
assert sum(short) >= 7
P.answers("p-restart", [grown[1][0], grown[2][2]])
P.says("a handful of steps at 0.1% growth, between 6 and 12 at 1%, and about a hundred at 10%", "Between 10 and 12 steps in all three cases", "most of the first steps go less than 5% of the way")
now, old = lp(*whole(mini(regions=3, weeks=1, step=3))), lp(*whole(mini(regions=3, weeks=1, step=3, scenarios=[(1.01, 40, 1, 1)])))
base = whole(mini(regions=3, weeks=1, step=3))[2]
near(np.abs(whole(mini(regions=3, weeks=1, step=3, scenarios=[(1.01, 40, 1, 1)]))[2] - np.where(base > 0, 1.01 * base, base)).max(), 0, 1e-9)      # only the load grows

# the end of the path: random linear programs with a whole face of optimal points
for turn in range(8):
    n, free = 4, int(rng.integers(1, 4))
    c = np.r_[np.zeros(free), rng.uniform(0.5, 2, n - free)]                              # the first variables cost nothing: every value of theirs is optimal
    G = np.vstack([-np.eye(n), np.eye(n), np.r_[rng.uniform(0.2, 1, n)]])
    h = np.r_[np.zeros(n), rng.uniform(1, 3, n), 0]
    h[-1] = 0.6 * G[-1, :free] @ h[n:n + free] + 0.1
    v = cp.Variable(n)
    face = cp.Problem(cp.Maximize(cp.sum(cp.log((h - G @ v)[[i for i in range(2 * n + 1) if not free <= i < n]]))), [v[free:] == 0])
    face.solve(solver=cp.CLARABEL)
    center = v.value.copy()
    mu = 1e-5
    cp.Problem(cp.Minimize(c @ v / mu - cp.sum(cp.log(h - G @ v))), []).solve(solver=cp.CLARABEL)
    near(np.abs(v.value - center).max(), 0, 2e-3)
    t = h - G @ center
    for _ in range(20):                                                                  # any optimal point: the ratios of the slacks add up to their number
        y = np.r_[rng.uniform(0, 1, free) * h[n:n + free], np.zeros(n - free)]
        if (G @ y <= h).all():
            keep = [i for i in range(2 * n + 1) if not free <= i < n]
            assert np.prod((h - G @ y)[keep]) <= np.prod(t[keep]) * (1 + 1e-6)
# the sums of the exercise at every mu, for two plants with equal costs and any optimal point
for mu in (1000.0, 1.0):
    s = np.array([p0, 80 - p0, 100 - p0])
    z = mu / s
    for other in ([80, 20], [0, 100], [33, 67]):
        t = np.array([other[0], 80 - other[0], other[1]])
        near((t / s).sum() + (0 / z).sum(), 3, 1e-5)                                      # the optimal multipliers are zero
P.answers("p-center", [80 / p0 + 20 / (100 - p0)])
P.says("$\\bar s = (%.2f, %.2f, %.2f)$" % (p0, 80 - p0, 100 - p0), "$80/%.2f + 0 + 20/%.2f = 3$" % (p0, 100 - p0))
P.done()
