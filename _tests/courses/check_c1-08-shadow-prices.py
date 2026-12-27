"""Numbers of session 8: each is computed here from the statement of the problem, then looked for on the page. For every optimal multiplier the smallest and the
largest value over all optimal dual solutions are computed. So a printed price is proved unique, and at a kink both ends of the range are compared with the
slopes of the least cost on both sides. The statements about C(d) are tested on random programs in the same way."""
import contextlib
import io
import re

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/08-shadow-prices")
P.text = re.sub(r"\$\{((?:[^{}$]|\{[^{}$]*\})*)\}\$", r"$\1$", P.text)      # ${...}$: braces that only keep a formula in one line


class Program:
    """a linear program with nonnegative variables and rows (coefficients, sign, right side)"""

    def __init__(self, sense, c, rows):
        self.sense, self.c = sense, np.array(c, float)
        self.A, self.b = np.array([r[0] for r in rows], float), np.array([r[2] for r in rows], float)
        self.signs = [r[1] for r in rows]

    def solve(self, goal=None, level=None):
        x = cp.Variable(len(self.c), nonneg=True)
        keep = [a @ x <= b if s == "<=" else a @ x >= b if s == ">=" else a @ x == b for a, s, b in zip(self.A, self.signs, self.b)]
        if level is not None:
            keep.append(self.c @ x <= level + 1e-7 if self.sense == "min" else self.c @ x >= level - 1e-7)
        way = cp.Minimize if self.sense == "min" else cp.Maximize
        q = cp.Problem(way(self.c @ x) if goal is None else goal(x), keep)
        q.solve(solver=cp.HIGHS)
        return q.status, q.value, None if x.value is None else x.value + 0.0

    def value(self):
        status, value, _ = self.solve()
        return value if status == "optimal" else np.inf if self.sense == "min" else -np.inf

    def plan(self):
        """the optimal plan, after a proof that there is no other one"""
        _, best, x = self.solve()
        for j in range(len(self.c)):
            for goal in (lambda v: cp.Minimize(v[j]), lambda v: cp.Maximize(v[j])):
                near(self.solve(goal, best)[2][j], x[j], 1e-4)
        return best, x

    def prices(self):
        """smallest and largest value of every multiplier over all optimal solutions of the dual, with the signs of the table in session 7"""
        y, small, best = cp.Variable(len(self.b)), self.sense == "min", self.value()
        keep = [self.A.T @ y <= self.c if small else self.A.T @ y >= self.c]
        keep += [y[i] >= 0 if (s == ">=") == small else y[i] <= 0 for i, s in enumerate(self.signs) if s != "="]
        keep.append(self.b @ y >= best - 1e-7 if small else self.b @ y <= best + 1e-7)
        out = []
        for i in range(len(self.b)):
            ends = []
            for way in (cp.Minimize, cp.Maximize):
                q = cp.Problem(way(y[i]), keep)
                q.solve(solver=cp.HIGHS)
                ends.append(q.value if q.status == "optimal" else (-np.inf if way is cp.Minimize else np.inf))
            out.append(ends)
        return np.array(out)


def only(ends, values, tol=1e-4):
    """the multipliers are unique and have these values"""
    for (low, high), v in zip(ends, values):
        near(low, v, tol), near(high, v, tol)


def between(ends, low, high, tol=1e-4):
    near(ends[0], low, tol), near(ends[1], high, tol)


def hours(loads, limit=50, cost=(10, 50), sign="="):
    """G1 with a limit on its change from hour to hour, G2 without: variables G1 in all hours, then G2; rows: balances, then rise and fall for each step"""
    T, rows = len(loads), []
    for t in range(T):
        rows.append(([float(k % T == t) for k in range(2*T)], sign, loads[t]))
    for t in range(T - 1):
        up = [1.0 if k == t else -1.0 if k == t + 1 else 0.0 for k in range(2*T)]
        rows += [(up, ">=", -limit), ([-v for v in up], ">=", -limit)]
    return Program("min", [cost[0]]*T + [cost[1]]*T, rows)


