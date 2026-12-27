"""Numbers of session 7: each is computed here from the statement of the problem, then looked for on the page. The duals are built from the sign rules
of the page by a function of their own, solved with HiGHS and compared with the primal; every printed multiplier is shown to be the only optimal one."""
import contextlib
import io
import re

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/07-duality")
P.text = re.sub(r"\$\{((?:[^{}$]|\{[^{}$]*\})*)\}\$", r"$\1$", P.text)      # ${...}$: braces that only keep a formula in one line


class Program:
    """a linear program with rows <=, >=, = and variables that are nonnegative (or of either sign, or at most zero, if listed)"""

    def __init__(self, sense, c, A, signs, b, free=(), below=()):
        self.sense, self.c, self.A, self.signs, self.b, self.free, self.below = sense, np.array(c, float), np.array(A, float), list(signs), np.array(b, float), set(free), set(below)

    def dual(self):
        """by the table of the page, line by line: the other sense, one variable for each row, one row for each variable"""
        big = self.sense == "max"
        rows = ["=" if j in self.free else ">=" if (j in self.below) != big else "<=" for j in range(len(self.c))]
        kind = lambda sign: [i for i, s in enumerate(self.signs) if s == sign]
        return Program("min" if big else "max", self.b, self.A.T, rows, self.c, kind("="), kind(">=" if big else "<="))

    def same(self, other):
        return self.sense == other.sense and self.signs == other.signs and self.free == other.free and self.below == other.below and all((a == b).all() for a, b in ((self.c, other.c), (self.A, other.A), (self.b, other.b)))

    def solve(self, goal=None, level=None):
        x = cp.Variable(len(self.c))
        keep = [x[j] <= 0 if j in self.below else x[j] >= 0 for j in range(len(self.c)) if j not in self.free]
        for a, s, b in zip(self.A, self.signs, self.b):
            keep.append(a @ x <= b if s == "<=" else a @ x >= b if s == ">=" else a @ x == b)
        value = self.c @ x
        if level is not None:
            keep.append(value >= level - 1e-7 if self.sense == "max" else value <= level + 1e-7)
        q = cp.Problem((cp.Maximize if self.sense == "max" else cp.Minimize)(value) if goal is None else goal(x), keep)
        q.solve(solver=cp.HIGHS)
        return q.status, q.value, None if x.value is None else x.value + 0.0

    def only(self):
        """the optimal value and the optimal solution, after a proof that there is no other one"""
        status, best, x = self.solve()
        assert status == "optimal", status
        for j in range(len(self.c)):
            for goal in (lambda v: cp.Minimize(v[j]), lambda v: cp.Maximize(v[j])):
                near(self.solve(goal, best)[2][j], x[j], 1e-4)
        return best, x


def pair(p):
    """optimal value, plan and multipliers of a program; both are unique, and the values agree"""
    best, x = p.only()
    d = p.dual()
    value, y = d.only()
    near(best, value, 1e-5)
    return best, x, y


# ------------------------------------------------------------------ the plant
gain, use, limit = [30, 40], [[1, 1], [1, 0], [1, 2]], [100, 70, 160]
plant = Program("max", gain, use, ["<="] * 3, limit)
P.says("& z = 30x_1 + 40x_2", r"x_1 + x_2 \le 100", r"x_1 \le 70", r"x_1 + 2x_2 \le 160")
best, x, y = pair(plant)
near(best, 3600, 1e-5), near(abs(x - [40, 60]).max(), 0, 1e-5), near(abs(y - [20, 0, 10]).max(), 0, 1e-5)
A, b, c = np.array(use), np.array(limit), np.array(gain)
total = lambda y: (A.T @ np.array(y), b @ np.array(y))
proves = lambda y: min(y) >= 0 and (total(y)[0] >= c).all()
P.says(r"40(x_1 + x_2) \le 4,000", "a program with 50 limits", "The limits prove $4,000")
P.says(r"30x_1 + 30x_2 &\le 3,000", r"5x_1 + 10x_2 &\le 800", r"35x_1 + 40x_2 &\le 3,800")
near(30*100, 3000), near(5*160, 800)
table = [((40, 0, 0), 4000), ((0, 10, 20), 3900), ((30, 0, 5), 3800), ((20, 0, 10), 3600), ((40, -10, 0), 3300)]
for y0, value in table:
    a, right = total(y0)
    near(right, value)
    assert proves(y0) == (min(y0) >= 0)
    P.says(f"<td>{', '.join(str(v).replace('-', '−') for v in y0)}</td><td>{a[0]}x<sub>1</sub> + {a[1]}x<sub>2</sub> ≤ {value:,}</td><td>" + (f"at most ${value:,} per hour" if proves(y0) else "nothing: the export limit is reversed"))
