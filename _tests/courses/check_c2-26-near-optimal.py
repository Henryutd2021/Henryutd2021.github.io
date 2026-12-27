"""Numbers of session 26: each is computed here from the statement of the problem, then looked for on the page.
Second methods: the end of a range is confirmed by the least cost with the quantity fixed there, which has to equal the limit;
the propositions are tried on random linear programs; the cuts of the last cell have to end where the whole model ends."""
import contextlib
import io
import itertools
import os
import re

import numpy as np
from meridia import lp, mini, whole
from page_numbers import Page, near
from scipy import sparse
from scipy.optimize import linprog

os.environ["COURSE_NO_PLOT"] = "1"
P = Page("large-scale-optimization/26-near-optimal")
rng = np.random.default_rng(26)


def code(anchor):
    """the Python block after this place of the page"""
    return re.search(r"```\{\.python\}\n(.*?)```", P.raw[P.raw.index(anchor):], re.S).group(1)


def least(cost, most, need, extra=()):
    """least cost of `need` units, with rows a @ x <= b in extra"""
    A, b = ([r[0] for r in extra], [r[1] for r in extra]) if extra else (None, None)
    r = linprog(cost, A_ub=A, b_ub=b, A_eq=[np.ones(len(cost))], b_eq=[need], bounds=[(0, m) for m in most], method="highs")
    return r if r.status == 0 else None


def ends(cost, most, need, slack, d):
    """smallest and largest d @ x within the slack; each end has to cost exactly the limit, or be the end over all plans"""
    best = least(cost, most, need).fun
    limit, out = best * (1 + slack), []
    for sign in (1, -1):
        r = least(sign * np.array(d, float), most, need, [(cost, limit)])
        out.append(sign * r.fun)
        edge = least(cost, most, need, [(sign * np.array(d, float), r.fun + 1e-9)]).fun
        free = least(sign * np.array(d, float), most, need).fun
        assert abs(edge - limit) < 1e-5 or abs(free - r.fun) < 1e-6, (edge, limit)
    return out


# ---- the example: 100 units from wind, solar and gas
COST, MOST, UNIT = [40, 50, 60], [60, 60, None], np.eye(3)
best = least(COST, MOST, 100)
near(best.fun, 4400)
np.testing.assert_allclose(best.x, [60, 40, 0], atol=1e-9)
near(best.eqlin.marginals[0], 50)                              # the price of a unit
near(best.lower.marginals[2], 10)                              # reduced cost of gas
near(best.upper.marginals[0], -10)                             # price of the limit of wind
five, two = [np.array([ends(COST, MOST, 100, e, d) for d in UNIT]) for e in (0.05, 0.02)]
np.testing.assert_allclose(five, [[39, 60], [18, 60], [0, 22]], atol=1e-6)
np.testing.assert_allclose(two, [[51.2, 60], [31.2, 48.8], [0, 8.8]], atol=1e-6)
P.says("60 units of wind and 40 of solar cost \\$4,400. The slack is \\$220", "$60 - 50 = 10$ dollars more", "$50 - 40 = 10$ dollars more",
       "22 units, with 60 of wind and 18 of solar", "Solar replaces 20 units of wind for \\$200", "costs \\$20, so wind falls to 39",
       "39 units of wind, 22 of gas and 39 of solar cost \\$4,830, which is 9.8% more", "a plan with 22% gas costs 5% more",
       "wind ranges from 39 to 60 units, solar from 18 to 60 and gas from 0 to 22", "A unit of gas costs \\$10 more than the unit of solar")
for x in ([60, 40, 0], [60, 18, 22], [39, 60, 1], [40, 60, 0], [39, 39, 22]):
    w, s, g = x
    near(np.dot(COST, x), 4400 + 10 * g + 10 * (60 - w))
    near(sum(x), 100)
    name = {(60, 40, 0): "Least cost", (60, 18, 22): "Most gas", (39, 60, 1): "Least wind", (40, 60, 0): "Most solar", (39, 39, 22): "Least wind and most gas"}[tuple(x)]
    more = f"{100 * (np.dot(COST, x) / 4400 - 1):.1f}%".replace("0.0%", "0%")
    P.says(f'<tr><td>{name}</td><td>{w}</td><td>{s}</td><td>{g}</td><td>{np.dot(COST, x):,}</td><td>{more}</td></tr>')
