"""Numbers of session 18: each is computed here from the statement of the problem and by a second method where there is one, then looked for on the page.
With --all the script repeats the runs on Meridia for eight draws of ten years (about four minutes); without it, for the draw of the class."""
import contextlib
import io
import re
import sys
from fractions import Fraction as Fr

import numpy as np
import scipy.sparse as sp
from meridia import lp, mini, whole
from page_numbers import Page, near

P = Page("large-scale-optimization/18-scenario-decomposition")
usd = lambda v, d=0: f"${float(v):,.{d}f}"
num = lambda v: ("−" if v < 0 else "") + f"{abs(float(v)):,.4f}".rstrip("0").rstrip(".")
D, HALF, TOP = (80, 120), (Fr(1, 2), Fr(1, 2)), 200


# ---------------------------------------------------------------- one scenario: capacity F, a shortfall costs V per MW and S per start
def own(x, d, F=20, V=50, S=0):
    return F * x + ((S + V * (d - x)) if x < d else 0)


def expected(x, p=HALF, **cost):
    return sum(q * own(x, d, **cost) for q, d in zip(p, D))


def answer(d, w=0, rho=0, mean=0, lo=0, hi=TOP, **cost):
    """all plans with the least own cost plus multiplier plus penalty, and that least value; exact, from the kinks and the stationary points"""
    F, V = cost.get("F", 20), cost.get("V", 50)
    goal = lambda x: own(x, d, **cost) + w * x + Fr(rho) / 2 * (x - mean) ** 2
    points = {Fr(v) for v in (lo, d, hi) if lo <= v <= hi}
    if rho:
        points |= {v for v in (mean - Fr(F + w) / rho, mean - Fr(F - V + w) / rho) if lo <= v <= hi}
    least = min(map(goal, points))
    return sorted(v for v in points if goal(v) == least), least


def alone(w, p=HALF, **cost):
    """L(w): every scenario answers its multiplier alone"""
    return sum(q * answer(d, u, **cost)[1] for q, d, u in zip(p, D, w))


def hedging(rho, rounds, p=HALF, weights=None, **cost):
    """rows: iteration, plans, average, multipliers, bound, expected cost of the average; rho: one number, or one for each scenario"""
    rho = [Fr(r) for r in (rho if hasattr(rho, "__len__") else (rho, rho))]
    weights, w, rows, x = weights or p, [Fr(0), Fr(0)], [], [answer(d, **cost)[0][0] for d in D]
    for k in range(rounds + 1):
        mean = sum(a * v for a, v in zip(weights, x))
        w = [u + r * (v - mean) for u, r, v in zip(w, rho, x)]
        rows.append((k, x, mean, w, alone(w, p, **cost), expected(mean, p, **cost)))
        x = [min(answer(d, u, r, mean, **cost)[0], key=lambda v: abs(v - mean)) for d, u, r in zip(D, w, rho)]
    return rows


grid = np.arange(0, TOP + 0.001, 0.05)                                   # a second method for the answers: a fine grid
for case in ({}, dict(F=5, V=10, S=400), dict(F=8, V=10, S=400)):
    for d, w, rho, mean in ((80, -40, 2, 100), (120, 40, 2, 100), (120, 25, 2, 105), (120, 80, 4, 100), (80, -5, 1, 97), (120, 0, 0, 0), (80, -30, 0, 0)):
        plans, least = answer(d, w, rho, mean, **case)
        F, V, S = case.get("F", 20), case.get("V", 50), case.get("S", 0)
        values = F * grid + np.where(grid < d - 1e-9, S + V * (d - grid), 0) + w * grid + rho / 2 * (grid - mean) ** 2
        assert float(least) <= values.min() + 1e-9 and values.min() - float(least) < 0.01, (case, d, w)

# ---------------------------------------------------------------- the vote, and both scenarios as one linear program
for x, v in ((80, 2600), (100, 2500), (120, 2400)):
    assert expected(x) == v
    P.says(f"{usd(v)} at {x} MW")
A = np.array([[1, 1, 0], [1, 0, 1.0]])
s = lp([20, 25, 25], A, D, [200, np.inf, np.inf])
near(s.cost, 2400), near(s.x[0], 120)
assert [answer(d)[0] for d in D] == [[80], [120]] and alone((0, 0)) == 2000
P.says("The two scenarios then cost \\$1,600 and \\$2,400, on average \\$2,000. The remaining \\$400 to the optimum is")
assert 50 * Fr(1, 2) == 25 and [own(80, 80), own(120, 120)] == [1600, 2400]

