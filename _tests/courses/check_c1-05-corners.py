"""Numbers of session 5: exact fractions over all pairs of constraints, and HiGHS as a second method. Then each number is looked for on the page."""
import re
from fractions import Fraction as F
from itertools import combinations
from math import comb

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/05-corners")
P.text = re.sub(r"\$\{([^$]*)\}\$", r"$\1$", P.text)                 # braces only keep a short formula on one line
RATE = (F(1), F(2, 5))


def region(cap=70, load=100, gas=80, coal=80, signs=True):
    """the constraints a x >= b as {name: (a1, a2, b)}; None leaves a constraint out"""
    rows = {"load": (1, 1, load)}
    if cap is not None:
        rows["cap"] = (-RATE[0], -RATE[1], -cap)
    if coal is not None:
        rows["coal limit"] = (-1, 0, -coal)
    if gas is not None:
        rows["gas limit"] = (0, -1, -gas)
    if signs:
        rows["coal sign"], rows["gas sign"] = (1, 0, 0), (0, 1, 0)
    return {k: tuple(map(F, v)) for k, v in rows.items()}


def crossings(rows):
    """all pairs: {pair: crossing}, None for parallel lines"""
    out = {}
    for (i, p), (j, q) in combinations(rows.items(), 2):
        det = p[0] * q[1] - p[1] * q[0]
        out[i, j] = ((p[2] * q[1] - p[1] * q[2]) / det, (p[0] * q[2] - p[2] * q[0]) / det) if det else None
    return out


def feasible(rows, x):
    return all(a * x[0] + b * x[1] >= r for a, b, r in rows.values())


def vertices(rows):
    return sorted({x for x in crossings(rows).values() if x is not None and feasible(rows, x)})


def active(rows, x):
    return {k for k, (a, b, r) in rows.items() if a * x[0] + b * x[1] == r}


def value(c, x):
    return F(c[0]) * x[0] + F(c[1]) * x[1]


def solver(rows, c, extra=()):
    """status, least cost and plan from HiGHS"""
    x, A = cp.Variable(2), np.array([[float(v) for v in r] for r in rows.values()])
    model = cp.Problem(cp.Minimize(np.array(c, float) @ x), [A[:, :2] @ x >= A[:, 2], *[f(x) for f in extra]])
    model.solve(solver=cp.HIGHS)
    return model.status, model.value, x.value


def best(rows, c=(20, 50)):
    """least cost over the vertices, confirmed by HiGHS, and the vertices that have it"""
    V = vertices(rows)
    if not V:
        assert solver(rows, c)[0] == "infeasible"
        return None, []
    low = min(value(c, x) for x in V)
    near(solver(rows, c)[1], low, 1e-5)
    return low, [x for x in V if value(c, x) == low]


def usd(v):
    return f"\\${float(v):,.0f}"


# ---------- Example 5.1
R = region()
X = crossings(R)
assert (len(R), len(X), sum(x is None for x in X.values())) == (6, 15, 2)
V = vertices(R)
assert V == [(20, 80), (38, 80), (50, 50)] and [value((20, 50), x) for x in V] == [4400, 4760, 3500]
P.says("Six constraints form 15 pairs. In two of these pairs the lines are parallel. In the other 13 they cross.",
       "$(50, 50)$, $(20, 80)$ and $(38, 80)$", "They cost \\$3,500, \\$4,400 and \\$4,760")
assert X["load", "cap"] == (50, 50) and (1 - RATE[1]) * 50 == 30 and 100 - 70 == 30
P.says("minus $P_1 + 0.4P_2 = 70$ gives $0.6P_2 = 30$")
x = X["load", "coal limit"]
assert x == (80, 20) and RATE[0] * x[0] + RATE[1] * x[1] == 88 and not feasible(R, x)
P.says("emits $80 + 8 = 88$ tonnes")
for c in ((1, 1), (3, 100), (90, 2)):                                 # the vertex (38, 80) is never the cheapest: it needs more coal than (20, 80)
    assert value(c, (38, 80)) > value(c, (20, 80))