# all bounds from whole multipliers: none is below 3,600
low = min(b @ np.array((i, j, k)) for i in range(61) for j in range(61) for k in range(61) if proves((i, j, k)))
near(low, 3600)
P.says("100y_1 + 70y_2 + 160y_3", r"y_1 + y_2 + y_3 \ge 30", r"y_1 + 2y_3 \ge 40")
d = plant.dual()
assert d.sense == "min" and d.c.tolist() == [100, 70, 160] and d.A.tolist() == [[1, 1, 1], [1, 0, 2]] and d.b.tolist() == [30, 40] and d.signs == [">=", ">="]

# the figure: 0.6 units to a dollar, 3,100 at x = 20
at = lambda v: f"{20 + 0.6*(v - 3100):g}"
for plan in ((0, 80), (60, 40), (40, 60)):
    v = int(c @ np.array(plan))
    assert (A @ np.array(plan) <= b).all()
    P.says(f'<text class="tx ink" x="{at(v)}" y="50" text-anchor="middle">({plan[0]}, {plan[1]})</text><text class="tx ink" x="{at(v)}" y="70" text-anchor="middle">{v:,}</text>', f'cx="{at(v)}" cy="88"')
for y0, value in (table[0], table[2], table[3]):
    P.says(f'<text class="tx ink" x="{at(value)}" y="123" text-anchor="middle">{value:,}</text><text class="tx ink" x="{at(value)}" y="143" text-anchor="middle">({y0[0]}, {y0[1]}, {y0[2]})</text>', f"M{at(value)} 88L{at(value)} 105")
P.says(f"M20 88L{at(3600)} 88", f"M{at(3600)} 88L620 88", "at 3,200, 3,400 and 3,600", "at 3,600, 3,800 and 4,000")
near(Program("min", gain, use, ["<="] * 3, limit).solve()[1], 0)             # the region has no gap, so the plans earn every value in between
P.says("Feasible plans earn every value from 0 to 3,600")

# the identity of the proof at random points, then the example term by term
rng = np.random.default_rng(1)
for _ in range(200):
    u, v = rng.uniform(-100, 200, 2), rng.uniform(-50, 50, 3)
    near(b @ v - c @ u, v @ (b - A @ u) + (A.T @ v - c) @ u, 1e-7)
u, v = np.array([50, 50]), np.array([30, 0, 5])
s, t = b - A @ u, A.T @ v - c
assert s.tolist() == [0, 20, 10] and t.tolist() == [5, 0]
near(c @ u, 3500), near(b @ v, 3800), near(v @ s, 50), near(t @ u, 250), near(b @ v - c @ u, 300)
P.says(r"$30 \cdot 50 + 40 \cdot 50 = 3,500$", "The gap is 300", "$s = (0, 20, 10)$", r"$10 \cdot 5 = 50$", r"$t = (35 - 30,\ 40 - 40) = (5, 0)$", r"$5 \cdot 50 = 250$", "$50 + 250 = 300$")
u, v = np.array([40, 60]), np.array([20, 0, 10])
assert (b - A @ u).tolist() == [0, 30, 0] and (A.T @ v - c).tolist() == [0, 0] and c @ u == b @ v == 3600
P.says("has $s = (0, 30, 0)$", "have $t = (0, 0)$", "both values are 3,600")
P.says("$3,600 - 20s_1 - 10s_3$", r"$100 \cdot 20 + 160 \cdot 10 = 3,600$", r"$20 + 10 = 30$ and $20 + 2 \cdot 10 = 40$")
for u in rng.uniform(-100, 200, (50, 2)):
    near(3600 - 20*(b - A @ u)[0] - 10*(b - A @ u)[2], c @ u, 1e-8)