# ---------------------------------------------------------------- the L-shaped method, with one cut a round and with one for each scenario


def l_shaped(single):
    """trial plans, bounds, costs and cuts, with the master as a linear program"""
    n = 1 if single else 2
    rows, rhs, log = np.zeros((0, 1 + n)), [], []
    while True:
        m = lp(np.r_[20, np.ones(n)], rows, rhs, np.r_[200, np.full(n, np.inf)])
        x, pi = m.x[0], [25 if m.x[0] < d - 1e-6 else 0 for d in D]        # half of 50, or nothing at the kink and above
        cost = 20 * x + sum(u * (d - x) for u, d in zip(pi, D))
        cuts = [(sum(u * d for u, d in zip(pi, D)), sum(pi))] if single else [(u * d, u) for u, d in zip(pi, D)]
        log.append((round(x, 6), round(m.cost, 6), round(cost, 6), cuts))
        if cost - m.cost < 1e-6:
            return log
        rows = np.vstack([rows, [np.r_[slope, np.eye(n)[i]] for i, (_, slope) in enumerate(cuts)]])
        rhs = np.r_[rhs, [height for height, _ in cuts]]


log = l_shaped(True)
assert [r[:3] for r in log] == [(0, 0, 5000), (100, 2000, 2500), (120, 2400, 2400)] and [r[3][0] for r in log[:2]] == [(5000, 50), (3000, 25)]
assert [r[0] for r in l_shaped(False)] == [0, 120]
P.says("The cost is \\$5,000.", "= 5{,}000 - 50x$", "The master value of \\$2,000 is the lower bound, and the plan costs \\$2,500.", "= 3{,}000 - 25x$", "The master value and the cost are both \\$2,400", "the second trial plan is already 120 MW")

# ---------------------------------------------------------------- progressive hedging with a penalty of 2
two = hedging(2, 12)
for k in (0, 1, 2, 8, 9, 10):
    _, x, mean, w, low, cost = two[k]
    P.says(f"| {k} | {num(x[0])} | {num(x[1])} | {num(mean)} | {num(w[0])}, {num(w[1])} | {num(cost)} |")
assert [float(r[4]) for r in two[:11]] == [1000] + [2200] * 8 + [2300, 2400] and max(r[4] for r in two) == 2400
assert all(b[2] - a[2] == Fr(5, 2) for a, b in zip(two[2:8], two[3:9])) and all(sum(r[3]) == 0 for r in two)
assert all(expected(x) == 3000 - 5 * x for x in range(80, 121)) and [r[5] for r in two].index(2400) == 8
P.says("$(25 - 20)/\\rho = 2.5$ MW", "its expected cost is $3{,}000 - 5\\bar x$ dollars")
for d, w, mean in ((80, -40, 100), (80, -25, 102.5), (120, 40, 100), (120, 25, 102.5)):      # the rules on the two role cards
    rule = max(80, mean - (20 + w) / 2) if d == 80 else min(120, mean + (30 - w) / 2)
    near(rule, float(answer(d, w, 2, Fr(mean))[0][0]))

# the bound of iteration 1, scenario by scenario
assert [answer(d, w) for d, w in zip(D, (-25, 25))] == [([200], -1000), ([120], 5400)] and two[1][4] == 2200
P.says("$4{,}000 - 5{,}000 = -1{,}000$ dollars", "$2{,}400 + 3{,}000 = 5{,}400$ dollars", "\\tfrac12 \\cdot (-1{,}000) + \\tfrac12 \\cdot 5{,}400 = 2{,}200$ dollars", f"at most {usd(two[1][5] - two[1][4], 2)} more")
inside = [answer(d, w, 2, 100)[1] for d, w in zip(D, (-40, 40))]             # with the penalty left in
assert inside == [-2100, 6975] and sum(inside) / 2 > 2400
P.says("$-2{,}100$ and $6{,}975$ dollars", usd(sum(inside) / 2, 2))
best = max((alone((-Fr(i, 10), Fr(i, 10))), Fr(i, 10)) for i in range(0, 600))
assert best == (2400, 20)
for w, v in ((0, 2000), (20, 2400), (30, 2000), (40, 1000), (Fr(45, 2), 2300), (25, 2200)):   # the second drawing of the bounds
    assert alone((-w, w)) == v
frame = lambda v: 218 - (v - 900) / 1900 * 184                             # the dots of Figure 18.2, in the units of the drawing
for x, v in [(50 + (a - 70) / 70 * 262, expected(a)) for a in (100, 120)] + [(50 + w / 44 * 262, alone((-Fr(w), Fr(w)))) for w in (40, 25, 22.5, 20)]:
    P.says(f'cx="{x:.1f}" cy="{frame(float(v)):.1f}"')