# ------------------------------------------------------------------ the two hours
P.says("100 MW in hour 1 and 200 MW in hour 2", "| G1 | 10 | at most 50 MW up or down |", "| G2 | 50 | no limit |")
two = hours([100, 200])
best, x = two.plan()
near(best, 5000, 1e-4), near(abs(x - [100, 150, 0, 50]).max(), 0, 1e-4)
only(two.prices(), [-30, 50, 40, 0])
more, x = hours([101, 200]).plan()
near(more - best, -30, 1e-4), near(abs(x - [101, 151, 0, 49]).max(), 0, 1e-4)
P.says("runs G1 at 100 and 150 MW and G2 at 0 and 50 MW, for $5,000", "$10 + 10 - 50 = -30$ dollars", "the price of hour 1 is −$30/MWh")
P.says("10(P_{1,1}+P_{1,2}) + 50(P_{2,1}+P_{2,2})", r"P_{1,1} + P_{2,1} = 100", r"P_{1,2} + P_{2,2} = 200", r"P_{1,1} - P_{1,2} \ge -50 && \mu^+", r"P_{1,2} - P_{1,1} \ge -50 && \mu^-")
# the rows of the dual on the page are the columns of the program
P.says(r"P_{1,1}:\quad & \lambda_1 + \mu^+ - \mu^- \le 10", r"P_{1,2}:\quad & \lambda_2 - \mu^+ + \mu^- \le 10", r"P_{2,1}:\quad & \lambda_1 \le 50", r"P_{2,2}:\quad & \lambda_2 \le 50")
assert two.A.T.tolist() == [[1, 0, 1, -1], [0, 1, -1, 1], [1, 0, 0, 0], [0, 1, 0, 0]] and two.c.tolist() == [10, 10, 50, 50]
near(150 - 100 + 50, 100), near(10*250 + 50*50, 5000), near(-30*100 + 50*200 - 40*50, 5000)
P.says(r"$10 \cdot 250 + 50 \cdot 50 = 5,000$", "$P_{1,2} - P_{1,1} + 50 = 100$", r"$\lambda_1 + \mu^+ = 10$, $\lambda_2 - \mu^+ = 10$ and $\lambda_2 = 50$", r"$\mu^+ = 40$ and $\lambda_1 = -30$", r"$-30 \le 50$", r"$-30 \cdot 100 + 50 \cdot 200 - 40 \cdot 50$, is also 5,000")
near(abs(np.linalg.solve([[1, 0, 1], [0, 1, -1], [0, 1, 0]], [10, 10, 50]) - [-30, 50, 40]).max(), 0)
# when the price of hour 1 is negative: other running costs, always with G2 in use in hour 2 only
for c1, c2 in ((10, 50), (10, 19), (10, 21), (20, 35), (20, 45), (30, 200)):
    low, high = hours([100, 200], cost=(c1, c2)).prices()[0]
    near(low, c1 - (c2 - c1), 1e-4), near(high, low, 1e-4)
    assert (low < 0) == (c2 > 2*c1)
P.says("$c_1 - (c_2 - c_1)$", "more than twice as much as the slow one")

# the least cost as a function of the load of hour 1, and the table of the example
C = lambda d: 8000 - 30*d if d <= 150 else 2000 + 10*d if d <= 250 else 50*d - 8000
for d in (0, 1, 50, 100, 149, 150, 151, 200, 249, 250, 251, 300, 350, 500):
    near(hours([d, 200]).value(), C(d), 1e-4)
for d, slope in ((1, -30), (75, -30), (149, -30), (151, 10), (249, 10), (251, 50), (600, 50)):
    only(hours([d, 200]).prices()[:1], [slope])
between(hours([150, 200]).prices()[0], -30, 10), between(hours([250, 200]).prices()[0], 10, 50)


def both(p):
    """smallest and largest sum of the two prices over all optimal solutions of the dual"""
    y, ends = cp.Variable(4), []
    for way in (cp.Minimize, cp.Maximize):
        q = cp.Problem(way(y[0] + y[1]), [p.A.T @ y <= p.c, y[2:] >= 0, p.b @ y >= p.value() - 1e-7])
        q.solve(solver=cp.HIGHS)
        ends.append(q.value)
    return ends


