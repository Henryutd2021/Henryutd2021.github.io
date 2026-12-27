"""Numbers of session 9 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

Every small model is solved by cvxpy from the text of the page, its relaxation and its integer version, and the point is shown to be unique by moving over
the optimal set. "Ideal" is checked by listing all vertices of the relaxation: they must all have a binary u or z. The programs of the page are run as they
stand there and compared with these models, the solution of the last exercise included."""
import contextlib
import io
import itertools
import re

import cvxpy as cp
import highspy
import numpy as np
import scipy.sparse as sp
from page_numbers import Page, near

P = Page("large-scale-optimization/09-tight-formulations")
rng = np.random.default_rng(9)
ETA = 0.9
money = lambda v, d=2: f"{v:,.{d}f}"


def best(objective, rows, points=()):
    """the largest value of a linear objective; for each expression in points its smallest and largest value over the optimal set"""
    p = cp.Problem(cp.Maximize(objective), rows)
    p.solve(solver=cp.HIGHS)
    if p.status != "optimal":
        return None
    out = [p.value]
    for e in points:
        ends = []
        for sense in (cp.Minimize, cp.Maximize):
            q = cp.Problem(sense(e), rows + [objective >= p.value - 1e-9])
            q.solve(solver=cp.HIGHS)
            ends.append(q.value)
        out.append(tuple(ends))
    return out


def vertices(A, b):
    """all vertices of {x : A x <= b}"""
    A, b = np.asarray(A, float), np.asarray(b, float)
    out = set()
    for S in itertools.combinations(range(len(b)), A.shape[1]):
        M = A[list(S)]
        if abs(np.linalg.det(M)) > 1e-10:
            x = np.linalg.solve(M, b[list(S)])
            if np.all(A @ x <= b + 1e-9):
                out.add(tuple(np.round(x, 9) + 0.0))
    return sorted(out)


# ------------------------------------------------------------------------------------- the store: vote, proposition, example, figure, lab, error analysis
def schedule(price, M=None, whole=False, energy=2.0, fee=0.0, extra=False, points=False):
    """profit, charging and discharging of a store of 1 MW that starts and ends empty (so one hour ends as it began)"""
    price, T = np.asarray(price, float), len(price)
    c, d, z = cp.Variable(T), cp.Variable(T), cp.Variable(T, boolean=whole)
    E = cp.hstack([0, cp.cumsum(ETA * c - d / ETA)])
    rows = [c >= 0, d >= 0, c <= 1, d <= 1, E >= 0, E <= energy, E[T] == 0, z >= 0, z <= 1]
    if M is not None:
        rows += [c <= M * z, d <= M * (1 - z)]
    if extra:
        rows += [E[:-1] + ETA * c <= energy, d / ETA <= E[:-1]]
    value = price @ (d - c) - fee * cp.sum(c + d)
    if points:
        return best(value, rows, [c[0], d[0], z[0]])
    best(value, rows)
    return float(price @ (d.value - c.value)), c.value, d.value


back = ETA * ETA
near(back, 0.81)
P.says("loses 10% of the energy when it charges and another 10% when it discharges", "takes 1 kWh less from the grid and returns 0.81 kWh less", f"{1 - back:.2f} kWh is no longer lost")
P.says("8.8% of the day-ahead intervals of 2024 had a negative price, up from 2.6% in 2023", "page 134")
assert P.raw.count('#v-both data-answer="B"') == 1

# the proposition on 60 random days, and its step: less of both at the same stored energy is worth more at a positive price
for _ in range(60):
    T, day = 12, None
    day = rng.uniform(-40, 60, T)
    _, c, d = schedule(day, energy=rng.uniform(0.5, 4))
    assert all(min(c[t], d[t]) < 1e-6 for t in range(T) if day[t] > 0)
assert any(min(c[t], d[t]) > 1e-3 for _ in range(20) for day in [rng.uniform(-40, 60, 12)] for _, c, d in [schedule(day)] for t in range(12))     # and at negative prices it does happen
eps = 0.01
near(ETA * eps - (ETA**2 * eps) / ETA, 0)
near(-(-eps) + (-(ETA**2) * eps), (1 - ETA**2) * eps)

v, c, d, _ = schedule([-20], points=True)
near(v, 3.8), near(c[0], 1), near(c[1], 1), near(d[0], 0.81), near(d[1], 0.81)
P.says("The best schedule has $P^{\\mathrm{ch}} = 1$ and $P^{\\mathrm{dis}} = 0.81$ MW", "paid for the 0.19 MWh that it destroys: $20 \\cdot 0.19 = 3.80$ dollars")
kept = lambda c, d, M: any(c <= M * z and d <= M * (1 - z) for z in (0, 1))
for M in (1, 1.5, 3, 10):
    near(schedule([-20], M, whole=True)[0], 0, 1e-6)
    assert all(kept(c, d, M) == (c * d == 0) for c in np.linspace(0, 1, 11) for d in np.linspace(0, 1, 11))      # it loses the schedules that do both, and no other