assert best(R) == (3500, [(50, 50)])
for z, x in ((4000, None), (4400, (20, 80))):                        # the dashed lines of Figure 5.1
    P.says(f"${z:,}</text>")
    assert x is None or value((20, 50), x) == z

# ---------- the second vote: coal at 40, 50 and above
assert best(R, (40, 50)) == (4500, [(50, 50)]) and best(R, (50, 50)) == (5000, [(20, 80), (50, 50)])
assert best(R, (F(5001, 100), 50))[1] == [(20, 80)] and best(R, (F(4999, 100), 50))[1] == [(50, 50)]
P.says("costs \\$4,500 instead of \\$3,500", "every plan between $(20, 80)$ and $(50, 50)$ costs \\$5,000")
assert 50 - 40 == 10

# ---------- the table behind the lab
for cap, coal in ((95, 20), (70, 20), (58, 20), (52, 20), (50, 20), (70, 50), (70, 80)):
    rows = region(cap)
    low, at = best(rows, (coal, 50))
    first = f"<tr><td>{cap} t</td><td>${coal}/MWh</td>"
    if low is None:
        P.says(first + "<td>no feasible plan</td>")
        continue
    names = set.intersection(*[active(rows, x) for x in at])
    names = [k for k in ("load", "cap", "gas limit", "coal limit") if k in names]
    plan = f"{at[0][0]}, {at[0][1]} MW" if len(at) == 1 else f"every plan from {at[0][0]}, {at[0][1]} to {at[1][0]}, {at[1][1]} MW"
    P.says(f"{first}<td>{plan}</td><td>${int(low):,}</td><td>{', '.join(names)}</td>")


# ---------- the slide of the proof
def slide(rows, c, x):
    """every plan the proof visits: against the cost, then along the active constraint, until two lines cross"""
    path = [tuple(map(F, x))]
    while True:
        x = path[-1]
        on = [rows[k] for k in active(rows, x)]
        if any(p[0] * q[1] != p[1] * q[0] for p, q in combinations(on, 2)):
            return path
        d = (-on[0][1], on[0][0]) if on else (-F(c[0]), -F(c[1]))
        if value(c, d) > 0:
            d = (-d[0], -d[1])
        step = min((a * x[0] + b * x[1] - r) / -(a * d[0] + b * d[1]) for a, b, r in rows.values() if a * d[0] + b * d[1] < 0)
        path.append((x[0] + step * d[0], x[1] + step * d[1]))


path = slide(R, (20, 50), (36, 78))
assert path == [(36, 78), (32, 68), (50, 50)] and [value((20, 50), x) for x in path] == [4620, 4040, 3500]
assert [active(R, x) for x in path] == [set(), {"load"}, {"load", "cap"}]
P.says("at $4,620 no constraint is active, at $4,040 the load is, and at $3,500 the load and the cap are")
assert slide(R, (20, 50), (30, 80)) == [(30, 80), (20, 80)]
P.says("From $(30, 80)$, on the gas limit, the plan slides to $(20, 80)$ and stops at \\$4,400", "The cheapest vertex is $(50, 50)$, for \\$3,500")
half = region(None, gas=None, coal=None, signs=False)                 # the half-plane without a vertex
assert not vertices(half) and value((50, 50), (85, 95)) == 9000 and value((50, 50), (45, 55)) == 5000
near(solver(half, (50, 50))[1], 5000, 1e-5)

# ---------- the four outcomes
assert best(region(45)) == (None, []) and best(region(52))[1] == [(20, 80)] and best(region(F(5199, 100))) == (None, [])
open_region = region(None, gas=None, coal=None)
assert solver(open_region, (20 - 30, 50 - 30))[0] == "unbounded"
P.says("each additional megawatt-hour from coal earns $10, without end")
near(solver(open_region, (20, 50))[1], 2000, 1e-5)
P.says("$(100, 0)$ for \\$2,000")