for x, label in (([60, 40, 0], "least cost"), ([60, 18, 22], "most gas"), ([39, 60, 1], ""), ([39, 39, 22], "")):
    P.says(f"{label}</text>", f">{x[0]}, {x[1]}, {x[2]}</text>", f"${np.dot(COST, x):,}</text>")      # the figure, and where its dots lie
    r = "7" if x[2] == 0 else "6"
    P.says(f'cx="{38 + 6.4 * (x[0] - 28):.1f}" cy="{24 + 4.9 * (68 - x[1]):.1f}" r="{r}"'.replace('.0"', '"'))
near(430 / 4400, 0.0977, 1e-4)
mix = np.array([50, 30, 20])                                   # within all three ranges, and not within the slack
assert ((five[:, 0] <= mix) & (mix <= five[:, 1])).all() and mix.sum() == 100 and 10 * 20 + 10 * (60 - 50) > 220
near(np.dot(COST, mix), 4700)
near(4700 / 4400 - 1, 0.068, 3e-4)
P.says("A plan with 50 units of wind, 30 of solar and 20 of gas lies within all three ranges but costs \\$4,700, 6.8% more than the least cost", r"$10\,g + 10\,(60 - w) \le 220$")

# ---- the propositions on random linear programs: min c x, A x >= b, 0 <= x
def ranged(c, A, b, d, limit):
    out = []
    for sign in (1, -1):
        r = linprog(sign * d, A_ub=np.vstack([-A, c]), b_ub=np.r_[-b, limit], bounds=[(0, None)] * len(c), method="highs")
        out.append(sign * r.fun if r.status == 0 else np.nan)
    return out


for _ in range(25):
    A, c = rng.uniform(0, 1, (5, 7)), rng.uniform(1, 5, 7) * (1 if rng.random() < 0.8 else -1)
    if c[0] < 0:                                               # a negative optimal value: rows that limit x from above
        A = -A
    b = A @ rng.uniform(0, 3, 7) - rng.uniform(0, 1, 5)
    r = linprog(c, A_ub=-A, b_ub=-b, bounds=[(0, None)] * 7, method="highs")
    assert r.status == 0 and (r.fun > 0) == (c[0] > 0)
    y = -r.ineqlin.marginals
    red = c - A.T @ y
    assert y.min() > -1e-9 and red.min() > -1e-8
    d, slack = rng.normal(size=7), np.linspace(0, 0.2, 9)
    rng_ = np.array([ranged(c, A, b, d, r.fun + e * abs(r.fun) + 1e-9) for e in slack])
    assert (np.diff(rng_[:, 0]) <= 1e-6).all() and (np.diff(rng_[:, 1]) >= -1e-6).all()            # monotone
    assert (np.diff(rng_[:, 0], 2) >= -1e-5).all() and (np.diff(rng_[:, 1], 2) <= 1e-5).all()      # convex, concave
    for e in (0.03, 0.2):                                      # what a deviation costs, for vertices of the near-optimal set
        for _ in range(4):
            x = linprog(rng.normal(size=7), A_ub=np.vstack([-A, c]), b_ub=np.r_[-b, r.fun + e * abs(r.fun)], bounds=[(0, None)] * 7, method="highs")
            if x.status == 0:
                near(c @ x.x - r.fun, red @ x.x + y @ (A @ x.x - b), 1e-6)
                assert (red * x.x).max() <= e * abs(r.fun) + 1e-6 and (y * (A @ x.x - b)).max() <= e * abs(r.fun) + 1e-6

# ---- the range of one capacity: the problem of session 7, with its true cost and with the first two cuts
grid = np.arange(30, 200, 0.1)


def true(x):
    """25 a megawatt, and the hour of 90 MW at least cost: x MW at 10, 60 MW at 40"""
    return 25 * x + linprog([10, 40], A_ub=[[-1, -1]], b_ub=[-90], bounds=[(0, x), (0, 60)], method="highs").fun