# ---------------------------------------------------------------- a peaker that must start: the mixed-integer second stage, its fixed and its relaxed form
gas = dict(F=5, V=10, S=400)


def operate(x, d, size=200.0, start="integer"):
    """min 400 u + 10 g, g >= d - x, g <= size u; start: integer, relaxed, or fixed at the optimum of the integer program; the cost and the price of the demand"""
    s = lp([400, 10], [[0, 1], [size, -1]], [d - x, 0], [1, np.inf], integer=[start != "relaxed", False])
    if start != "fixed":
        return s.cost, None
    u = round(s.x[0])
    f = lp([10], [[1], [-1]], [d - x, -size * u])
    return 400 * u + f.cost, f.dual[0]


for x in (0, 40, 80, 100, 119, 120, 140, 200):
    near(sum(operate(x, d)[0] for d in D) / 2 + 5 * x, float(expected(x, **gas)))
assert [float(expected(x, **gas)) for x in (0, 80, 120, 140, 200)] == [1400, 800, 600, 700, 1000]
assert min((expected(Fr(i, 10), **gas), Fr(i, 10)) for i in range(2001)) == (600, 120)
fixed = [operate(0, d, start="fixed") for d in D]
assert [round(v) for v, _ in fixed] == [1200, 1600] and [round(u, 9) for _, u in fixed] == [10, 10]
height = sum(v for v, _ in fixed) / 2
m = lp([5, 1], [[10, 1]], [height], [200, np.inf])
near(height, 1400), near(m.x[0], 140), near(m.cost, 700)
P.says("The peaker costs \\$1,200 or \\$1,600, on average \\$1,400.", "$\\theta \\ge 1{,}400 - 10x$", "finds 140 MW with a value of \\$700", "120 MW costs \\$600", "the cut claims at least \\$200", "The master assigns \\$800 to this plan and has the value \\$700, above $v^\\star = 600$")
assert 1400 - 10 * 120 == 200 and 5 * 120 + 200 == 800
near(operate(0, 80, start="relaxed")[0], 960)
P.says("it makes the fraction $80/200$ of a start and costs $160 + 800 = 960$ dollars. The true cost is \\$1,200.")
place = lambda x, v: f'cx="{50 + x / 200 * 340:.1f}" cy="{214 - (v - 400) / 1100 * 204:.1f}"'   # Figure 18.3
P.says(place(120, 600), place(140, 700), place(80, 800))

four = hedging(4, 12, **gas)
for k in (0, 1, 2):
    _, x, mean, w, low, cost = four[k]
    P.says(f"| {k} | {num(x[0])}, {num(x[1])} | {num(w[0])}, {num(w[1])} | {num(cost)} | {num(low)} |")
assert all(r[1] == [100, 100] and r[5] == 800 and r[4] == 600 for r in four[2:])
alike = lambda x: own(x, 120, **gas) + 5 * x                               # what scenario 120 minimizes besides the penalty
assert alike(100) == 1600 and alike(120) == 1200 and Fr(4, 2) * 20 ** 2 == 800 and answer(120, 5, 4, 100, **gas) == ([100], 1600)
P.says("$500 + 400 + 200 + 500 = 1{,}600$ dollars", "$600 + 600 = 1{,}200$ dollars", "adds $\\tfrac42 \\cdot 20^2 = 800$ dollars, which makes \\$2,000 in all", "Only the bound shows that this may be \\$200 too much")

# error analysis, ledger, summary
P.says("multipliers of −40 and 40 and a lower bound of \\$1,000", "reaches 120 MW in iteration 8, and its lower bound reaches \\$2,400 in iteration 10", "1,000 at the start, 2,200 after one iteration, 2,400 after ten", "the cost of the average plan, if it is feasible, 2,500 at the start and 2,400 after eight iterations")
assert [r[2] for r in two].index(120) == 8 and [r[4] for r in two].index(2400) == 10

# ---------------------------------------------------------------- exercises
one = hedging(1, 5)
P.answers("p-rho-one", [float(one[1][2]), float(one[1][4]), float(one[2][5] - max(r[4] for r in one[:3]))])
for k, x, mean, w, low, cost in one[:3]:
    P.says(f"| {k} | {num(x[0])}, {num(x[1])} | {num(mean)} | {num(w[0])}, {num(w[1])} | {num(cost)} | {num(low)} |")