for d in (10, 100, 150, 200, 250, 300):                                      # the sum of the two prices is unique even at the kinks
    near(both(hours([d, 200]))[0], 20, 1e-4), near(both(hours([d, 200]))[1], 20, 1e-4)
near(10 - 40, -30), near(10 + 40, 50)
P.says("$10 - 40$ and $10 + 40$, so their sum is 20 at every load above zero")
for d in range(0, 151, 10):
    x = [d, d + 50, 0, 150 - d]
    near(two.c @ x, 8000 - 30*d)
P.says("G1 produces $d$ and $d + 50$, and G2 produces 0 and $150 - d$", r"$0 \le d \le 150$", "$10(2d + 50) + 50(150 - d)$, which is $8,000 - 30d$", "| 0 to 150 | $8,000 - 30d$ | −30 |", "| 150 to 250 | $2,000 + 10d$ | 10 |", "| above 250 | $50d - 8,000$ | 50 |", "the range extends from 0 to 150 MW")
# the table under the lab
word = lambda v: f"{v:.0f}".replace("-", "−")
for d in (100, 150, 200, 250, 300):
    q = hours([d, 200])
    cell = ["{}".format(word(a)) if abs(a - b) < 1e-4 else f"every value from {word(a)} to {word(b)}" for a, b in q.prices()[:2]]
    P.says(f"<tr><td>{d} MW</td><td>${q.value():,.0f}</td><td>{cell[0]}</td><td>{cell[1]}</td></tr>")
P.says("from 10 to 350 MW")

# the vote on 200 MW, the ledger
near(5000 - 30*100, 2000), near(C(200), 4000)
P.says(r"$5,000 - 30 \cdot 100 = 2,000$", "The true cost is $4,000", "It is at least $2,000.", "below 150 MW. It is 10 between 150 and 250 MW, and 50 above", "saves $30 over the two hours")

# ------------------------------------------------------------------ session 7: a full row with the price zero, and the turbine
plant = lambda turbine=100, export=70, cooling=160: Program("max", [30, 40], [([1, 1], "<=", turbine), ([1, 0], "<=", export), ([1, 2], "<=", cooling)])
q = plant(export=40)
best, x = q.plan()
near(x[0], 40, 1e-4), near(q.b @ [20, 0, 10], best, 1e-4)
assert (q.A.T @ [20, 0, 10] >= q.c).all() and q.prices()[1][0] < 1e-6
P.says("the prices $(20, 0, 10)$ still prove it optimal", "With an export line of exactly 40 MW")
best, x = plant().plan()
near(best, 3600, 1e-4), near(abs(x - [40, 60]).max(), 0, 1e-4), only(plant().prices(), [20, 0, 10])

# ------------------------------------------------------------------ the hour of session 1
capacity, cost = np.array([400, 300, 200]), np.array([10, 40, 100])
hour = lambda load, c=cost: Program("min", c, [([1, 1, 1], ">=", load)] + [((-np.eye(3)[i]).tolist(), ">=", -capacity[i]) for i in range(3)])
curve = lambda d: 10*min(d, 400) + 40*max(0, min(d, 700) - 400) + 100*max(0, d - 700)
for d in (0, 1, 399, 400, 401, 600, 601, 700, 701, 800, 900):
    near(hour(d).value(), curve(d), 1e-3)
assert hour(901).solve()[0] == "infeasible"
for d, slope in ((1, 10), (200, 10), (399, 10), (401, 40), (600, 40), (699, 40), (701, 100), (899, 100)):
    only(hour(d).prices()[:1], [slope])
between(hour(400).prices()[0], 10, 40), between(hour(700).prices()[0], 40, 100), between(hour(400).prices()[1], 0, 30)
low, high = hour(900).prices()[0]                                            # the last load with a feasible plan: every price from the last slope on
near(low, 100, 1e-4)
assert np.isinf(high)
exact = lambda price, d: [e for e in range(901) if abs(curve(e) - curve(d) - price*(e - d)) < 1e-9]
assert exact(25, 400) == exact(39, 400) == [400] and exact(40, 400) == list(range(400, 701)) and exact(10, 400) == list(range(401))
P.says("At the last $d$ with a feasible plan, if there is one, they are all numbers from the last slope upward, and at the first $d$ all numbers up to the first slope", "a price strictly between the two slopes has a range of one point")
for lam in np.linspace(10, 40, 7):
    y = np.array([lam, lam - 10, 0, 0])
    assert (hour(400).A.T @ y <= cost + 1e-9).all()
    near(hour(400).b @ y, 4000)