def guess(x):
    return 25 * x + max(3600 - 30 * x, 0)


S7 = Page("large-scale-optimization/07-benders")
S7.says(r"$\theta \ge 3{,}600 - 30x$", r"$\theta \ge 900$", r"$x \ge 30$", "The plan costs $3{,}900$", "$2{,}250 + 900 = 3{,}150$", "With $Q(90) = 900$ the plan costs $3{,}150$")
costs = np.array([true(x) for x in grid])
near(costs.min(), 3150, 1e-6)
near(grid[costs.argmin()], 90, 1e-6)
limit = 1.05 * 3150
near(limit, 3307.5)
for cost, low, high in ((true, 58.5, 96.3), (guess, 58.5, 132.3)):
    near(cost(low), limit, 1e-6)
    near(cost(high), limit, 1e-6)
    within = [x for x in grid if cost(x) <= limit + 1e-6]
    near(min(within), low, 1e-6)
    near(max(within), high, 1e-6)
near(true(132.3), 4207.5, 1e-6)
near(true(132.3) / 3150 - 1, 0.336, 1e-3)
near(max(3600 - 30 * 132.3, 900), 900)
near(min(guess(x) for x in grid), 3000, 1e-6)
within = [x for x in grid if guess(x) <= 1.05 * 3000 + 1e-6]
near(min(within), 90, 1e-6)
near(max(within), 126, 1e-6)
P.says("The limit is \\$3,307.50", r"$3{,}600 - 5x \le 3{,}307.5$", r"$25x + 900 \le 3{,}307.5$", "between 58.5 and 96.3 MW", r"$25x = 3{,}307.5$: 132.3 MW",
       "The operation at 132.3 MW costs \\$900, so the plan costs \\$4,207.50, 34% more", "this plan costs \\$3,307.50", "this is \\$3,000, and 5% more is \\$3,150. The range becomes 90 to 126 MW",
       "this plan: $4,207.50</text>", "132.3 MW fails this check, 96.3 MW passes it", "Every plan within 5% has at most 96.3 MW")
X, Y = (lambda v: 46 + 3.2 * (v - 40)), (lambda v: 274 - 0.16 * (v - 2850))
P.says("M46 186L206 226L366 26", "M206 226L302 250L366 170")
for x, y, a, b in ((40, true(40), 46, 186), (90, true(90), 206, 226), (140, true(140), 366, 26), (120, guess(120), 302, 250), (140, guess(140), 366, 170),
                   (58.5, limit, 105.2, 200.8), (96.3, limit, 226.2, 200.8), (132.3, limit, 341.4, 200.8), (132.3, true(132.3), 341.4, 56.8)):
    near(X(x), a, 0.1)
    near(Y(y), b, 0.1)

# ---- the cells of the page
space, printed = {}, io.StringIO()
with contextlib.redirect_stdout(printed):
    exec(code("#cell-ranges"), space)
    exec(code("#cell-meridia"), space)
    exec(code("#cell-flat"), space)
lines = printed.getvalue().splitlines()
P.says(*[re.sub(r"\s+", " ", v) for v in lines])
assert lines[:4] == ["least cost 4,400 $; within 5%:", "39.0 to 60.0 wind", "18.0 to 60.0 solar", " 0.0 to 22.0 gas"]
m, first, ranges, groups, names = (space[k] for k in ("m", "first", "ends", "groups", "names"))
c, A, b, ub = whole(m)
P.says(f"{len(c):,} variables, of which {len(m.cx)} are decisions to build", "three regions and one week from each season in periods of three hours")
assert m.step == 3 and len(m.blocks) == 4
near(first.cost, 9544.33, 0.01)
again = linprog(c, A_ub=-A, b_ub=-np.asarray(b), bounds=np.c_[np.zeros(len(c)), ub], method="highs-ipm")
near(again.fun, first.cost, 1e-2)


def fixed(s, total, extra=()):
    """least cost of the whole model if the group s has this total"""
    d = np.isin(np.arange(len(c)), groups[s]) * 1.0
    return lp(c, sparse.vstack([A, sparse.csr_array([d])]), np.r_[b, total], ub, equal=[len(b)]).cost