assert not kept(1, 0, 0.9)
P.says("For every $M \\ge 1$ the model loses only the schedules that do both at once. In this hour one power is then zero, so by the balance the other is zero too, and the store earns $0")
v, c, d, _ = schedule([-20], 10, points=True)
near(v, 3.8), near(c[0], c[1], 1e-6), near(1 + back, 1.81)
near(schedule([-20], 1.81)[0], 3.8, 1e-6)
assert schedule([-20], 1.8)[0] < 3.79
P.says("$P^{\\mathrm{ch}} + P^{\\mathrm{dis}} \\le 10$, and the store never wants more than 1.81 MW in total. The relaxation still earns $3.80")
tight, c, d, z = schedule([-20], 1, points=True)
for a, b in ((c, 1 / 1.81), (d, 0.81 / 1.81), (z, 1 / 1.81)):
    near(a[0], b, 1e-6), near(a[1], b, 1e-6)
near(tight, 3.8 / 1.81)
P.says("$1.81\\,P^{\\mathrm{ch}} \\le 1$", f"$P^{{\\mathrm{{ch}}}} = {c[0]:.2f}$ MW with $z = {z[0]:.2f}$, and it earns ${tight:.2f}")
P.says(f"In neither part does the store end the hour as full as it began. The ${tight:.2f} that remains", f"charging at 1 MW, with weight {z[0]:.2f}, and discharging at 1 MW")
P.says("charges 1 MW and discharges 0.81 MW in the same hour. It is paid $20 \\cdot 0.19 = 3.80$ dollars", "the relaxation gives $2.10 at $z = 0.55$", "with $M = 10$ it still reports $3.80", "The integer optimum is 0")
P.says("$3.80 with $M = 10$ and $2.10 with $M = 1$, against an integer optimum of $0")
P.says("<td>Store at −20 $/MWh, profit</td><td>M = 10 MW</td><td>$3.80</td><td>$0</td>", "<td>Store at −20 $/MWh, profit</td><td>M = 1 MW</td><td>$2.10</td><td>$0</td>")
# with z between 0 and 1 the two limits say c + d <= M and nothing else
for _ in range(300):
    M, a, b = rng.uniform(0.5, 4), *rng.uniform(0, 3, 2)
    assert (max(a / M, 0) <= min(1 - b / M, 1)) == (a + b <= M)
# the limits with M = 1 are ideal, with M = 10 and the power limits they are not: vertices of the relaxation in (c, d, z)
rule = lambda M: ([[-1, 0, 0], [0, -1, 0], [1, 0, -M], [0, 1, M], [1, 0, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1]], [0, 0, 0, M, 1, 1, 0, 1])
assert all(v[2] in (0, 1) for v in vertices(*rule(1))) and any(0 < v[2] < 1 for v in vertices(*rule(10)))

# Figure: the drawing in its own units, 200 pixels per MW on the left, 220 per unit of u and 2 per MW on the right
X, Y = (lambda c: f"{52 + 200 * c:.1f}".removesuffix(".0")), (lambda d: f"{256 - 200 * d:.1f}".removesuffix(".0"))
P.says(f'<circle class="dt cx" cx="{X(1)}" cy="{Y(0.81)}" r="6"/>', f'<circle class="dt cx" cx="{X(1 / 1.81)}" cy="{Y(0.81 / 1.81)}" r="6"/>', 'cx="52" cy="256" r="6"', '<path class="fl cx" d="M52 256H252L52 56Z"/>', '<path class="fl cx faint" d="M52 256H252V56H52Z"/>')
near(256 - 200 * 0.81 * 1.25, 53.5)
P.says("M52 256L302 53.5", "$3.80</text>", "$2.10</text>", "$0</text>")
U = lambda u, p: (f"{372 + 220 * u:.0f}", f"{256 - 2 * p:.0f}")
P.says('d="M372 256L%s %sH592V%sZ"' % (*U(100 / 200, 100), U(1, 40)[1]), 'd="M372 256L%s %sV%sZ"' % (*U(1, 100), U(1, 40)[1]), 'cx="%s" cy="%s"' % U(0.5, 100), 'cx="%s" cy="%s"' % U(0.6, 30), 'cx="%s" cy="%s"' % U(1, 50),
       'd="M372 256L%s %s"' % U(0.6, 120), 'd="M372 256L%s %s"' % U(1, 50), "at 50 MW it is a solution, at 200 MW it is not", "M = 200</text>", "to 200 MW</text>")

# ------------------------------------------------------------------------------------- one unit: the hull, the split, two formulations compared
unit = lambda M: ([[40, -1], [-M, 1], [0, 1], [-1, 0], [1, 0]], [0, 0, 100, 0, 1])                 # rows in (u, P), rating included
assert all(v[0] in (0, 1) for v in vertices(*unit(100))) and vertices(*unit(100)) == [(0, 0), (1, 40), (1, 100)]
for M in (101, 200, 1000):
    assert (round(100 / M, 9), 100) in vertices(*unit(M))
P.says("$S = \\{(0, 0)\\} \\cup \\{(1, P) : 40 \\le P \\le 100\\}$", "40u \\le P \\le 100u", "With $P \\le 100$ and $P \\le Mu$ for some $M > 100$ the solutions are the same, but the hull is lost", "$u = 100/M$, $P = 100$ is feasible", "Split $(u, P) = (0.6,\\ 30\\ \\text{MW})$ and $(0.5,\\ 100\\ \\text{MW})$")
near(30 / 0.6, 50), near(100 / 0.5, 200)
assert 40 <= 30 / 0.6 <= 100 and not 100 / 0.5 <= 100
in_hull = lambda u, p: 40 * u <= p <= 100 * u
assert in_hull(0.6, 30) and not in_hull(0.5, 100)
low = lambda A, b, cost: min(np.dot(cost, v) for v in vertices(A, b))
for _ in range(200):                                                                              # (a) and (c) of the comparison
    cost = rng.normal(size=2) * [100, 1]
    exact = min(0, cost[0] + 40 * cost[1], cost[0] + 100 * cost[1])
    assert low(*unit(1000), cost) <= low(*unit(200), cost) + 1e-9 <= low(*unit(100), cost) + 2e-9
    near(low(*unit(100), cost), exact, 1e-7)