P.says(r"$400\lambda - 400(\lambda - 10) = 4,000$", "the hour costs $4,000", "comes from Mid and costs $40. One less saves $10 at Base", "The slopes are the prices 10, 40 and 100", "exact from 400 to 700 MW and too low elsewhere", "Above 900 MW no dispatch exists")
near(curve(401) - curve(400), 40), near(curve(400) - curve(399), 10)
at = np.array([400, 0, 0])
assert (at.sum() == 400) + (at == capacity).sum() + (at == 0).sum() == 4
# the drawing: 333 units for 900 MW from x = 56, 228 units for 36,000 dollars from y = 240
X, Y = lambda d: f"{round(56 + d*333/900, 1):g}", lambda c: f"{round(240 - c*228/36000, 1):g}"
P.says(f"M{X(800)} {Y(20000)}L{X(800)} {Y(curve(800))}", f"M{X(400)} 271L{X(700)} 271", f'cx="{X(400)}" cy="{Y(curve(400))}"', f'cx="{X(700)}" cy="{Y(curve(700))}"')
near(12000 + 40*(800 - 600), 20000)
P.says(f"M{X(300)} {Y(0)}L{X(900)} {Y(24000)}", f"M{X(0)} {Y(0)}L{X(400)} {Y(curve(400))}", f"M{X(400)} {Y(curve(400))}L{X(700)} {Y(curve(700))}", f"M{X(700)} {Y(curve(700))}L{X(900)} {Y(curve(900))}", f'cx="{X(600)}" cy="{Y(curve(600))}"')
near(12000 + 40*(300 - 600), 0), near(12000 + 40*(900 - 600), 24000)
assert all((curve(d) - 12000 - 40*(d - 600) == 0) == (400 <= d <= 700) and curve(d) >= 12000 + 40*(d - 600) for d in range(901))
# error analysis
near(hour(800).value(), 26000, 1e-3), near(curve(800) - curve(600), 14000), near(100*40 + 100*100, 14000)
P.says(r"$40 \cdot 200 = 8,000$", "together $14,000 more per hour", "gives $26,000, and subtract the $12,000")