for s in names:                                                # every end costs the limit, or is a limit of the capacity itself
    for k, e in enumerate(space["slacks"]):
        for sign in (1, -1):
            v = ranges[s, sign][k]
            bound = 0 if sign == 1 else sum(ub[i] for i in groups[s])
            if abs(v - bound) > 1e-6:
                near(fixed(s, v), first.cost * (1 + e), 0.05)
            else:
                assert fixed(s, bound) <= first.cost * (1 + e) + 1e-3
built = {s: first.x[groups[s]].sum() for s in names}
for s in names[:3]:                                            # the totals are unique at the optimum
    d = np.isin(np.arange(len(c)), groups[s]) * 1.0
    for sign in (1, -1):
        r = lp(sign * d, sparse.vstack([A, sparse.csr_array([-c])]), np.r_[b, -first.cost * (1 + 1e-9)], ub)
        near(sign * r.cost, built[s], 0.02)
P.says(f"{built['gas']:.1f} GW of gas, {built['wind']:.1f} GW of wind and {built['solar']:.1f} GW of solar for {first.cost:,.0f} million dollars a year",
       f"The {built['wind']:.1f} GW describe the least-cost plan, but other plans within 5% need not have them", "The model has no storage",
       f"A plan with {ranges['wind', 1][2]:.1f} GW of wind and a plan with {ranges['wind', -1][2]:.1f} GW cost at most 1% more",
       "the first percent adds almost 12 GW to the largest solar capacity. The five percentage points from 5% to 10% together add about 10 GW",
       f"at least {ranges['gas', 1][4]:.1f} GW of gas")
assert list(m.techs) == ["gas", "wind", "solar"]                # nothing stores energy
wind, gas = [np.isin(np.arange(len(c)), groups[s]) * 1.0 for s in ("wind", "gas")]
same = lp(-gas, sparse.vstack([A, sparse.csr_array([-c]), sparse.csr_array([wind])]), np.r_[b, -1.05 * first.cost, built["wind"]], ub, equal=[len(b) + 1])
assert -same.cost > built["gas"] + 2                            # another plan within 5% has the same wind
near(ranges["solar", -1][2] - built["solar"], 11.8, 0.05)
near(ranges["solar", -1][5] - ranges["solar", -1][4], 10.3, 0.05)
near(ranges["wind", 1][4], 0)
load = np.array([k.h.reshape(m.periods, -1)[:, :3].sum(axis=1) for k in m.blocks])      # the balances of the three regions
P.says(f"half of the highest load in the model, {load.max():.1f} GW")
near(ranges["gas", 1][4] / load.max(), 0.5, 0.005)
for v in (8, 29):                                              # convex in between
    assert fixed("wind", v) < 1.01 * first.cost
P.says("anything from 8 to 29 GW of wind costs less than 1% more")
curve = {s: space["curves"][s.capitalize()] for s in names[:3]}
for s in names[:3]:                                            # the drawn curve lies on or above the true one, and close to it
    for v in (5, 12, 18, 22, 30, 40):
        if np.isfinite(curve[s][v]):
            near(curve[s][v], 100 * (fixed(s, v) / first.cost - 1) + 0.4, 0.41)

# ---- the last cell: the ends with cuts are the ends of the whole model
printed = io.StringIO()
with contextlib.redirect_stdout(printed):
    exec(code("#cell-master"), space)
lines = printed.getvalue().splitlines()
near(float(re.search(r"[\d,.]+", lines[0]).group().replace(",", "")), first.cost, 0.1)
assert len(lines) == 7 and all(len(v) <= 31 for v in lines), lines      # a phone shows 31 characters
for s, line, after in zip(names, lines[1::2], lines[2::2]):
    end, (said, more) = float(re.search(r"[\d.]+", line).group()), [float(v) for v in re.findall(r"[\d.]+", after)]
    near(end, ranges[s, -1][4], 0.1)
    assert said >= end - 0.05 and more >= 5 and s in line, line
assert said > 60                                               # solar: far too wide on the finished master