site_rows = lambda Mb, Ms: ([[-1, 0], [0, -1], [1 / Mb, 1 / Ms], [-1, 1], [1, -1]], [0, 0, 1, 2, 4])   # (buy, sell) with the balance; for (b): neither contains the other
one_wins = [low(*site_rows(4, 10), cost) - low(*site_rows(10, 2), cost) for cost in rng.normal(size=(200, 2))]
assert min(one_wins) < -1e-6 and max(one_wins) > 1e-6
near(low(*unit(100), [1, 1]), low(*unit(200), [1, 1]))                                            # for some costs the tighter one gives the same bound
P.says("The tighter formulation gives a bound that is at least as good at every node of the search tree", "gives a bound that is at least as good for every cost, and the convex hull gives the best")

# ------------------------------------------------------------------------------------- McCormick
corner = lambda x, y, xl, xu, yl, yu: (max(xl * y + yl * x - xl * yl, xu * y + yu * x - xu * yu), min(xu * y + yl * x - xu * yl, xl * y + yu * x - xl * yu))
for _ in range(500):
    xl, yl = rng.uniform(-3, 2, 2)
    xu, yu = xl + rng.uniform(0.1, 4), yl + rng.uniform(0.1, 4)
    x, y = rng.uniform(xl, xu), rng.uniform(yl, yu)
    a, b = corner(x, y, xl, xu, yl, yu)
    assert a <= x * y + 1e-9 and x * y <= b + 1e-9
    for q in ((xl, y), (xu, y), (x, yl), (x, yu)):
        a, b = corner(*q, xl, xu, yl, yu)
        near(a, q[0] * q[1], 1e-9), near(b, q[0] * q[1], 1e-9)
    a, b = corner((xl + xu) / 2, (yl + yu) / 2, xl, xu, yl, yu)
    near(b - a, (xu - xl) * (yu - yl) / 2, 1e-9)
assert corner(1, 1.5, 0, 2, 0, 3) == (0, 3) and corner(1, 1.5, 0, 1, 0, 3) == (1.5, 1.5) and corner(1, 1.5, 1, 2, 0, 3) == (1.5, 1.5)
P.says("Let $0 \\le x \\le 2$ and $0 \\le y \\le 3$, and consider $x = 1$, $y = 1.5$", "$w \\ge 0$ and $w \\ge 3 + 3 - 6 = 0$", "give $w \\le 3$ and $w \\le 3$. The relaxation allows every $w$ from 0 to 3, and the product is 1.5", "so only $w = 1.5$ is left")
top = 100.0                                                                                        # u P: the four inequalities are the hull, vertices in (u, P, w)
product = ([[0, 0, -1], [-top, 0, 1], [top, 1, -1], [0, -1, 1], [-1, 0, 0], [1, 0, 0]], [0, 0, top, 0, 0, 1])
assert all(v[0] in (0, 1) and abs(v[2] - v[0] * v[1]) < 1e-9 for v in vertices(*product)) and len(vertices(*product)) == 4


# ------------------------------------------------------------------------------------- Patient A: the site
def site(Mb=None, Ms=None, whole=False, load=4, sun=6, line=10, buy=30, sell=50):
    b, s, g, z = cp.Variable(), cp.Variable(), cp.Variable(), cp.Variable(boolean=whole)
    rows = [b >= 0, s >= 0, g >= 0, g <= sun, b <= line, s <= line, b + g == load + s, z >= 0, z <= 1]
    if Mb:
        rows += [b <= Mb * z, s <= Ms * (1 - z)]
    return best(sell * s - buy * b, rows, [b, s] + ([z] if Mb else []))


(v0, b0, s0), (v1, b1, s1, z1), (v2, b2, s2, z2) = site(), site(10, 10), site(4, 2)
for pair, value in ((b0, 8), (s0, 10), (b1, 4), (s1, 6), (z1, 0.4), (b2, 0), (s2, 2)):
    near(pair[0], value, 1e-6), near(pair[1], value, 1e-6)