assert [r[2] for r in one].index(120) == 4 and answer(80, -20)[1] == 0 and answer(120, 20)[1] == 4800 and one[0][4] == 2400
P.says("the gap is \\$50 or 2.0%"), near(100 * 50 / 2450, 2.04, 0.01)

odds = (Fr(7, 10), Fr(3, 10))
right, wrong = hedging(2, 40, p=odds), hedging(2, 10, p=odds, weights=HALF)
P.answers("p-unweighted", [float(right[0][2]), float(right[0][4]), float(min(expected(Fr(i, 10), odds) for i in range(2001)))])
assert right[0][3] == [-24, 56] and sum(q * u for q, u in zip(odds, right[0][3])) == 0 and [answer(d, u)[1] for d, u in zip(D, (-24, 56))] == [-800, 6000] and alone((0, 0), odds) == 1840
P.says("= 1{,}240$ dollars", "= 1{,}840$ dollars", "\\$2,200, \\$2,260 and \\$2,400", "$0.7 \\cdot (-40) + 0.3 \\cdot 40 = -16$", "from \\$2,300 to \\$2,400")
assert [expected(x, odds) for x in (80, 92, 120)] == [2200, 2260, 2400] and wrong[0][5] == 2300 and wrong[8][5] == 2400 and all(b[5] > a[5] for a, b in zip(wrong[:8], wrong[1:9])) and wrong[8][1:3] == ([120, 120], 120)
assert [r[1:4] for r in wrong] == [r[1:4] for r in two[:11]]                # the faulty program solves the problem with equal chances
near(float(right[-1][2]), 80, 1e-3), near(float(max(r[4] for r in right)), 2200, 1e-2)
s = lp([20, 35, 15], A, D, [200, np.inf, np.inf])
near(s.cost, 2200), near(s.x[0], 80)

plain, fair = hedging((1, 3), 40), hedging((1, 3), 40, weights=(Fr(1, 4), Fr(3, 4)))
P.answers("p-own-penalty", [float(plain[0][4]), float(fair[0][2]), float(fair[0][4])])
assert plain[0][3] == [-20, 60] and sum(plain[0][3]) / 2 == 20 and answer(80, -20)[1] == 0 and answer(120, 60)[1] == 6000
assert fair[0][3] == [-30, 30] and [answer(d, u)[1] for d, u in zip(D, (-30, 30))] == [-2000, 6000] and all(sum(r[3]) == 0 for r in fair) and max(r[4] for r in fair) <= 2400
near(float(fair[-1][2]), 120, 0.01), near(float(max(r[4] for r in fair)), 2400, 0.1)
P.says("$\\bar x^0 = (0.5 \\cdot 80 + 1.5 \\cdot 120)/2 = 110$ MW")

eight = dict(F=8, V=10, S=400)
tenths = [Fr(i, 10) for i in range(2001)]
assert min((expected(x, **eight), x) for x in tenths) == (960, 120) and expected(80, **eight) == 1040
relaxed = lp([8, 200, 200, 5, 5], [[1, 0, 0, 1, 0], [1, 0, 0, 0, 1], [0, 200, 0, -1, 0], [0, 0, 200, 0, -1]], [80, 120, 0, 0], [200, 1, 1, np.inf, np.inf])
near(relaxed.x[0], 80, 1e-6)
curve = lambda w: alone((-w, w), **eight)
top = max((curve(Fr(i, 60)), Fr(i, 60)) for i in range(60 * 20))
below = Fr(120) - Fr(1, 10 ** 9)                                            # the plans below 120 MW
left = sum(answer(d, u, hi=below, **eight)[1] for d, u in zip(D, (-2, 2))) / 2
P.answers("p-gap", [relaxed.cost, float(top[0]), float(left)])
assert top[1] == Fr(16, 3) and all(curve(Fr(i, 12)) == (800 + 20 * Fr(i, 12) if i <= 64 else 1120 - 40 * Fr(i, 12)) for i in range(97)) and curve(9) < 1120 - 40 * 9
assert [round(float(answer(d, u, hi=below, **eight)[1]), 3) for d, u in zip(D, (-2, 2))] == [480, 1600] and min(expected(x, **eight) for x in tenths if x < 120) == 1040
P.says("$640 + \\tfrac12 \\cdot 12 \\cdot 40 = 880$ dollars", f"{usd(960 - top[0], 2)} or {float((960 - top[0]) / 960):.1%} below"), near(operate(0, 120, start="relaxed")[0] / 120, 12)