# weak and strong duality on random programs with rows and variables of every kind
solved, kinds = 0, set()
for _ in range(90):
    m, n = rng.integers(2, 5, 2)
    kind = rng.choice(["free", "below", "above"], n, p=[.25, .25, .5])
    p = Program(str(rng.choice(["max", "min"])), rng.integers(-6, 9, n), rng.integers(-3, 7, (m, n)), [str(s) for s in rng.choice(["<=", ">=", "="], m, p=[.45, .35, .2])], rng.integers(-5, 20, m), *([j for j in range(n) if kind[j] == k] for k in ("free", "below")))
    one, two = p.solve(), p.dual().solve()
    if one[0] == "optimal" or two[0] == "optimal":
        near(one[1], two[1], 1e-5 * (1 + abs(one[1])))
        s, t = p.b - p.A @ one[2], p.A.T @ two[2] - p.c                      # lines 2 and 3 of the proof: every product has the sign that the proof gives it
        turn = 1 if p.sense == "max" else -1
        assert min(turn * two[2] * s) > -1e-6 and min(turn * t * one[2]) > -1e-6
        solved += 1
        kinds |= {(p.sense, k) for k in kind}
    else:
        assert "infeasible" in one[0] or "infeasible" in two[0], (one[0], two[0])
    assert p.dual().dual().same(p)                                           # the dual of the dual is the primal, sign by sign
assert solved > 25 and len(kinds) == 6, (solved, kinds)
P.says(r"| variable $x_j \ge 0$ | $a_j^\top y \ge c_j$ | $a_j^\top y \le c_j$ |", r"| variable $x_j \le 0$ | $a_j^\top y \le c_j$ | $a_j^\top y \ge c_j$ |", r"for $x_j \le 0$ it requires $t_j \le 0$")
table = re.search(r"^\| Primal \|.*?(?=\n:::)", P.raw, re.S | re.M)[0]
assert table.count("\n") == 8 and table in Page("energy-optimization/ledger").raw      # the reference sheet repeats the table

# ------------------------------------------------------------------ the dispatch
capacity, cost, names = np.array([400, 300, 200]), np.array([10, 40, 100]), ["Base", "Mid", "Peaker"]


def dispatch(load, more=()):
    """the dispatch as a program: the balance, the capacities as <= rows, further rows"""
    rows = [[1, 1, 1]] + np.eye(3).tolist() + [list(a) for a, _, _ in more]
    return Program("min", cost, rows, [">="] + ["<="] * 3 + [s for _, s, _ in more], [load, *capacity] + [r for _, _, r in more])


def merit(load):
    before = np.cumsum(capacity) - capacity
    return np.clip(load - before, 0, capacity)


def prices(load):
    m = next(i for i in range(3) if load < np.cumsum(capacity)[i])
    return cost[m], np.maximum(0, cost[m] - cost)


best, x, y = pair(dispatch(600))
near(best, 12000, 1e-4), near(abs(x - [400, 200, 0]).max(), 0, 1e-4), near(y[0], 40, 1e-5), near(abs(-y[1:] - [30, 0, 0]).max(), 0, 1e-5)
for load in list(range(1, 900, 7)) + [400, 700, 899]:                        # the prices of the proposition prove the merit order at every load
    lam, mu = prices(load)
    assert (lam - mu <= cost).all() and (mu >= 0).all() and merit(load).sum() == load
    near(lam*load - mu @ capacity, cost @ merit(load))
lam, mu = prices(600)
P.says(r"$\lambda = 40$, and the rent of Base is $40 - 10 = 30$. So $\mu = (30, 0, 0)$", r"$40 - 30 \le 10$, $40 \le 40$ and $40 \le 100$", r"$40 \cdot 600 - 30 \cdot 400 = 12,000$", r"$40 \cdot 600 = 24,000$ dollars", "Base with 400 MW and Mid with 200 MW at a cost of $12,000", "What the load pays for")
out = merit(600)
for i, name in enumerate(names):
    paid, run = lam*out[i], cost[i]*out[i]
    near(paid - run, mu[i]*capacity[i])
    P.says(f"| {name}, {out[i]}\\ MW | {paid:,} | {run:,} | {mu[i]*capacity[i]:,} |")