plan = site(10, 10, whole=True)[0]
b, s, g = cp.Variable(), cp.Variable(), cp.Variable()
balance = [b >= 0, s >= 0, g >= 0, g <= 6, b <= 10, s <= 10, b + g == 4 + s]
Mb, Ms = best(b, balance + [s == 0])[0], best(s, balance + [b == 0])[0]
near(plan, 100), near(v2, plan)
P.answers("p-site", [Mb, Ms, v2])
P.says("a load of 4 MW, solar panels that can produce up to 6 MW this hour, and a grid connection of 10 MW. It buys at $30/MWh and sells at $50/MWh", f"an income of ${v0:.0f} for the hour", f"the relaxation still reports ${v1:.0f}")
P.says("it buys 8 MW and sells 10, which gives $500 - 240 = 260$ dollars", "takes $z = 0.4$, buys 4 MW and sells 6: $300 - 120 = 180$ dollars", "at most its surplus, $6 - 4 = 2$ MW", "$P^{\\mathrm{buy}} \\le 4z$ and $P^{\\mathrm{sell}} \\le 2(1 - z)$ the relaxation gives $100")
near(v0, 260), near(v1, 180)
full = lambda Mb, Ms: ([[-1, 0, 0], [0, -1, 0], [1, 0, -Mb], [0, 1, Ms], [-1, 1, 0], [1, -1, 0], [0, 0, -1], [0, 0, 1]], [0, 0, 0, Ms, 2, 4, 0, 1])
assert all(v[2] in (0, 1) for v in vertices(*full(4, 2))) and any(0 < v[2] < 1 for v in vertices(*full(10, 10)))     # ideal after the repair, the balance included
P.says("<td>Site, income</td><td>M = 10 and 10 MW</td><td>$180</td><td>$100</td>", "<td>Site, income</td><td>M = 4 and 2 MW</td><td>$100</td><td>$100</td>")


# ------------------------------------------------------------------------------------- Patient B: the unit
def commit(M, whole=False, load=70):
    u, p, q = cp.Variable(boolean=whole), cp.Variable(), cp.Variable()
    rows = [u >= 0, u <= 1, p >= 40 * u, p <= M * u, p <= 100, q >= 0, p + q == load]
    r = best(-(1000 * u + 20 * p + 50 * q), rows, [u, p])
    return -r[0], r[1], r[2]


cost = {M: commit(M) for M in (1000, 100, 70, 60)}
for M, (total, u, p) in cost.items():
    near(u[0], u[1], 1e-6), near(p[0], p[1], 1e-5), near(u[0], min(1, 70 / M), 1e-6)
exact = commit(1000, whole=True)[0]
near(exact, 2400), near(commit(60, whole=True)[0], 2700), near(cost[60][0], 2700)
smallest = min(M for M in range(41, 101) if abs(commit(M, whole=True)[0] - exact) < 1e-6)
P.answers("p-unit", [cost[100][0], smallest, commit(60, whole=True)[0]])
P.says("A unit costs $1,000 for the hour if it is on, plus $20/MWh. It runs between 40 and 100 MW. The load is 70 MW. What the unit does not deliver is bought at $50/MWh", "$40u \\le P \\le 1,000u$", f"reports $u = {cost[1000][1][0]:.2f}$ and ${money(cost[1000][0], 0)}. The best known plan costs ${money(exact, 0)}")
P.says("The model pays 7% of the fixed cost", "$70 + 20 \\cdot 70 = 1,470$ dollars", f"gives $M = 100$, $u = {cost[100][1][0]:.1f}$ and ${money(cost[100][0], 0)}", f"With $M = 70$ the relaxation has $u = 1$ and costs ${money(cost[70][0], 0)}", f"With $M = 60$ the model reports ${money(cost[60][0], 0)} as its optimum: 60 MW from the unit and 10 MW bought")
near(cost[60][2][0], 60, 1e-5)
P.says("<td>Unit, cost</td><td>M = 1,000 MW</td><td>$1,470</td><td>$2,400</td>", "<td>Unit, cost</td><td>M = 70 MW</td><td>$2,400</td><td>$2,400</td>")


# ------------------------------------------------------------------------------------- Patient C: the revenue
def revenue(a, b):
    x, y, w = cp.Variable(), cp.Variable(), cp.Variable()
    lo, hi = 3 - 1.5 * b, 3 - 1.5 * a
    rows = [x >= a, x <= b, y == 3 - 1.5 * x, w >= a * y + lo * x - a * lo, w >= b * y + hi * x - b * hi, w <= b * y + lo * x - b * lo, w <= a * y + hi * x - a * hi]
    return best(w, rows, [x, y])


whole, left, right = revenue(0, 2), revenue(0, 1), revenue(1, 2)
near(whole[0], 3), near(whole[1][0], 1, 1e-6), near(whole[1][1], 1, 1e-6), near(whole[2][0], 1.5, 1e-6)
truth = max(x * (3 - 1.5 * x) for x in np.linspace(0, 2, 2001))
P.answers("p-revenue", [1 * (3 - 1.5), left[0], right[0]])
near(truth, 1.5, 1e-9), near(whole[0] / (1 * (3 - 1.5)), 2)
P.says("a revenue that is twice the true value")
P.says("$y = 3 - 1.5x$", "the relaxation reports $x = 1$, $y = 1.5$ and $w = 3$", "For $0 \\le x \\le 1$ the price lies between 1.5 and 3, and the third inequality reads $w \\le y + 1.5x - 1.5 = 1.5$", "For $1 \\le x \\le 2$ the price lies between 0 and 1.5, and the fourth reads $w \\le y + 1.5x - 1.5 = 1.5$")
near(100 * 15, 1500 * truth / 1.5)
P.says("no output earns more than $1,500 an hour, and 100 MW at $15/MWh earns exactly that", "<td>Product, revenue</td><td>0 to 200 MW</td><td>$3,000</td><td>$1,500</td>", "<td>Product, revenue</td><td>0 to 100 and 100 to 200 MW</td><td>$1,500</td><td>$1,500</td>")

