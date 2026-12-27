"""Numbers of session 3 of the second course: each is computed here from the statement of the problem, by another method than on the page, then looked for there."""
import contextlib
import io
import itertools
import os
import re

import cvxpy as cp
import highspy
import numpy as np
import scipy.sparse as sp
from meridia import lp, mini, whole
from page_numbers import Page, near

os.environ["COURSE_NO_PLOT"] = "1"
P = Page("large-scale-optimization/03-certificates")
rng = np.random.default_rng(3)


def certificate(A, b):
    """the largest constant b'y of a certificate with multipliers of at most 1, by the program of the last exercise, not by a ray of the solver"""
    A, b = np.asarray(A, float), np.asarray(b, float)
    return lp(-b, -A.T, np.zeros(A.shape[1]), ub=1.0)


def shape(G, g, turns=7200):
    """extreme points and extreme rays of {y in R^2: G y <= g}: the unique answers of linear programs in many directions, and the ends of the wedge of directions"""
    G, g = np.asarray(G, float), np.asarray(g, float)
    points = set()
    for t in np.linspace(0, 2 * np.pi, 180, endpoint=False) + 0.0123:
        s = lp([-np.cos(t), -np.sin(t)], -G, -g, lb=-np.inf)
        if s.status == "optimal":
            points.add(tuple(np.round(s.x, 6) + 0.0))
    t = np.linspace(-np.pi, np.pi, turns, endpoint=False)
    d = np.array([np.cos(t), np.sin(t)])
    inside = t[(G @ d <= 1e-9).all(axis=0)]
    ends = [inside.min(), inside.max()]
    return sorted(points), [np.array([np.cos(e), np.sin(e)]) / max(abs(np.cos(e)), abs(np.sin(e))) for e in ends]


# the opening vote and the first example
assert whole(mini(regions=5, weeks=4, step=3))[1].shape[0] == 7616                       # the model of session 1
P.says("a planning model with 7,616 rows")
A, b = np.array([[1, 1], [-1, 0], [0, -1]], float), np.array([150, -100, -30], float)
most = -lp([-1, -1], A[1:], b[1:]).cost
y = np.linalg.solve(np.vstack([A.T, [1, 0, 0]]), [0, 0, 1])                              # the only multipliers that cancel both variables, up to scale
near(y @ b, 150 - most)
P.says(f"here $({y[0]:.0f}, {y[1]:.0f}, {y[2]:.0f})$", f"On the right $150 - 100 - 30 = {y @ b:.0f}$ remains", f"their sum, $0 \\ge {y @ b:.0f}$", f"no plant can serve {y @ b:.0f} MW of the load")
P.says(f"a false statement such as $0 \\ge {y @ b:.0f}$ remains")

# Farkas' lemma and its corollary on random systems with small integers: exactly one statement, and the dual is unbounded whenever it has a point
seen = set()
for _ in range(400):
    m, n = rng.integers(1, 6), rng.integers(1, 5)
    R, r, c = rng.integers(-3, 4, (m, n)).astype(float), rng.integers(-4, 5, m).astype(float), rng.integers(-2, 4, n).astype(float)
    a_true, s = lp(np.zeros(n), R, r).status == "optimal", certificate(R, r)
    b_true = -s.cost > 1e-7
    assert a_true != b_true, (R, r)
    dual = lp(-r, -R.T, -c)                                                              # max r'y with R'y <= c, as a minimum
    primal = lp(c, R, r).status
    if b_true:
        assert (s.x >= 0).all() and (R.T @ s.x <= 1e-9).all() and primal == "infeasible"
        assert dual.status in ("unbounded", "infeasible"), dual.status
        if (c >= 0).all():
            assert dual.status == "unbounded"
        seen.add(dual.status)
        # a certificate at an extreme point of the certificates with b'y = 1: at most n + 1 rows
        v = lp(rng.random(m), np.vstack([-R.T, r]), np.r_[np.zeros(n), 1.0], equal=[False] * n + [True])
        assert v.status == "optimal" and (v.x > 1e-9).sum() <= n + 1
    elif dual.status == "unbounded":
        raise AssertionError("a feasible program with an unbounded dual")