# ---- the near tie: gas in the Capital region for less than 1,000 dollars a year
d = np.eye(len(c))[m.x_names.index("gas Capital")]
near(first.cost * 1e-7 * 1e6, 954, 1)
tie = [sign * lp(sign * d, sparse.vstack([A, sparse.csr_array([-c])]), np.r_[b, -first.cost * (1 + 1e-7)], ub).cost for sign in (1, -1)]
near(tie[0], 10.3, 0.05)
near(tie[1], 11.5, 0.05)
P.says("less than \\$1,000 a year moves the gas in the Capital region anywhere between 10.3 and 11.5 GW")

# ---- questions: the share of the box that one budget fills, and gas in blocks
for n in (2, 5):
    x = rng.random((400_000, n))
    near((x.sum(axis=1) <= 1).mean(), 1 / np.prod(np.arange(1, n + 1)), 0.003)
assert 1 / 120 < 0.01
blocks = [g for g in range(0, 100, 10) if (r := least([40, 50], [60, 60], 100 - g)) and r.fun + 60 * g <= 4620]
assert blocks == [0, 10, 20]

# ---- exercise: two percent
P.answers("p-two", [two[0, 0], two[2, 1], 100 * (least(COST, [60, 0, None], 100).fun / 4400 - 1)])
P.says("The slack is \\$88", "attained by $(60, 31.2, 8.8)$", "attained by $(51.2, 48.8, 0)$", "31.2 and 48.8", "$400 / 4{,}400 = 9.09\\%$", "solar ranges from 31.2 to 40")
near(4400 * 0.02, 88)
solar = [sign * linprog([0, sign, 0], A_ub=[COST], b_ub=[4488], A_eq=[np.ones(3)], b_eq=[100], bounds=[(60, 60), (0, 60), (0, None)], method="highs").fun for sign in (1, -1)]
near(solar[0], 31.2, 1e-6)
near(solar[1], 40, 1e-6)

# ---- exercise: the most different plan, by all signs; then two rounds of the older method
x0, far = np.array([60, 40, 0]), []
for signs in itertools.product((1, -1), repeat=3):
    r = linprog(-np.array(signs, float), A_ub=[COST], b_ub=[4620], A_eq=[np.ones(3)], b_eq=[100], bounds=[(0, 60), (0, 60), (0, None)], method="highs")
    far.append((-r.fun - np.dot(signs, x0), tuple(np.round(r.x, 6))))
hop = linprog([1, 1, 0], A_ub=[COST], b_ub=[4620], A_eq=[np.ones(3)], b_eq=[100], bounds=[(0, 60), (0, 60), (0, None)], method="highs")
P.answers("p-different", [max(far)[0], hop.x[2]])
np.testing.assert_allclose(max(far)[1], [60, 18, 22], atol=1e-6)
np.testing.assert_allclose(hop.x, [60, 18, 22], atol=1e-6)
P.says("The maximum is 44 at $g = 22$: the plan $(60, 18, 22)$", "$a \\le 21$ and $g \\le 22$", r"$a + g + |a - g| = 2 \max(a, g)$")
near(max(a for a in np.arange(0, 22, 0.01) for g in (22 - a,) if a - g <= 20 + 1e-9), 21, 1e-6)
M = 200.0                                                      # the program with binaries, on the same plans
row = [[-1 if i == j else 0 for i in range(3)] + [1 if i == j else 0 for i in range(3)] + [M if i == j else 0 for i in range(3)] for j in range(3)]
mirror = [[1 if i == j else 0 for i in range(3)] + [1 if i == j else 0 for i in range(3)] + [-M if i == j else 0 for i in range(3)] for j in range(3)]
G = -np.array(row + mirror + [COST + [0] * 6], float)
g = -np.r_[M - x0, x0, 4620]
r = lp(np.r_[np.zeros(3), -np.ones(3), np.zeros(3)], np.vstack([G, [1, 1, 1] + [0] * 6]), np.r_[g, 100], [60, 60, 100, 100, 100, 100, 1, 1, 1], equal=[7], integer=[6, 7, 8])
near(-r.cost, 44, 1e-5)