# ------------------------------------------------------------------------------------- the programs of the page, run as they stand there
cells = re.findall(r"\{\.cx-py[^\n]*\n```\{\.python\}\n(.*?)```", P.raw, re.S)
names = {}
for cell in cells:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(cell, "cell", "exec"), names)
assert len(cells) == 3
day = names["day"]
assert len(day) == 24 and (day < 0).sum() == 8 and day.min() == -26 and not (day == 0).any()
P.says("Twenty-four hours, eight of them with a negative price")
table = {}
for label, o in (("no rule", {}), ("relaxed, M = 10", dict(M=10)), ("relaxed, M = 1", dict(M=1)), ("integer, M = 10", dict(M=10, whole=True)), ("integer, M = 1", dict(M=1, whole=True)), ("fee of 1 $/MWh", dict(fee=1)), ("fee of 3 $/MWh", dict(fee=3))):
    v, c, d = schedule(day, **o)
    c2, d2 = names["store"](day, **o)
    near(day @ (d2 - c2), v, 1e-5), near(np.abs(c - c2).max() + np.abs(d - d2).max(), 0, 2e-5)            # the same schedule from two models
    table[label] = v, int(np.sum((c > 1e-5) & (d > 1e-5)))
    P.says(f"{v:6.2f} $ {table[label][1]} hours {label}")
limit = (1 - back) / (1 + back) * 26
P.says("Doing both gains $0.19\\,|\\lambda|$ and pays the fee on 1.81 MWh, so on this day a fee above $%.2f is certain to prevent it" % limit, f"with a fee of $3 the store earns ${table['fee of 3 $/MWh'][0]:.2f} in the market, but the best schedule earns ${table['integer, M = 1'][0]:.2f}")
for fee in (2.74, 4, 8):
    _, c, d = schedule(day, fee=fee)
    assert np.all(np.minimum(c, d) < 1e-6)
curve = {M: (schedule(day, M)[0], schedule(day, M, whole=True)[0]) for M in (0.5, 0.8, 0.9, 1, 1.3, 1.81, 2.5)}
for M in (0.8, 1, 2.5):
    P.says(f"M = {M:.1f} MW: relaxed {curve[M][0]:.2f} $, integer {curve[M][1]:.2f} $")
near(curve[1.81][0], curve[2.5][0], 1e-5), near(curve[1][1], curve[2.5][1], 1e-5)
assert curve[0.5][0] < curve[0.8][0] < curve[0.9][0] < curve[1][0] < curve[1.3][0] < curve[1.81][0] and curve[0.5][1] < curve[0.8][1] < curve[0.9][1] < curve[1][1] - 0.5
P.says("Down to 1.81 MW a smaller $M$ changes nothing. From there down to 1 MW it tightens the bound. Below 1 MW both curves fall")

# ------------------------------------------------------------------------------------- the exercises
box = (1, 3, 0, 4)
a, b = corner(2, 1, *box)
grid = max((np.subtract(*corner(x, y, *box)[::-1]), x, y) for x in np.linspace(1, 3, 81) for y in np.linspace(0, 4, 161))
P.answers("p-heat", [a, b, grid[0]])
assert grid[1:] == (2, 2) and corner(2, 1, 1.5, 2.5, 0, 4) == (1.5, 2.5)
near(np.subtract(*corner(2, 2, 1.5, 2.5, 0, 4)[::-1]), 2)
near(max(np.subtract(*corner(x, y, 1.5, 2.5, 0, 4)[::-1]) for x in np.linspace(1.5, 2.5, 41) for y in np.linspace(0, 4, 81)), 2)
for x, y in rng.uniform([1, 0], [3, 4], (200, 2)):
    near(np.subtract(*corner(x, y, *box)[::-1]), min(2 * y, 4 * (3 - x), 4 * (x - 1), 2 * (4 - y)), 1e-9)
P.says("$1 \\cdot 1 + 0 \\cdot 2 - 0 = 1$ and $3 \\cdot 1 + 4 \\cdot 2 - 12 = -1$", "$3 \\cdot 1 + 0 \\cdot 2 - 0 = 3$ and $1 \\cdot 1 + 4 \\cdot 2 - 4 = 5$", "So $1 \\le w \\le 3$, and the product is 2", "$1.5 \\le w \\le 2.5$", "falls from 4 to 2")


def size(up, down, f, whole=False):
    a, b, z = cp.Variable(), cp.Variable(), cp.Variable(boolean=whole)
    return best(a + b, [a >= 0, b >= 0, a - b == f, a <= up * z, b <= down * (1 - z), z >= 0, z <= 1])[0]


P.answers("p-three", [size(100, 60, 0)])
near(size(100, 100, 0), 100), near(60 + (100 - 60) * 60 / 160, 75)
for f in (-60, -20, 0, 35, 100):
    near(size(100, 60, f, whole=True), abs(f), 1e-5), near(size(100, 60, f), 60 + 40 * (f + 60) / 160, 1e-5)
P.says("$s/100 + s/60 \\le 1$, so $s = 37.5$ and $w = 75$", "from $(-60, 60)$ to $(100, 100)$", "With 100 in place of 60 the relaxation would allow $w = 100$")
near(37.5 / 100 + 37.5 / 60, 1)