# ---------- the least cost against the cap
for cap in range(52, 101):
    low, at = best(region(cap))
    assert low == (7000 - 50 * cap if cap <= 88 else 2600) and len(at) == 1
    chart = re.search(r'"series":\{"Least cost":\[([^\]]*)\]', P.raw).group(1).split(",")
    near(chart[cap - 52], low, 1e-6)
P.says("51 t: $inf, 69 t: $3,550", "Up to 88 t the vertex slides along the load line, and each additional tonne saves \\$50")
low, at = best(region(69))
P.says(f"load and cap cross at $({float(at[0][0]):.2f}, {float(at[0][1]):.2f})$, and this plan costs {usd(low)}",
       f"One tonne less raises the cost by {usd(low - 3500)}, whereas the plan in line 4 would raise it by {usd(4400 - 3500)}")
P.says("as long as the cap stays between 52 and 88 t")

# ---------- the cell for after class: how many systems, and what a search of the vertices would find
for n in (2, 4, 8, 50):
    P.says(f"{n:6} {comb(2 * n + 2, n):8.3g}")

# ---------- Exercise 5.1
low, at = best(region(load=110))
assert (low - 3500) / 10 == 70 and at[0] == (F(130, 3), F(200, 3))
P.says(f"$({float(at[0][0]):.2f}, {float(at[0][1]):.2f})$ and costs {usd(low)}", "The 10 additional megawatt-hours cost \\$70 each",
       f"{float(at[0][1] - 50) / 10:.2f} MWh more from gas and {float(50 - at[0][0]) / 10:.2f} MWh less from coal")
b, c = best(R, (20, 35)), best(R, (60, 50))
assert b[1] == [(50, 50)] and c[1] == [(20, 80)]
P.answers("p-changes", [low, b[0], c[0]])
assert best(region(gas=45)) == (None, []) and best(region(gas=50))[1] == [(50, 50)] and best(region(gas=F(499, 10))) == (None, [])
assert vertices(region(gas=50)) == [(50, 50)] and 55 + RATE[1] * 45 == 73
P.says("$55 + 18 = 73$ tonnes", "$1,000 + 1,750 = 2,750$", "$1,200 + 4,000 = 5,200$")


# ---------- Exercise 5.2
def net(x, price):
    return value((20, 50), x) - price * (x[0] + x[1] - 100)


assert [net(x, 60) for x in ((50, 50), (20, 80), (38, 80))] == [3500, 4400, 3680]
P.says("give \\$3,500, \\$4,400 and \\$3,680", "$6,000 - 40P_1 - 10P_2$", "costs $4,760 - 18\\pi$ dollars")
for x in ((50, 50), (12, 7)):
    assert net(x, 60) == 6000 - 40 * x[0] - 10 * x[1]
tie = F(4760 - 3500, 18)
for price in (0, 60, 69, 70, 71, 200):                                # against the solver: which vertex is the cheapest at each price
    z = min(net(x, price) for x in V)
    near(solver(R, (20 - price, 50 - price))[1] + 100 * price, z, 1e-5)
    assert (z == net((38, 80), price)) == (price >= tie)
P.answers("p-surplus", [net((38, 80), 60), tie])
near(50 * 5 / 3 - 20 * 2 / 3, 70), near(50 * 5 / 3, 83.33, 0.01), near(20 * 2 / 3, 13.33, 0.01)
P.says("this costs $83.33 - 13.33 = 70$ dollars")

# ---------- Exercise 5.3
x = (F(495, 10), F(507, 10))
assert value((20, 50), x) == 3525 and not active(R, x) and feasible(R, x) and x[0] + x[1] == F(1002, 10)
P.says("49.5 MW of coal and 50.7 MW of gas for \\$3,525", f"emits $49.5 + {float(RATE[1] * x[1]):.2f} = {float(x[0] + RATE[1] * x[1]):.2f}$ tonnes")
one = [value((20, 50), (x[0], x[1] - F(2, 10))), value((20, 50), (x[0] - F(2, 10), x[1]))]
assert one == [3515, 3521] and feasible(R, (x[0], x[1] - F(2, 10)))
P.answers("p-random", [min(one)])