# ------------------------------------------------------------------ the theorems on random programs: complementary slackness, convexity, and the set of shadow prices between the two slopes
rng, tested, bent, last = np.random.default_rng(8), 0, 0, 0
while tested < 90:
    m, n = rng.integers(2, 5, 2)
    rows = [(rng.integers(-3, 6, n).tolist(), str(rng.choice(["<=", ">=", "="], p=[.45, .4, .15])), int(rng.integers(-6, 18))) for _ in range(m)]
    p = Program(str(rng.choice(["min", "max"])), rng.integers(-5, 9, n), rows)
    if p.solve()[0] != "optimal":
        continue
    tested += 1
    turn = 1 if p.sense == "min" else -1
    _, _, x = p.solve()
    ends = p.prices()
    for i, (low, high) in enumerate(ends):                                   # a row with slack in one optimal plan has the multiplier zero in every optimal dual solution
        if abs(p.A[i] @ x - p.b[i]) > 1e-6:
            near(low, 0, 1e-4), near(high, 0, 1e-4)
    def C(d):
        return Program(p.sense, p.c, [(r[0], r[1], d if i == 0 else r[2]) for i, r in enumerate(rows)]).value()
    # the right side of the first row moves to a kink, if the curve has one at a whole number close by
    h, d = 1e-3, rows[0][2]
    level = {v: C(v) for v in np.arange(d - 5, d + 5.5, 0.5)}
    whole = [v for v in range(d - 4, d + 5) if np.isfinite([level[v - .5], level[v], level[v + .5]]).all() and abs(level[v - .5] + level[v + .5] - 2*level[v]) > 1e-5]
    d = whole[0] if whole else d
    here = C(d)
    before, after = (here - C(d - h))/h, (C(d + h) - here)/h                 # -inf or inf where no plan exists
    if p.sense == "max":
        before, after = after, before
    low, high = Program(p.sense, p.c, [(r[0], r[1], d if i == 0 else r[2]) for i, r in enumerate(rows)]).prices()[0]
    assert (np.isinf(low) and np.isinf(before)) or abs(low - before) < 1e-3, (low, before)
    assert (np.isinf(high) and np.isinf(after)) or abs(high - after) < 1e-3, (high, after)
    bent += high - low > 1e-3
    for e in rng.uniform(-15, 15, 6):                                        # the line never passes the curve
        for price in (v for v in (low, high) if np.isfinite(v)):
            assert turn*(C(d + e) - here - price*e) >= -1e-5
    # the proof of (c): with the right side as a variable d' (a difference of two columns) and price*d' subtracted, the best value is C(d) - price*d, and the dual fixes the multiplier
    price = (low + high)/2 if np.isfinite(high - low) else low + 2 if np.isfinite(low) else high - 2 if np.isfinite(high) else 1.0
    q = Program(p.sense, np.r_[p.c, -price, price], [(r[0] + ([-1, 1] if i == 0 else [0, 0]), r[1], 0 if i == 0 else r[2]) for i, r in enumerate(rows)])
    near(q.value(), here - price*d, 1e-4), only(q.prices()[:1], [price], 1e-3)
    # the last right side with a feasible plan, for a row with >= the largest value of its left side: the shadow prices go from the last slope on, without end
    if p.signs[0] == ">=":
        v = cp.Variable(n, nonneg=True)
        q = cp.Problem(cp.Maximize(p.A[0] @ v), [a @ v <= b if s == "<=" else a @ v >= b if s == ">=" else a @ v == b for a, s, b in zip(p.A[1:], p.signs[1:], p.b[1:])])
        q.solve(solver=cp.HIGHS)
        if q.status == "optimal" and abs(q.value - round(q.value)) < 1e-7:     # a whole number, so that no rounding opens or closes the program
            end = round(q.value)
            low, high = sorted(turn*Program(p.sense, p.c, [(r[0], r[1], end if i == 0 else r[2]) for i, r in enumerate(rows)]).prices()[0])
            near(low, turn*(C(end) - C(end - h))/h, 1e-3)
            assert np.isinf(high) and C(end + h) in (np.inf, -np.inf)
            last += 1
assert 10 <= bent <= 60 and last >= 5, (bent, last)