def network(M, built=None):
    """least cost of the two regions with the big-M constant M in the last constraint; built fixes x"""
    x, a, b, f1, f2, t = cp.Variable(boolean=True), cp.Variable(), cp.Variable(), cp.Variable(), cp.Variable(), cp.Variable()
    rows = [a >= 0, a <= 300, b >= 0, a == f1 + f2, b + f1 + f2 == 150, f1 == 10 * t, cp.abs(f1) <= 150, cp.abs(f2) <= 200 * x, cp.abs(f2 - 20 * t) <= M * (1 - x)]
    p = cp.Problem(cp.Minimize(20 * a + 50 * b + 1000 * x), rows + ([] if built is None else [x == built]))
    p.solve(solver=cp.HIGHS)
    return p.value, round(float(x.value)), float(f1.value), float(f2.value)


planner, without, right_one = network(200), network(200, 0), network(300)
f1 = best(10 * (t := cp.Variable()), [cp.abs(10 * t) <= 150, cp.abs(20 * t) <= 200])[0]
valid = min(M for M in range(200, 401, 5) if abs(network(M, 0)[0] - network(10000, 0)[0]) < 1e-6)
P.answers("p-line", [f1, valid, right_one[0]])
assert planner[1] == 1 and right_one[1] == 0
for got, want in zip(planner[2:] + without[2:] + right_one[2:], (50, 100, 100, 0, 150, 0)):
    near(got, want, 1e-5)
near(planner[0], 4000, 1e-5), near(without[0], 4500, 1e-5), near(right_one[0], 3000, 1e-5)
near(best(20 * t, [cp.abs(10 * t) <= 150])[0], valid, 1e-5)           # without the line the flow is 0 and the difference reaches the constant
P.says("The quantity that the constant must bound is $f_2 - 20\\,\\delta$, which can be larger than the flow")
P.says("$2,000 + 2,500 = 4,500$ dollars", "50 MW on the old line and 100 MW on the new one, for $3,000 + 1,000 = 4,000$ dollars", "The old line allows 15 degrees, so the constant is 300", "the total cost is $3,000, and nothing is built")

# the last exercise: (a) on random schedules, (b) all vertices of one hour have a binary z exactly with the two inequalities, (c) its code
hour = lambda top, extra: ([[-1, 0, 0, 0], [1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 0], [0, 1, 0, -1], [0, 0, 1, 1], [0, 0, 0, -1], [0, 0, 0, 1], [1, ETA, -1 / ETA, 0], [-1, -ETA, 1 / ETA, 0]] + ([[1, ETA, 0, 0], [-1, 0, 1 / ETA, 0]] if extra else []),
                           [0, top, 0, 0, 0, 1, 0, 1, top, 0] + ([top, 0] if extra else []))
for top in (1 / ETA, 1.5, 2, 6):
    assert all(v[3] in (0, 1) for v in vertices(*hour(top, True))) and any(0 < v[3] < 1 for v in vertices(*hour(top, False)))
assert any(0 < v[3] < 1 for v in vertices(*hour(0.8, True)))                                       # and the condition on the size of the store is needed
for _ in range(2000):
    top, e, p, sign = rng.uniform(0.5, 4), 0, rng.uniform(0, 1), rng.integers(2)
    e = rng.uniform(0, top)
    after = e + ETA * p if sign else e - p / ETA
    if 0 <= after <= top:
        assert e + ETA * p * sign <= top + 1e-12 and p * (1 - sign) / ETA <= e + 1e-12
code = re.search(r"\{#p-rest\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
line = "    A, b = [-energy, energy], [np.full(T, -2), np.zeros(T)]\n"
assert cells[0].count(line) == 1
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(cells[0].replace(line, line + code), "solution", "exec"), names)
c, d = names["store"](day, 1)
value, _, _ = schedule(day, 1, extra=True)
near(day @ (d - c), value, 1e-5), near(value, table["integer, M = 1"][0], 1e-5)
assert np.all(np.minimum(c, d) < 1e-6)
P.answers("p-rest", [value])
P.says(f"falls from ${table['relaxed, M = 1'][0]:.2f} to ${value:.2f}, the integer optimum, and in no hour does the store do both")
left_over = [schedule(q, 1, extra=True)[0] - schedule(q, 1, whole=True)[0] for q in rng.uniform(-40, 60, (25, 24))]
assert min(left_over) > -1e-5 and max(left_over) > 0.01                                             # on other days a gap can remain