# ---------- Exercise 5.4: the code of the solution, as it stands on the page
code = re.search(r"\{\.python\}\n(def outcome.*?)\n```", P.raw, re.S).group(1)
said, space = [], {"cp": cp, "np": np, "print": lambda *a: said.append(a[0]),
                   "A": np.array([[1, 1], [-1, -0.4], [-1, 0], [0, -1], [1, 0], [0, 1]]), "right_side": lambda cap: np.array([100, -cap, -80, -80, 0, 0])}
P.says("A = np.array([[1, 1], [-1, -0.4], [-1, 0], [0, -1], [1, 0], [0, 1]])", "return np.array([100, -cap, -80, -80, 0, 0])")
exec(code, space)
assert said[2:] == ["infeasible", "unbounded"], said
for got, want in zip(said[:2], ([(50, 50), (50, 50)], [(20, 50), (50, 80)])):
    for g, w in zip(got, want):
        near(g[0], w[0], 0.011), near(g[1], w[1], 0.011)
P.answers("p-unique", [min(x[0] for x in best(R, (50, 50))[1]), max(x[0] for x in best(R, (50, 50))[1])])
P.says("coal lies between 50 and 50 MW, gas between 50 and 50 MW", "coal lies between 20 and 50 MW and gas between 50 and 80 MW")

# ---------- Exercise 5.5: the sum of the active rows makes each vertex the only optimum
for x, c in (((50, 50), (0, F(3, 5))), ((20, 80), (1, 0)), ((38, 80), (-1, F(-7, 5)))):
    on = [R[k] for k in active(R, x)]
    assert (sum(r[0] for r in on), sum(r[1] for r in on)) == c and best(R, c)[1] == [x]
    P.says(f"$({float(c[0]):g}, {float(c[1]):g})$ at $({x[0]}, {x[1]})$")

# ---------- the question on the campus of session 4: count the constraints that hold with equality at the plan printed there
T, demand = 4, [3, 5, 9, 4]
g, up, down, store, peak = [np.eye(17)[k:k + 4] for k in (0, 4, 8, 12)] + [np.eye(17)[16]]
rows, right = [], []
for t in range(T):
    before = store[t - 1] if t else np.zeros(17)
    for a, r in ((g[t] + down[t] - up[t], demand[t]), (store[t] - before - up[t] + down[t], 0), (-up[t], -2), (-down[t], -2), (-store[t], -4),
                 (peak - g[t], 0), (g[t], 0), (up[t], 0), (down[t], 0), (store[t], 0)):
        rows.append(a), right.append(r)
rows, right, plan = np.array(rows), np.array(right), np.array([5, 5, 7, 4, 2, 0, 0, 0, 0, 0, 2, 0, 2, 2, 0, 0, 7])
slack = rows @ plan - right
equations = np.arange(40) % 10 == 1                                   # the balance of the store
assert min(slack) >= -1e-9 and np.allclose(slack[equations], 0)
near(np.array([40, 50, 50, 40]) @ plan[:4] + 10_000 * plan[16], 70_960)
on = np.abs(slack) < 1e-9
assert (rows.shape, on.sum(), np.linalg.matrix_rank(rows[on])) == ((40, 17), 19, 17)
assert comb(40 - 4, 17 - 4) == 2_310_789_600                          # the equations always hold; 13 more of the other 36 make a vertex
assert equations.sum() == 4 and np.linalg.matrix_rank(rows[equations]) == 4     # so every vertex has 17 independent active constraints with these four among them
P.says("17 variables and 40 constraints", "19 constraints hold with equality, and 17 of them are independent", "The four balances of the battery are equations", "the other 13 from the remaining 36 constraints: more than two billion systems")
P.done()