P.says(f"| All, {out.sum()}\\ MW | {lam*600:,} | {cost @ out:,} | {mu @ capacity:,} |")
P.says("it is 30 for Base and 0 for Mid and Peaker", "save $30 in this hour", "Of the $24,000 that the load pays, $12,000 is running cost and $12,000 is rent", "The load pays twice what the energy costs")
near(cost @ merit(600) - min(Program("min", cost, [[1, 1, 1]] + np.eye(3).tolist(), [">="] + ["<="] * 3, [600, 401, 300, 200]).solve()[1], 1e9), 30, 1e-4)

# the cells: the year
cells = {m[1]: m[2] for m in re.finditer(r"^::: \{\.cx-py[^}]*#(cell-\w+)[^}]*\}\n```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)}
space, printed = {}, io.StringIO()
with contextlib.redirect_stdout(printed):
    for name in ("cell-dual", "cell-sign", "cell-year"):
        exec(cells[name], space)
year = space["year"]
assert len(year) == 8574 and (space["hourly_price"] == 40).sum() == 6916 and (space["hourly_price"] == 100).sum() == 1658
by_hand = [sum(max(0, prices(v)[0] - q) for v in year) for q in cost]
near(by_hand[0], 356700)
P.says("$356,700")
near(space["rents"].sum(axis=0)[0], by_hand[0]), near(space["rents"].sum(axis=0)[1], by_hand[1])
near(sum(prices(v)[0]*v for v in year), sum(cost @ merit(v) for v in year) + sum(prices(v)[1] @ capacity for v in year), 1e-3)
near(space["balance"].dual_value, 40, 1e-6), near(space["equation"].dual_value, -40, 1e-6)
P.says("It does, by $40")

# error analysis
P.says(r"$4,000 - 700 = 3,300$", r"$-10x_1 \ge -700$", "a plan that earns $3,600")
near(40*100 - 10*70, 3300)

# ------------------------------------------------------------------ exercises
heat = Program("min", [45, 60, 30], [[1, 1, 0], [1, 0, 1], [1, 0, 0]], ["=", ">=", "<="], [50, 70, 30])
best, x, y = pair(heat)
P.answers("p-heat", [best, y[2]])
near(abs(x - [30, 20, 40]).max(), 0, 1e-4), near(abs(y - [60, 30, -45]).max(), 0, 1e-4)
P.says(r"45x_1 + 60x_2 + 30x_3", "x_1 + x_2 = 50", r"x_1 + x_3 \ge 70", r"x_1 \le 30", "$50y_1 + 70y_2 + 30y_3$", r"$y_1 + y_2 + y_3 \le 45$, $y_1 \le 60$ and $y_2 \le 30$", r"$45 \cdot 30 + 60 \cdot 20 + 30 \cdot 40 = 3,750$", "$y_3 = 45 - 90 = -45$", "$3,000 + 2,100 - 1,350 = 3,750$", "electricity for $60 and heat for $30, costs $45, and so saves $45 per hour")
near(best - Program("min", heat.c, heat.A, heat.signs, [50, 70, 31]).solve()[1], 45, 1e-4), near(50*60, 3000), near(70*30, 2100), near(30*45, 1350)

must = dispatch(450, [((0, 1, 0), ">=", 100)])
best, x, y = pair(must)
P.answers("p-minimum", [best, y[0], y[4]])
near(abs(x - [350, 100, 0]).max(), 0, 1e-4), near(abs(y[1:4]).max(), 0, 1e-5)
P.says("the other 350 MW: $3,500 + 4,000 = 7,500$", r"$10 \cdot 450 + 30 \cdot 100 = 7,500$", "$4,000 + 2,000 = 6,000$ dollars", r"$10 \cdot 450 = 4,500$ dollars", "The missing 3,000", r"$450\lambda - 400\mu_1 - 300\mu_2 - 200\mu_3 + 100\nu$", r"$\lambda - \mu_2 + \nu \le 40$")
near(cost @ merit(450), 6000), near(best - 4500, 3000, 1e-4), near(dispatch(450, [((0, 1, 0), ">=", 101)]).solve()[1] - best, 30, 1e-4)

wrong = Program("max", [600, -400, -300, -200], [[1, -1, 0, 0], [1, 0, -1, 0], [1, 0, 0, -1]], [">="] * 3, cost)
assert wrong.solve()[0] == "unbounded" and (wrong.A @ [100, 0, 0, 0] >= wrong.b).all()
near(wrong.c @ [100, 0, 0, 0], 60000)
P.says("has the value 60,000", "costs less than $60,000, but one costs $12,000", r"600\lambda - 400\mu_1 - 300\mu_2 - 200\mu_3", "a value above $12,000", "The price of $40 does not cover the running cost of Peaker")

# rounded multipliers: the page's own data and solution, then the same with exact comparisons
data = re.search(r"### [^\n]*\{#p-round\}.*?^```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)[1]
code = re.search(r"^```\{\.python\}\n(x = cp\.Variable\(100.*?)^```", P.raw, re.S | re.M)[1]
space, printed = {"np": np, "cp": cp}, io.StringIO()
with contextlib.redirect_stdout(printed):
    exec(data, space)
    exec(code, space)
one, two, three = printed.getvalue().split()
assert two == "None"
P.answers("p-round", [float(one), float(three)])
y, use, gain = space["y"], space["use"], space["gain"]
low = gain - use.T @ np.round(y, 1)
P.says(f"The optimal value is {space['problem'].value:,.2f}", "they prove 10,750", "four of the 100 variables are counted below their gain, by up to 0.054", "The factor 1.00113", "the bound of 10,652.07 is only 0.2% above the optimum")
near((low > 1e-9).sum(), 4), near(low.max(), 0.054, 0.0005), near(space["factor"], 1.00113, 5e-6), near(float(three), 10652.07, 0.005), near(100*(float(three)/space["problem"].value - 1), 0.2, 0.05)
assert (y >= 0).all() and min(v for v in y if v) > 0.5 and np.abs(10*y - np.round(10*y))[y > 0].min() > 1e-4      # no multiplier close to a step of the rounding

# no plan at 1,000 MW
rows, right, y = np.vstack([-np.ones(3), np.eye(3)]), np.array([-1000, *capacity]), np.ones(4)
assert (rows.T @ y == 0).all() and dispatch(1000).solve()[0] == "infeasible"
near(right @ y, -100)
P.says(r"right-hand sides to $-1,000 + 900 = -100$", "together can produce 900 MW, and the load needs 100 MW more")

# ------------------------------------------------------------------ questions
near(np.linalg.solve([[1, 1], [1, 2]], [30, 40])[0], 20), near(np.linalg.solve([[1, 1], [1, 2]], [30, 40])[1], 10)
P.says("$y_1 + y_3 = 30$ and $y_1 + 2y_3 = 40$ give $y_3 = 10$ and $y_1 = 20$")
none = Program("max", [1, 0], [[1, -1], [-1, 1]], ["<=", "<="], [-1, -1])
assert none.solve()[0] == none.dual().solve()[0] == "infeasible"
P.says(r"$x_1 - x_2 \le -1$, $x_2 - x_1 \le -1$", r"The two rows add up to $0 \le -2$")
half = Program("max", [1], [[2]], ["<="], [1])
near(half.dual().only()[0], 0.5)
P.says(r"with $2x \le 1$, its maximum is 0, but multipliers prove only $\tfrac12$")
split = Program("min", cost, [[1, 1, 1], [1, 1, 1], *np.eye(3)], [">=", "<="] + ["<="] * 3, [600, 600, *capacity]).dual()        # an equation as two inequalities
_, _, y = split.solve()
near(y[0] + y[1], 40, 1e-5)
kilo = Program("max", c, [[1000, 1000], [1, 0], [1, 2]], ["<="] * 3, [100000, 70, 160])
near(pair(kilo)[2][0], 20/1000, 1e-6)
P.says("1,000 times smaller")
P.done()