# ---------------------------------------------------------------- Meridia: the cells of the page, the plans by the whole model with a fixed plan, the solution code
cells = re.findall(r"::: \{\.cx-py(?: \.cx-home)? #cell-(\w+)[^\n]*\n```\{\.python\}\n(.*?)```", P.raw, re.S)
assert [name for name, _ in cells] == ["answer", "hedge", "rho", "shaped"]
space, out = {}, {}
for name, code in cells:
    with contextlib.redirect_stdout(io.StringIO()) as text:
        exec(code, space)
    out[name] = text.getvalue()
    if name == "hedge":
        logged = space["log"]
hedge, l_rounds = space["hedge"], space["l_shaped"]


def study(seed, years=10):
    """extra cost and lower investment of the average plan, from the whole model with fixed capacities; the share of the load it leaves unserved"""
    m = mini(regions=2, weeks=1, step=6, scenarios=years, seed=seed)
    c, A, h, ub = whole(m)
    n, best = len(m.cx), lp(c, A, h, ub)
    plan = np.zeros(n)
    for b in m.blocks:                                                      # each year alone, with the whole model of one year
        plan += b.prob * lp(np.r_[b.prob * m.cx, b.q], sp.hstack([b.T, b.W]), b.h, np.r_[m.ux, np.full(len(b.q), np.inf)]).x[:n]
    lb = np.zeros(len(c))
    lb[:n] = plan
    average = lp(c, A, h, np.r_[plan, ub[n:]], lb)
    short = np.array(["unserved" in v for v in m.col_names] * m.periods)
    unserved = lambda x: [x[n + k * len(short):n + (k + 1) * len(short)][short].sum() for k in range(years)]
    return m, average.cost / best.cost - 1, 1 - m.cx @ plan / (m.cx @ best.x[:n]), unserved(average.x), unserved(best.x), m.scenarios


m, extra, less, missing, none, drawn = study(1)
near(logged[0][2] / lp(*whole(m)).cost - 1, extra, 1e-3)
P.says(f"costs {extra:.0%} more than the optimum. It saves {less:.0%} of the investment", f"For ten random years of Meridia it costs {extra:.0%} more than the optimum in the draw used in class")
levels = [s[0] for s in drawn]
hit = [k for k, v in enumerate(missing) if v > 1e-6]
assert max(none) < 1e-6 and hit and min(levels[k] for k in hit) > max(v for k, v in enumerate(levels) if k not in hit) - 0.2 and max(levels) == max(levels[k] for k in hit), (levels, hit)
forty = [extra] + [study(seed)[1] for seed in range(2, 41)]
P.says(f"In forty draws it cost {min(forty):.0%} to {max(forty):.0%} more, and in half of them {np.percentile(forty, 25):.0%} to {np.percentile(forty, 75):.0%}", f"and {min(forty):.0%} to {max(forty):.0%} more in forty draws")
draws = range(1, 9) if "--all" in sys.argv else (1,)
for seed in draws:
    m, extra, *_ = study(seed)
    rounds = [len(hedge(m.blocks, m.cx, m.ux, r * m.cx)) - 1 for r in (1, 0.3)]
    cuts = [l_rounds(m, single) for single in (True, False)]
    assert 0.365 <= extra <= 0.865 and 7 <= rounds[0] <= 35 and rounds[1] >= rounds[0] and 31 <= cuts[0] <= 38 and 14 <= cuts[1] <= 19, (seed, extra, rounds, cuts)
P.says("needed 7 to 35 iterations", "at least as many in every draw", "needed 31 to 38 rounds with one cut and 14 to 19 with a cut for every year", "the gap falls to 10% in two iterations")
wide = hedge(space["m"].blocks, space["m"].cx, space["m"].ux, 10 * space["m"].cx)
near(100 * (1 - wide[2][3] / wide[2][4]), 10, 0.5)

solution = re.search(r"\{#p-bundles\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
with contextlib.redirect_stdout(io.StringIO()) as text:
    exec(solution, space)
lines = text.getvalue().splitlines()
assert [re.findall(r"[\d.]+%|\d+(?= iter)", v) for v in lines] == [["92.3%", "86%", "7"], ["96.1%", "20%", "7"], ["99.8%", "0%", "0"]], lines
P.answers("p-bundles", [float(lines[1].split("%")[0]), float(re.search(r"extra (\d+)%", lines[1]).group(1))])
P.says("from 92.3% for single years to 96.1% for pairs and 99.8% for groups of five", "costs 86%, 20% and 0% more", "Single years and pairs need 7 iterations")
P.done()