# ------------------------------------------------------------------------------------- the data, as the page states them: the numbers typed into the models above
P.says("at most 1 MW each, with an efficiency of $\\eta = 0.9$ each way", "& 0 \\le P^{\\mathrm{ch}}_t \\le 1 \\\\ & 0 \\le P^{\\mathrm{dis}}_t \\le 1", "so $0.9\\,P^{\\mathrm{ch}} = P^{\\mathrm{dis}} / 0.9$ and $P^{\\mathrm{dis}} = 0.81\\,P^{\\mathrm{ch}}$",
       "is off or runs between 40 and 100 MW", "The store has a power of 1 MW. A colleague writes $M = 10$ in both limits", "Its linear program reports an income of $260 for the hour",
       "with $P^{\\mathrm{buy}} \\le 10z$ and $P^{\\mathrm{sell}} \\le 10(1 - z)$", "The model contains $P \\le 100$ and links output and commitment by $40u \\le P \\le 1{,}000u$",
       "chooses an output $x$ between 0 and 2, in units of 100 MW", "in units of $10/MWh", "the McCormick inequalities for $0 \\le x \\le 2$ and $0 \\le y \\le 3$",
       "a flow $1 \\le x \\le 3$ and a temperature drop $0 \\le y \\le 4$", "allow at $x = 2$, $y = 1$", "halved to $1.5 \\le x \\le 2.5$", "$0 \\le P \\le 80$ MW", "with $-60 \\le f \\le 100$ MW", "$w \\le 80u$ and $w \\le P$",
       "0 \\le f^+ \\le 100z \\\\ 0 \\le f^- \\le 60(1 - z)", "Region A has a plant with 300 MW at $20/MWh. Region B needs 150 MW and has a plant at $50/MWh", "a susceptance of 10 MW per degree and a limit of 150 MW joins them",
       "a susceptance of 20 MW per degree and a limit of 200 MW. It would cost $1,000 for this hour", "f_1 &= 10\\,\\delta, \\quad |f_1| \\le 150", "|f_2| &\\le 200\\,x", "|f_2 - 20\\,\\delta| &\\le 200\\,(1 - x)", "Let $\\overline E \\ge 1/\\eta$",
       "A store of 1 MW with an efficiency of 90% each way faces a price of −20 $/MWh for one hour", "and $M = 10$ is a safe choice", "with $M = 10$ it still reports")

# ------------------------------------------------------------------------------------- numbers that the page says more than once, and the statements that are tested above
for x, y in rng.uniform([1, 0], [3, 4], (50, 2)):                                                  # the four widths of exercise 9.4, one by one
    low, high = (1 * y + 0 * x - 0, 3 * y + 4 * x - 12), (3 * y + 0 * x - 0, 1 * y + 4 * x - 4)
    near(high[0] - low[0], 2 * y), near(high[0] - low[1], 4 * (3 - x)), near(high[1] - low[0], 4 * (x - 1)), near(high[1] - low[1], 2 * (4 - y))
P.says("The first upper bound minus the first lower bound is $(x^U - x^L)(y - y^L) = 2y$, and the first upper bound minus the second lower bound is $(y^U - y^L)(x^U - x) = 4(3 - x)$. The second upper bound gives $4(x - 1)$ and $2(4 - y)$",
       "at $(%g, %g)$, where all four are %g." % (*grid[1:], grid[0]), "(c) At $(2, 1)$ the bounds become", "the widest interval, at $(2, 2)$, falls from 4 to 2")
P.says("A megawatt-hour bought at $30 and sold at $50 earns $20 without any sun", "**Cause.** With $M = 10$ on both sides the relaxation takes", f"the site buys at most its load, {Mb:.0f} MW",
       f"$P \\le 1,000u$ allows 70 MW at $u = {cost[1000][1][0]:.2f}$", f"so the output never exceeds the load of {smallest} MW", "a unit that is 7% on", "Relaxation with $M = 100$", "Cost that the model reports with $M = 60$",
       f"$w = {whole[0]:.0f}$, but $xy = {whole[2][0]:.1f}$", "Actual revenue at $x = 1$", "Largest $w$ in the relaxation for $0 \\le x \\le 1$", "Largest $w$ in the relaxation for $1 \\le x \\le 2$",
       "Cut the range at $x = 1$.", "$u = 1$ leaves $40 \\le P \\le 100$", "$40 \\le P/u \\le 100$, so both parts belong to $S$", "Is a constant of 10 a safe choice?", "One hour at a price of −20 $/MWh", "**Relaxation, $M = 10$.** A solver starts with $0 \\le z \\le 1$",
       "**Relaxation, $M = 1$.** Now $P^{\\mathrm{ch}} + P^{\\mathrm{dis}} \\le 1$, and with the balance")
P.says("because no flow on the new line exceeds 200 MW", f"the last constraint becomes $|20\\,\\delta| \\le 200$, so $|\\delta| \\le {f1 / 10:.0f}$ and $f_1 \\le {f1:.0f}$ MW", f"It serves B with {without[2]:.0f} MW from A and {150 - without[2]:.0f} MW from its own plant",
       "With the new line it brings all 150 MW from A", "The constant must cover the largest value of $|20\\,\\delta|$ without the line", f"With this constant the old line carries {right_one[2]:.0f} MW alone", "the constant must bound is $f_2 - 20\\,\\delta$", "is to fix $x = 0$ and compare the cost",
       "Largest $w$ at $f = 0$ in part (c)", "the largest $w$ that your relaxation allows at $f = 0$", "At $f = 0$ the relaxation has")