assert seen == {"unbounded", "infeasible"}                                               # both cases of the vote occur
assert lp([-1], [[0]], [1]).status == "infeasible" and lp([-1], [[0]], [1]).status == "infeasible"   # min -x, 0 x >= 1; max y, 0 y <= -1, that is -0 y >= 1
P.says(r"the program of minimizing $-x$ subject to $0 \cdot x \ge 1$, $x \ge 0$ is infeasible, and so is its dual, which requires $0 \cdot y \le -1$", "with $c = -1$, $A = 0$ and $b = 1$")

# region A: the two searches at every cap, and the table behind the first lab
F = np.array([[1, 1], [-1, -0.4]])
for E in np.arange(5, 61, 2.5):
    ok = lp([0, 0], F, [100, -E]).status == "optimal"
    assert ok == (E >= 40) and (-certificate(F, [100, -E]).cost > 1e-9) == (E < 40)
    assert (np.array([0.4, 1]) @ [100, -E] > 0) == (E < 40)                              # one pair for every cap below 40 t
word = lambda v: ("\u2212" if v < 0 else "") + f"{abs(v):g}"
for E, y, text in ((20, (0.5, 0.5), "nothing, gas remains"), (20, (0.3, 1), "no dispatch exists"), (20, (0.4, 1), "no dispatch exists"), (45, (0.4, 1), "nothing: 100 MWh from gas is a dispatch")):
    a, k = np.round(np.array(y) @ F, 9) + 0.0, y[0] * 100 - y[1] * E
    assert (max(a) <= 0 and k > 0) == text.startswith("no ")
    P.says(f"<td>{E} t</td><td>{y[0]:g} and {y[1]:g}</td><td>{word(a[0])} coal {'+' if a[1] >= 0 else chr(8722)} {abs(a[1]):g} gas ≥ {word(round(k, 9))}</td><td>{text}</td>")
assert (F @ [0, 100] >= [100, -45]).all()

# the figure of the walks: 80 px for one unit, the origin at (50, 256)
svg = re.search(r'id="fig-walks">(.*?)</figure>', P.raw, re.S).group(1)
at = lambda x, y: (50 + 80 * x, 256 - 80 * y)
for x, y in ((0, 2), (2, 0), (1, 1), (3, 1)):
    assert 'cx="%g" cy="%g"' % at(x, y) in svg, (x, y)
assert "M50 16V96L210 256H366" in svg and "M50 96L50 16L366 16L366 256L210 256Z" in svg
near(np.linalg.norm(0.5 * np.array([2, 0]) + 0.5 * np.array([0, 2]) + 2 * np.array([1, 0]) - [3, 1]), 0)
near(np.linalg.norm(np.array([2, 0]) + [1, 0] + [0, 1] - np.array([3, 1])), 0)
assert "½ (2, 0) + ½ (0, 2) + 2 (1, 0), and (2, 0) + (1, 0) + (0, 1)" in svg.replace("&nbsp;", " ")
points, rays = shape([[-1, 0], [0, -1], [-1, -1]], [0, 0, -2])
assert points == [(0.0, 2.0), (2.0, 0.0)] and np.allclose(rays, [[1, 0], [0, 1]], atol=1e-6)