# ------------------------------------------------------------------ the cells
cells = {m[1]: m[2] for m in re.finditer(r"^::: \{\.cx-py[^}]*#(cell-\w+(?:-\w+)*)[^}]*\}\n```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)}
space, printed = {}, io.StringIO()
with contextlib.redirect_stdout(printed):
    for name in ("cell-two-hours", "cell-sweep", "cell-day"):
        exec(cells[name], space)
assert space["loads"].tolist() == list(range(0, 360, 10)) and not {150, 250} & {d + 5 for d in space["loads"]}
for d, row in zip(space["loads"], space["prices"]):                          # each step of the drawing has one price from end to end
    only(hours([d + 5, 200]).prices()[:2], row), near(hours([d + 10, 200]).value() - hours([d, 200]).value(), 10*row[0], 1e-3), near(row.sum(), 20, 1e-4)
near(hours([151, 200]).value() - hours([150, 200]).value(), 10, 1e-4), near(hours([149, 200]).value() - hours([150, 200]).value(), 30, 1e-4)
assert "10 $ for one more MW at 150 MW\n30 $ for one MW less\n" in printed.getvalue()
again = io.StringIO()
with contextlib.redirect_stdout(again):                                      # the change that the comment of the first cell asks for: one number, four new lines
    exec(cells["cell-two-hours"].replace("first = 100 ", "first = 300 "), {})
assert again.getvalue().split("\n")[:4] == ["7,000 $ for both hours", "50 $/MWh, price of hour 1", "-30 $/MWh, price of hour 2", "50 $ for one more MW in hour 1"], again.getvalue()
near(space["two_hours"](300)[0], 7000, 1e-4), near(space["two_hours"](301)[0] - 7000, 50, 1e-4), near(abs(space["two_hours"](300)[1] - [50, -30]).max(), 0, 1e-4)
day, price = space["day"], space["price"]
assert day[5] == 609 and day.max() < 900


def island(loads, steady=True, limit=25):
    """the day once more, with the outputs of Base and Mid as variables and Peaker as the rest: cost, Base, Mid, Peaker"""
    base, mid = cp.Variable(24, nonneg=True), cp.Variable(24, nonneg=True)
    rest = loads - base - mid
    rules = [base <= 400, mid <= 300, rest >= 0, rest <= 200, mid[1:] - mid[:-1] <= limit, mid[:-1] - mid[1:] <= limit] + ([base[1:] == base[:-1]] if steady else [])
    q = cp.Problem(cp.Minimize(10*cp.sum(base) + 40*cp.sum(mid) + 100*cp.sum(rest)), rules)
    q.solve(solver=cp.HIGHS)
    return q.value, base.value, mid.value, rest.value


whole, base, mid, peak = island(day)
near(whole, space["cost"], 1e-3), near(island(day, False)[0], space["easier"], 1e-3)
assert np.flatnonzero(price < 0).tolist() == [5, 16]
for t in range(24):                                                          # every price is the change of the cost for one megawatt less and for one more
    step = np.eye(24)[t]
    near(island(day + step)[0] - whole, price[t], 1e-3), near(whole - island(day - step)[0], price[t], 1e-3)
    near(island(day + step, False)[0] - space["easier"], space["other"][t], 1e-3)
near(price[5], -80, 1e-4), near(price[16], -20, 1e-4), near(3*40 - 2*100, -80), near(space["other"].min(), 10, 1e-4)
assert (island(day, False)[1] < 400 - 1e-6).any()
P.says(r"$3 \cdot 40 - 2 \cdot 100 = -80$", "10 December", "changes by at most 25 MW")
import datetime
assert datetime.date(2025, 1, 1) + datetime.timedelta(343) == datetime.date(2025, 12, 10)

# ------------------------------------------------------------------ exercises
three = hours([120, 200, 90])
best, x = three.plan()
near(abs(x - [120, 140, 90, 0, 60, 0]).max(), 0, 1e-4), only(three.prices(), [10, 50, -30, 0, 0, 0, 40])
P.answers("p-test", [best, three.prices()[2][0]])
A = np.array([120, 120, 90, 0, 80, 0])
assert (three.A[:3] @ A == three.b[:3]).all() and (three.A[3:] @ A > three.b[3:]).all() and three.c @ A > best
near(10*350 + 50*60, 6500), near(10*120 + 50*200 - 30*90 - 40*50, 6500)
best, x = hours([120, 200, 91]).plan()
near(best, 6470, 1e-4), near(abs(x - [120, 141, 91, 0, 59, 0]).max(), 0, 1e-4)
P.says("| A | 120, 120, 90 | 0, 80, 0 |", "| B | 120, 140, 90 | 0, 60, 0 |", r"$10 \cdot 350 + 50 \cdot 60 = 6,500$", r"$10 \cdot 120 + 50 \cdot 200 - 30 \cdot 90 - 40 \cdot 50$", "falls by 30 to $6,470", r"$\mu^- = 40$ and $\lambda_3 = -30$")

earn = lambda **k: plant(**k).value()
for T in (80, 90, 100, 115):
    near(earn(turbine=T), 1600 + 20*T, 1e-4)
for K in (130, 150, 160, 200):
    near(earn(cooling=K), 2000 + 10*K, 1e-4)
between(plant(turbine=80).prices()[0], 20, 40), between(plant(turbine=115).prices()[0], 0, 20), between(plant(cooling=130).prices()[2], 10, 20), between(plant(cooling=200).prices()[2], 0, 10)
near(earn(turbine=150) - 3600, 300, 1e-4), near(earn(cooling=210) - 3600, 400, 1e-4), near(earn(turbine=150, cooling=210), 4900, 1e-4)
near(abs(plant(turbine=150, cooling=210).plan()[1] - [70, 70]).max(), 0, 1e-4), near(abs(plant(turbine=120).plan()[1] - [70, 45]).max(), 0, 1e-4), near(abs(plant(cooling=205).plan()[1] - [0, 100]).max(), 0, 1e-4)
P.answers("p-range", [115, 400, 1300])
P.says(r"$80 \le T \le 115$", "earns $1,600 + 20T$", "$3,900 - 3,600 = 300$", r"$130 \le K \le 200$", "earns $2,000 + 10K$", "$4,000 - 3,600 = 400$", "They earn $4,900, a gain of 1,300", "together forecast 1,500", "the sum is off by $200", "because the price of $20 stops holding before 150 MW")
near(50*20 + 50*10, 1500), near(1500 - 1300, 200)

P.answers("p-offer", [hours([300, 200]).value(), min(range(0, 351), key=lambda d: hours([d, 200]).value() if d % 10 == 0 else 1e9)])
near(abs(hours([300, 200]).plan()[1] - [250, 200, 50, 0]).max(), 0, 1e-4), near(500*10, 5000), near(5000 - 30*200, -1000), near(5000 - hours([150, 200]).value(), 1500, 1e-4)
P.says("$5,000 - 6,000 = -1,000$", "$4,500 + 2,500 = 7,000$", "This is $2,000 more than before", "cost $3,500", "150 MW beyond the end", "must produce 500 MWh", "which saves $1,500")

change = {k: island(day + k*np.eye(24)[5])[0] - whole for k in range(-22, 23)}
steps = {609 + k: change[k + 1] - change[k] for k in range(-22, 22)}
for load, step in steps.items():
    near(step, -140 if load < 595 else -80 if load < 610 else 100, 1e-3)
P.answers("p-day", [change[20], 610, 595])
P.says("a saving of $1,600", "costs $1,820 more", "holds from 595 to 610 MW", "Mid produces 185 MW in the hour before and 209 MW at 5:00", r"$4 \cdot 40 - 3 \cdot 100 = -140$", "at a price of −$80/MWh", "needs 609 MW")
near(mid[4], 185, 1e-4), near(mid[5], 209, 1e-4), near(80*20, 1600), near(4*40 - 3*100, -140)
low = island(day - 14*np.eye(24)[5])[2]
near(abs((mid - low)[5:8] - 14).max(), 0, 1e-4), near(low[8] - low[7], 25, 1e-4), near(island(day - 15*np.eye(24)[5])[3][8], 1, 1e-4)
assert (peak > 1e-6).nonzero()[0].tolist() == [6, 7, 17]
code = re.search(r"### [^\n]*\{#p-day\}.*?^```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)[1]
with contextlib.redirect_stdout(io.StringIO()) as shown:
    exec(code, space)
lines = shown.getvalue().split("\n")
near(float(lines[0]), 1820, 1e-3)
assert "594 MW: -140 $ for one more" in lines and "595 MW: -80 $ for one more" in lines and "609 MW: -80 $ for one more" in lines and "610 MW: 100 $ for one more" in lines

G = lambda c: 400*c + 8000 if c <= 40 else 300*c + 12000 if c <= 100 else 100*c + 32000
for c in (0, 10, 25, 40, 41, 70, 100, 101, 150):
    near(hour(600, [c, 40, 100]).value(), G(c), 1e-3)
P.answers("p-costs", [G(70)])
P.says("$G = 400c + 8,000$", "$G = 300c + 12,000$", "$G = 100c + 32,000$", r"$12,000 + 400 \cdot 60 = 36,000$", "The true least cost is $33,000")
near(12000 + 400*60, 36000)

# ------------------------------------------------------------------ questions
waste = hours([100, 200], sign=">=")
near(waste.value(), 3500, 1e-4), only(waste.prices()[:1], [0]), near(abs(waste.plan()[1] - [150, 200, 0, 0]).max(), 0, 1e-4)
P.says("would produce 150 and 200 MW, throw away 50 MW in hour 1, and serve both hours for $3,500")
near(hours([100, 200], 51).value() - 5000, -40, 1e-4)
P.says("$-40 - 0 = -40$ dollars", "with the multipliers 40 and 0")
near(30*50 + 40*50, 3500), near(1000 + 70*20, 2400), near(min(30*50, 1000 + 30*20), 1500)
P.says("promises at least $3,500", "serves them for $2,400")
P.done()