# ---- exercise: three figures and no range
cost, most = [30, 34, 37], [120, 100, 150]
r = least(cost, most, 200)
near(r.fun, 6320)
np.testing.assert_allclose(r.x, [120, 80, 0], atol=1e-9)
reach = np.array([ends(cost, most, 200, 0.02, d) for d in UNIT])
P.answers("p-figures", [reach[2, 1], 100 * (least(cost, [120, 0, 150], 200).fun / 6320 - 1)])
share = reach / 2
P.says("$3{,}600 + 2{,}720 = 6{,}320$ dollars", "The slack is \\$126.40", "up to 42.13 units of C, 21% of the output", "$240 / 6{,}320 = 3.80\\%$",
       f"{share[0, 0]:.0f} to {share[0, 1]:.0f}% A, {share[1, 0]:.0f} to {share[1, 1]:.0f}% B and up to {share[2, 1]:.0f}% C", "20 units at \\$4 and for 6.63 at \\$7")
near(6320 * 0.02, 126.4)
near(reach[0, 0], 120 - 20 - (126.4 - 80) / 7, 1e-6)

# ---- exercise: two analysts, first the program of the solution, then each plan by operating every week
printed = io.StringIO()
with contextlib.redirect_stdout(printed):
    exec(code("{#p-analysts}"), space)
two_weeks, other, within = space["two"], space["other"], space["reach"]


def operated(plan, model):
    return model.cx @ plan + sum(lp(k.q, k.W, k.h - k.T @ plan).cost for k in model.blocks)


n = len(m.cx)
more = [100 * (operated(other.x[:n], m) / first.cost - 1), 100 * (operated(first.x[:n], two_weeks) / other.cost - 1)]
P.answers("p-analysts", more)
near(other.x[groups["wind"]].sum(), 12.0, 0.01)
P.says("and reports 12.0 GW of wind", f"Gas {within['gas', 1][0]:.1f} to {within['gas', -1][0]:.1f} GW, wind {within['wind', 1][0]:.1f} to {within['wind', -1][0]:.1f} GW, solar {within['solar', 1][0]:.1f} to {within['solar', -1][0]:.1f} GW",
       f"costs {more[0]:.2f}% more than the least cost in the four-week model", f"costs {more[1]:.2f}% more in the two-week model")
low = {s: min(within[s, 1][0], ranges[s, 1][2]) for s in names[:3]}
high = {s: max(within[s, -1][0], ranges[s, -1][2]) for s in names[:3]}
P.says(f"gas has {low['gas']:.0f} to {high['gas']:.0f} GW, wind {low['wind']:.0f} to {high['wind']:.0f} GW and solar {low['solar']:.0f} to {high['solar']:.0f} GW")
assert f"{more[0]:.2f}% more: two in four" in printed.getvalue() and f"{more[1]:.2f}% more: four in two" in printed.getvalue(), printed.getvalue()

# ---- exercise: a slack for uncertain costs
P.answers("p-slack", [100 * 2 * 0.025 / 0.975])
P.says(r"$0.05 / 0.975 = 5.13\%$", "wind costs at most \\$41 and gas at least \\$58.50", "saves at least \\$17.50")
near(40 * 1.025, 41)
near(60 * 0.975, 58.5)
near(58.5 - 41, 17.5)
for _ in range(300):                                           # wrong costs on random programs: the optimum stays within the slack
    delta, A6, cc = rng.uniform(0, 0.4), rng.uniform(0, 1, (4, 6)), rng.uniform(1, 5, 6)
    rhs = A6 @ rng.uniform(0, 2, 6)
    solve = lambda v: linprog(v, A_ub=-A6, b_ub=-rhs, bounds=[(0, None)] * 6, method="highs")
    wrong, right = solve(cc * rng.uniform(1 - delta, 1 + delta, 6)), solve(cc)
    assert cc @ wrong.x <= right.fun * (1 + 2 * delta / (1 - delta)) + 1e-7
for _ in range(300):                                           # the plan (39, 60, 1) is optimal for none of these costs
    v = np.array(COST) * rng.uniform(0.975, 1.025, 3)
    assert v @ [39, 60, 1] > least(v, MOST, 100).fun + 17.4
P.done()