# the representation theorem in three dimensions: the points of random polyhedra are sums of the corners and rays found by brute force
for _ in range(40):
    G = np.vstack([rng.integers(-2, 3, (3, 3)), np.eye(3)]).astype(float)
    g = np.r_[rng.integers(-4, 2, 3), 0, 0, 0].astype(float)                             # G x >= g, x >= 0
    if lp(np.zeros(3), G, g).status != "optimal":
        continue
    X = [np.linalg.solve(G[list(k)], g[list(k)]) for k in itertools.combinations(range(6), 3) if abs(np.linalg.det(G[list(k)])) > 1e-9]
    X = [x for x in X if (G @ x >= g - 1e-9).all()]
    D = [s * np.cross(G[i], G[j]) for i, j in itertools.combinations(range(6), 2) for s in (1, -1)]
    D = [d for d in D if np.abs(d).max() > 1e-9 and (G @ d >= -1e-9).all()]
    assert X
    M = np.vstack([np.array(X + D).T, np.r_[np.ones(len(X)), np.zeros(len(D))]])
    for _ in range(12):
        x = lp(rng.normal(size=3), np.vstack([G, -np.ones(3)]), np.r_[g, -rng.uniform(5, 40)])   # a point on the boundary of a cut-off part
        if x.status == "optimal":
            assert lp(np.zeros(M.shape[1]), M, np.r_[x.x, 1], equal=np.ones(4, bool)).status == "optimal"

# the cost of a tighter cap: corners, rays, feasibility, the formula against the solver
G, g = [[1, -1], [1, -0.4], [-1, 0], [0, -1]], [20, 50, 0, 0]
points, rays = shape(G, g, 720000)
assert points == [(0.0, 0.0), (20.0, 0.0), (70.0, 50.0)] and np.allclose(rays, [[0.4, 1], [0, 1]], atol=2e-5)
P.says("They are $(0, 0)$, $(20, 0)$ and $(70, 50)$", "The extreme ones are $(0, 1)$ and $(0.4, 1)$", "the rays have the values $-E$ and $40 - E$")
cost = lambda E, D=100: lp([20, 50], F, [D, -E])
for E in np.arange(40, 141, 2.5):
    near(cost(E).cost, max(0, 2000, 7000 - 50 * E))
    assert 2.5 < E and (np.array([100, -E]) @ [0, 1] < 0) and (np.array([100, -E]) @ [0.4, 1] <= 1e-9)
P.says(r"$v = \max\{0,\ 2{,}000,\ 7{,}000 - 50E\}$", f"coal alone serves the load for ${cost(100).cost:,.0f}", f"Under a cap of 60 tonnes the least cost is ${cost(60).cost:,.0f}")
near(cost(70).cost - cost(71).cost, 50)
near((50 - 20) / (1 - 0.4), 50)
P.says("each tonne less costs $50: a megawatt-hour moved from coal to gas costs $30 and saves 0.6 tonnes")
assert cost(99.9).cost > 2000 + 1 and abs(cost(100.1).cost - 2000) < 1e-9

# convexity of the value function in the load and the cap together
for _ in range(200):
    p, q, t = rng.uniform([0, 0], [150, 150]), rng.uniform([0, 0], [150, 150]), rng.random()
    v = [lp([20, 50], F, [d, -e]) for d, e in (p, q, t * p + (1 - t) * q)]
    if all(s.status == "optimal" for s in v[:2]):
        assert v[2].status == "optimal" and v[2].cost <= t * v[0].cost + (1 - t) * v[1].cost + 1e-7

# the table behind the second lab: the weights give the pair back, the bound is the sum
gens = {"(20, 0)": (20, 0), "(70, 50)": (70, 50), "the ray (0, 1)": (0, 1), "the ray (0.4, 1)": (0.4, 1)}
for E, pair, w in ((60, (56, 40), {"(20, 0)": 0.28, "(70, 50)": 0.72, "the ray (0, 1)": 4}), (60, (70, 50), {"(70, 50)": 1}), (100, (45, 25), {"(20, 0)": 0.5, "(70, 50)": 0.5}), (30, (90, 100), {"(70, 50)": 1, "the ray (0.4, 1)": 50})):
    near(np.abs(sum(v * np.array(gens[k]) for k, v in w.items()) - pair).max(), 0)
    near(sum(v for k, v in w.items() if "ray" not in k), 1)
    bound, s = 100 * pair[0] - E * pair[1], cost(E)
    near(bound, sum(v * (100 * gens[k][0] - E * gens[k][1]) for k, v in w.items()))
    least = f"${s.cost:,.0f}" if s.status == "optimal" else "no dispatch"
    if s.status == "optimal":
        assert bound <= s.cost + 1e-9
    P.says(f"<td>{E} t</td><td>${pair[0]}/MWh, ${pair[1]}/t</td><td>{', '.join(f'{v:g} of {k}' for k, v in w.items())}</td><td>${bound:,.0f}</td><td>{least}</td>")