P.says("Let $0 < \\eta < 1$. Every optimal schedule of $\\eqref{eq-store}$ satisfies $P^{\\mathrm{ch}}_t P^{\\mathrm{dis}}_t = 0$ in every hour $t$ with $\\lambda_t > 0$.", "Lower $P^{\\mathrm{ch}}_t$ by $\\varepsilon$ and $P^{\\mathrm{dis}}_t$ by $\\eta^2 \\varepsilon$",
       "gives up $\\eta^2 \\varepsilon / \\eta = \\eta \\varepsilon$ less", "The profit rises by $\\lambda_t (1 - \\eta^2)\\, \\varepsilon > 0$", "sells only $\\eta^2 \\varepsilon$ less", "At $\\lambda_t < 0$ the same step in the other direction",
       "E_t = E_{t-1} + \\eta P^{\\mathrm{ch}}_t - P^{\\mathrm{dis}}_t / \\eta \\\\ & 0 \\le E_t \\le \\overline E, \\quad E_T = E_0", "0 \\le a &\\le M_a z \\\\ 0 \\le b &\\le M_b (1 - z)",
       "(a) If $Q_1 \\subseteq Q_2$, then $v_2(c) \\le v_1(c) \\le v_S(c)$ for every $c$.", "(b) If $Q_1 \\not\\subseteq Q_2$, then $v_1(c) < v_2(c)$ for at least one $c$.", "With the cost $c = a$, $v_1(a) \\le a^\\top \\hat q < \\beta \\le v_2(a)$",
       "$(u, P) = (1 - u)\\,(0, 0) + u\\,(1, P/u)$", "Their weights are $1 - u$ and $u$", "0 \\le w &\\le \\overline P u \\\\ P - \\overline P (1 - u) \\le w &\\le P", "is the average of $(1, \\tfrac{w}{u}, \\tfrac{w}{u})$ and $(0, \\tfrac{P - w}{1 - u}, 0)$ with weights $u$ and $1 - u$",
       "$0 \\le w \\le \\overline P u$, and $0 \\le P - w \\le \\overline P(1 - u)$", "the width $\\tfrac12 (x^U - x^L)(y^U - y^L)$",
       "E_{t-1} + \\eta\\, P^{\\mathrm{ch}}_t &\\le \\overline E \\\\ P^{\\mathrm{dis}}_t / \\eta &\\le E_{t-1}", "In model $\\eqref{eq-store}$ with the binary $z_t$ and $M = 1$", "is row $t - 1$ of the matrix `energy`", "row `2 * T - 1`. The relaxation with $M = 1$ falls")

# ------------------------------------------------------------------------------------- the questions: what the solver does with a loose or a huge constant
h = highspy.Highs()
near(h.getOptionValue("mip_feasibility_tolerance")[1], 1e-6, 0)
P.says("in HiGHS by default within [one millionth]", "$u = 70 / 10^8$ can pass for zero")


def highs(M, presolve="choose", rating=100.0, hours=1, D=(70,)):
    """Patient B, or two units over several hours: (status, cost, u) or the largest coefficient after presolve"""
    n, inf = (1 if hours == 1 else 2), highspy.kHighsInf
    fixed, run, start, top = np.array([1000.0, 700.0][:n]), np.array([20.0, 28.0][:n]), np.array([900.0, 500.0][:n]), np.array([rating, 0.9 * rating][:n])
    N, R, C, V, lo = n * hours, [], [], [], []

    def row(cols, vals, low):
        R.extend([len(lo)] * len(cols)), C.extend(cols), V.extend(vals), lo.append(low)
    for t in range(hours):
        row([N + i * hours + t for i in range(n)] + [3 * N + t], [1.0] * (n + 1), D[t])
    for i, t in itertools.product(range(n), range(hours)):
        u, p, s = i * hours + t, N + i * hours + t, 2 * N + i * hours + t
        row([u, p], [M, -1.0], 0), row([u, p], [-40.0, 1.0], 0)
        if t:
            row([s, u, u - 1], [1.0, -1.0, 1.0], 0)
    m = highspy.HighsLp()
    m.num_col_, m.num_row_ = 3 * N + hours, len(lo)
    m.col_cost_ = np.r_[np.repeat(fixed, hours), np.repeat(run, hours), np.repeat(start, hours) * (hours > 1), np.full(hours, 50.0)]
    m.col_lower_, m.col_upper_ = np.zeros(m.num_col_), np.r_[np.ones(N), np.repeat(top, hours), np.ones(N), np.full(hours, inf)]
    m.row_lower_, m.row_upper_ = np.array(lo, float), np.full(len(lo), inf)
    a = sp.csc_matrix((V, (R, C)), shape=(len(lo), m.num_col_))
    m.a_matrix_.format_, m.a_matrix_.start_, m.a_matrix_.index_, m.a_matrix_.value_ = highspy.MatrixFormat.kColwise, a.indptr, a.indices, a.data
    m.integrality_ = [highspy.HighsVarType.kInteger] * N + [highspy.HighsVarType.kContinuous] * (2 * N + hours)
    g = highspy.Highs()
    g.setOptionValue("output_flag", False), g.setOptionValue("presolve", presolve), g.passModel(m)
    if hours > 1:
        g.presolve()
        return np.abs(g.getPresolvedLp().a_matrix_.value_).max()
    g.run()
    return g.modelStatusToString(g.getModelStatus()), g.getInfo().objective_function_value, g.getSolution().col_value[0]


loads = (70, 62, 95, 151, 183, 128)
near(highs(1000.0, hours=6, D=loads), 100), near(highs(1000.0, hours=6, D=loads, rating=highspy.kHighsInf), 1000)     # with the rating in the model, and without it
P.says("If the model contains the rating of a unit as a bound on its output, HiGHS replaces a constant of 1,000 with the rating")
status, total, u = highs(1e8, presolve="off")
assert status == "Optimal" and 0 < u < 1e-6 and total < 1401
P.says("With $M = 10^8$ in Patient B", "The unit then delivers 70 MW while it counts as off, and its fixed cost disappears")
P.done()