# the first cell: what it prints, the sign of a row typed with <=, cvxpy without multipliers
P.says("infeasible: two plants, 150 MW multipliers [1. 1. 1.] coefficients [0. 0.] constant 20", "infeasible: 100 MWh, cap 20 t multipliers [0.4 1. ] coefficients [-0.6 0. ] constant 20")
H = highspy.Highs()
H.setOptionValue("output_flag", False)
x = [H.addVariable(lb=0) for _ in range(2)]
H.addConstrs([x[0] + x[1] >= 150, x[0] <= 100, x[1] <= 30])
H.run()
r = H.getDualRay()
assert r[1] and np.allclose(np.array(r[2]) / r[2][0], [1, -1, -1])
P.says("with a minus sign: $(1, -1, -1)$ for the first system")
p = cp.Variable(2, nonneg=True)
rows = [cp.sum(p) >= 150, p[0] <= 100, p[1] <= 30]
for solver in (cp.HIGHS, cp.CLARABEL):
    q = cp.Problem(cp.Minimize(20 * p[0] + 50 * p[1]), rows)
    q.solve(solver=solver)
    assert q.status == "infeasible" and all(k.dual_value is None for k in rows)
P.says("CVXPY returns no multipliers for an infeasible problem")

# the second cell
P.says("[[ 0. 0.] [20. 0.] [70. 50.]]", "demand cap corners solver", *(f"{D} {E} {max(0, 20 * D, 70 * D - 50 * E):,.0f} {cost(E, D).cost:,.0f}" for D, E in ((100, 40), (100, 60), (100, 120), (150, 80), (200, 90))))

# the cells with other data: a system that has a dispatch, a cap without one, other steps of the week, a plan that serves everything
cell = {k: re.search(r"#%s .*?```\{\.python\}\n(.*?)\n```" % k, P.raw, re.S).group(1) for k in ("cell-ray", "cell-corners", "cell-week")}


def printed(page, code, old="", new=""):
    assert old in code
    with contextlib.redirect_stdout(io.StringIO()) as out:
        exec(code.replace(old, new), page)
    return out.getvalue()


page = {}
assert "optimal: two plants, 120 MW\n" in printed(dict(page), cell["cell-ray"].replace("plants, 150 MW", "plants, 120 MW"), "[150, -100, -30]", "[120, -100, -30]")
printed(page, cell["cell-ray"])
assert re.search(r"100 +30 +5,500 +inf\n", printed(dict(page), cell["cell-corners"], "(100, 40)", "(100, 30)"))   # the corners alone do not see it: a ray does
near(max(0, 20 * 100, 70 * 100 - 50 * 30), 5500)
printed(page, cell["cell-corners"])
said = printed(dict(page), cell["cell-week"], "mini(**size, step=3)", "mini(**size, step=6)")
assert re.search(r"of 28 periods: no dispatch\n[\d.]+ GW missing on day [1-7], (0|6|12|18):00\n", said)
assert printed(dict(page), cell["cell-week"], "mini(**size, step=24)", "mini(**size, step=3)") == "0 of 56 periods: no dispatch\n"

# the plan from daily averages: the missing power by the sets of regions, not by a linear program; the proof is unique; the plan too
size = dict(regions=3, weeks=1, shed=False)
days, hours = mini(**size, step=24), mini(**size, step=3)
c, M, h, ub = whole(days)
best = lp(c, M, h, ub)
k = len(days.cx)
M2, h2 = sp.vstack([M, -sp.csr_matrix(c)], format="csr"), np.append(h, -(best.cost + 1e-6))
wide = max(-lp(-e, M2, h2, ub).cost - lp(e, M2, h2, ub).cost for e in np.eye(len(c))[:k])
assert wide < 1e-3, wide                                                                 # GW, over all optimal plans
week, names, links = hours.blocks[0], hours.regions, [s.split("-") for s in hours.links]
need, m, R = week.h - week.T @ best.x[:k], len(hours.row_names), 3
assert m == R + 3 * R + 2 * len(links)
short, nation = [], []
for t in range(hours.periods):
    d = need[t * m:(t + 1) * m]
    worst = {}
    for S in itertools.chain(*(itertools.combinations(range(R), n) for n in range(1, R + 1))):
        v = sum(d[i] + d[R + 3 * i:R + 3 * i + 3].sum() for i in S)
        for j, (a, z) in enumerate(links):
            i, o = names.index(a) in S, names.index(z) in S
            v += d[R + 3 * R + j] if o and not i else d[R + 3 * R + len(links) + j] if i and not o else 0
        worst[S] = v
    short.append(max(0.0, max(worst.values())))
    nation.append(max(0.0, worst[tuple(range(R))]))
short = np.array(short)
bad, w = int((short > 1e-6).sum()), int(short.argmax())
assert np.allclose(short, nation, atol=1e-6)                                             # the whole nation is short: no line is part of any proof
assert {3 * (t % 8) for t in np.flatnonzero(short > 1e-6)} <= {0, 3, 6, 18, 21}, sorted({3 * (t % 8) for t in np.flatnonzero(short > 1e-6)})
P.says(f"{bad} of {hours.periods} periods: no dispatch", f"{short[w]:.1f} GW missing on day {w // 8 + 1}, {w % 8 * 3}:00")
n, d = len(hours.col_names), need[w * m:(w + 1) * m]
W = week.W[w * m:(w + 1) * m, w * n:(w + 1) * n].toarray()
top = -d @ certificate(W, d).x
near(-top, short[w], 1e-6)
face = np.vstack([-W.T, d]), np.r_[np.zeros(n), short[w] - 1e-7]                         # all certificates with the largest constant
lo = np.array([lp(e, *face, ub=1.0).cost for e in np.eye(m)])
hi = np.array([-lp(-e, *face, ub=1.0).cost for e in np.eye(m)])
assert (hi - lo).max() < 1e-4                                                            # only one, so the printed rows do not depend on the solver
used = [r for r, v in zip(hours.row_names, lo) if v > 0.5]
P.says(f"{len(used)} rows prove it, {sum('link' in r for r in used)} are links")
assert len(used) == R + 3 * R

# the error analysis
for y, coef, k in (((2, 1, 1), (1, 1), 170), ((2, 2, 2), (0, 0), 40)):
    assert tuple(np.array(y) @ A) == coef and np.array(y) @ b == k
P.says("the larger constant $300 - 130 = 170$", r"The sum is $p_1 + p_2 \ge 170$", r"$(2, 2, 2)$ gives $0 \ge 40$")

# a budget that is too small: wind 2 and gas 1 million dollars per MW
Q, q = np.array([[1, 1], [-2, -1], [0, -1]], float), np.array([90, -100, -40], float)
y = np.linalg.solve(np.vstack([Q.T, [0, 1, 0]]), [0, 0, 1])
s = lp([2, 1], [[1, 1], [0, -1]], [90, -40])
P.answers("p-budget", [y[0], y @ q, s.cost])
near(s.cost - 100, y @ q)
P.says(f"The multipliers $({y[0]:.0f}, {y[1]:.0f}, {y[2]:.0f})$ give $0 \\ge 180 - 100 - 40 = {y @ q:.0f}$", f"{s.x[0]:.0f} MW of wind and {s.x[1]:.0f} MW of gas cost $100 + 40 = {s.cost:.0f}$ million dollars", f"$0 \\ge {s.cost:.0f} - B$")

# a supplier without emissions
points, rays = shape(G + [[1, 0]], g + [90])
assert points == [(0.0, 0.0), (20.0, 0.0), (70.0, 50.0), (90.0, 100.0)] and np.allclose(rays, [[0, 1], [0, 1]], atol=1e-6)
three = lambda D, E: lp([20, 50, 90], [[1, 1, 1], [-1, -0.4, 0]], [D, -E])
P.answers("p-backstop", [points[-1][1], three(100, 30).cost, three(120, 60).cost])
P.says("The new one is $(90, 100)$", "Only the ray $(0, 1)$ is left")
for E in np.arange(0, 141, 5.0):
    near(three(100, E).cost, max(0, 2000, 7000 - 50 * E, 9000 - 100 * E), 1e-6)
for D in np.arange(0, 201, 5.0):
    near(three(D, 60).cost, max(0, 20 * D, 70 * D - 3000, 90 * D - 6000), 1e-6)
P.says(r"$\max\{0,\ 2{,}000,\ 7{,}000 - 50E,\ 9{,}000 - 100E\}$, which is $6,000 at 30 tonnes", r"$\max\{0,\ 20D,\ 70D - 3{,}000,\ 90D - 6{,}000\}$, with kinks at 60 and 150 MWh, and $5,400 at 120 MWh")
near(three(100, 20).cost - three(100, 21).cost, 100)
near((90 - 50) / 0.4, 100)
more = three(121, 60).x - three(120, 60).x
near(more[1], 5 / 3)
near(more[0], -2 / 3)
P.says("it takes 5/3 MWh more gas and 2/3 MWh less coal", "one more megawatt-hour costs $70")

# a proof against an existing dispatch
P.answers("p-sign", [most])
e = np.array([120, -100, -30])
assert (A @ [100, 20] >= e).all() and tuple(-A.sum(axis=0)) == (0, 0) and -e.sum() == 10
P.says("The dispatch $(100, 20)$ satisfies all three rows", f"any load up to {most:.0f} MW", r"They add up to $0 \le 10$", r"reports $0 \ge 10$")

# five zones: the solution's program, then every cut and every strengthened line with a program of its own
code = re.search(r"\{#p-zones\}.*?```\{\.python\}\n(.*?)\n```", P.raw, re.S).group(1)
out, space = io.StringIO(), dict(np=np, lp=lp, combinations=itertools.combinations)          # the names that the cells of the page provide
with contextlib.redirect_stdout(out):
    exec(compile(code, "p-zones", "exec"), space)
printed = out.getvalue().strip().split("\n")
assert printed == ["20 MW: ['balance B', 'balance C', 'plant B', 'plant C', 'line AB', 'line AC', 'back CD']", "20 MW short: BC"], printed
plant, load = dict(A=400, B=60, C=40, D=250, E=100), dict(A=150, B=160, C=130, D=120, E=90)
limit = {"AB": 80, "AC": 50, "BC": 60, "CD": 40, "DE": 50, "AE": 70}
table = lambda name, d: P.says("| " + name + " | " + " | ".join(str(v) for v in d.values()) + " |")
table("Plants, MW", plant)
table("Load, MW", load)
table("Limit, MW", limit)
P.says(f"The plants can produce {sum(plant.values())} MW, the load is {sum(load.values())} MW")


def unserved(limit):
    """the least unserved load of the five zones: outputs, signed flows and load not served"""
    g, f, u = cp.Variable(5), cp.Variable(6), cp.Variable(5, nonneg=True)
    net = [sum(f[j] * ((z == l[1]) - (z == l[0])) for j, l in enumerate(limit)) for z in "ABCDE"]
    q = cp.Problem(cp.Minimize(cp.sum(u)), [g >= 0, g <= list(plant.values()), cp.abs(f) <= list(limit.values()), *(g[i] + net[i] + u[i] >= load[z] for i, z in enumerate("ABCDE"))])
    q.solve(solver=cp.HIGHS)
    return q.value


cuts = {}
for size in range(1, 6):
    for S in itertools.combinations("ABCDE", size):
        cuts["".join(S)] = sum(load[z] - plant[z] for z in S) - sum(u for l, u in limit.items() if (l[0] in S) != (l[1] in S))
positive = {S: v for S, v in cuts.items() if v > 0}
assert len(cuts) == 31 and positive == {"BC": 20} and all(cuts[z] <= 0 for z in "ABCDE")
near(unserved(limit), 20, 1e-6)
P.answers("p-zones", [positive["BC"], len(positive)])
P.says(f"$0 \\ge {load['B'] + load['C']} - {plant['B'] + plant['C']} - {limit['AB'] + limit['AC'] + limit['CD']} = 20$", "In the sum of these seven rows only the three flows that leave the pair remain, each with the coefficient $-1$", "this makes 17 variables", "There are 31 nonempty sets of zones")
# the seven rows with two flows for each line: p, then the flow along a line and against it
seven = np.zeros(5 + 12)
for z in "BC":
    seven["ABCDE".index(z)] += 1 - 1                    # the balance and the row of the plant
    for j, l in enumerate(limit):
        seven[5 + 2 * j] += (z == l[1]) - (z == l[0])
        seven[6 + 2 * j] += (z == l[0]) - (z == l[1])
for j, l in enumerate(limit):
    if (l[0] in "BC") != (l[1] in "BC"):
        seven[5 + 2 * j if l[1] in "BC" else 6 + 2 * j] -= 1
assert sorted(seven)[:3] == [-1, -1, -1] and not np.any(np.sort(seven)[3:])
for line in limit:
    helps = unserved({**limit, line: limit[line] + 20}) < 1e-6
    assert helps == (line in ("AB", "AC", "CD")), line
    near(unserved({**limit, line: limit[line] + 10}), 10 if helps else 20, 1e-6)
near(unserved({**limit, "AB": 87, "AC": 58, "CD": 45}), 0, 1e-6)                         # 7 + 8 + 5 MW on the three lines together
near(unserved({**limit, "BC": 1000}), 20, 1e-6)
P.says("The lines AB, AC and CD need 20 MW more in total, on any of them")

# the least violation: another modeling language and solver, the largest constant with multipliers of at most 1, random systems
x, s = cp.Variable(2, nonneg=True), cp.Variable(3, nonneg=True)
rows = [A @ x + s >= b]
q = cp.Problem(cp.Minimize(cp.sum(s)), rows)
q.solve(solver=cp.CLARABEL)
P.answers("p-violation", [q.value])
near(np.abs(rows[0].dual_value - 1).max(), 0, 1e-5)
P.says("For the three rows it is 20 MW, at $y = (1, 1, 1)$")
for _ in range(100):
    m, n = rng.integers(1, 6), rng.integers(1, 5)
    R, r = rng.integers(-3, 4, (m, n)).astype(float), rng.integers(-4, 5, m).astype(float)
    v = lp(np.r_[np.zeros(n), np.ones(m)], np.hstack([R, np.eye(m)]), r)
    assert v.status == "optimal" and (v.cost < 1e-9) == (lp(np.zeros(n), R, r).status == "optimal")
    near(v.cost, -certificate(R, r).cost, 1e-6)

# the last question: an integer row, and a convex constraint without a certificate
assert lp([0], [[2]], [1], ub=[5], equal=[True]).status == "optimal" and lp([0], [[2]], [1], ub=[5], equal=[True], integer=[True]).status == "infeasible"
for mu in (0.0, 1.0, 1e3):
    assert 0 <= (mu * np.exp(-np.arange(0, 800, 50.0))).min() < 1e-300
P.done()
