"""Numbers of session 20: each is computed here from the statement of the problem, then looked for on the page."""
import contextlib
import io
import re
from fractions import Fraction as Fr
from itertools import product
from math import comb

import numpy as np
from meridia import lp, mini
from page_numbers import Page, near

P = Page("large-scale-optimization/20-risk")


def quantile(cost, prob, a):
    """the smallest number that the cost does not exceed with probability at least a (exact fractions)"""
    return min(v for v in cost if sum(p for c, p in zip(cost, prob) if c <= v) >= a)


def tail(cost, prob, a):
    """mean of the most costly part of probability 1 - a: fill the tail from the top"""
    left, total = 1 - a, 0
    for c, p in sorted(zip(cost, prob), reverse=True):
        take = min(p, left)
        total, left = total + take * c, left - take
    return total / (1 - a)


def F(eta, cost, prob, a):
    return eta + sum(p * max(0, c - eta) for c, p in zip(cost, prob)) / (1 - a)


def linear_program(cost, prob, a):
    """the tail mean from the solver, and the range of optimal eta"""
    S, c, p = len(cost), np.array(cost, float), np.array(prob, float)
    obj, rows, low = np.r_[1, p / (1 - float(a))], np.c_[np.ones(S), np.eye(S)], np.r_[-np.inf, np.zeros(S)]
    r = lp(obj, rows, c, lb=low)
    cut = np.vstack([rows, -obj]), np.r_[c, -r.cost - 1e-7]
    ends = [s * lp(s * np.r_[1, np.zeros(S)], *cut, lb=low).cost for s in (1, -1)]
    return r.cost, ends


def worst(cost, prob, a):
    """the largest expected cost over the reweightings of the scenarios"""
    p = np.array(prob, float) / (1 - float(a))
    r = lp(-np.array(cost, float), np.ones((1, len(p))), [1], p, equal=[0])
    return -r.cost, r.x


# the vote: plans A and B
B, chance = [1600, 3600], [Fr(4, 5), Fr(1, 5)]
mean = lambda c, p: sum(x * y for x, y in zip(c, p))
near(mean(B, chance), 2000)
P.says("= 2{,}000$ dollars, below 2,400", f"$\\mathrm{{VaR}}_{{0.8}} = {quantile(B, chance, Fr(4, 5)):,}$ and $\\mathrm{{CVaR}}_{{0.8}} = {int(tail(B, chance, Fr(4, 5))):,}$")

# five years
five, fifth = [100, 120, 150, 200, 400], [Fr(1, 5)] * 5
near(mean(five, fifth), 194)
P.says("The mean is 194")
for a, v, t in ((Fr(6, 10), 150, 300), (Fr(1, 2), 150, 270), (Fr(7, 10), 200, Fr(1000, 3)), (Fr(4, 5), 200, 400)):
    near(quantile(five, fifth, a), v)
    near(tail(five, fifth, a), t)
    near(min(F(e, five, fifth, a) for e in five), t)
    cost, (lo, hi) = linear_program(five, fifth, a)
    near(cost, t, 1e-6)
    near(lo, v, 1e-4)                                   # the value-at-risk is the smallest minimizer
    near(worst(five, fifth, a)[0], t, 1e-6)
    if a == Fr(6, 10):
        near(hi, 200, 1e-4)
        P.says("At 60% every $\\eta$ from 150 to 200 is a minimizer")
    if a == Fr(1, 2):
        near(hi, 150, 1e-4)
P.says("/0.4 = 300$", "/0.5 = 270$", "above 150 is 300, and the mean of the years at 150 or above is 250")
near((150 + 200 + 400) / 3, 250)
for a, name in ((Fr(6, 10), "level 60%"), (Fr(1, 2), "level 50%")):
    P.says("| " + name + " | " + " | ".join(f"{float(F(e, five, fifth, a)):.0f}" for e in (120, 150, 175, 200, 250, 400)) + " |")
near(tail(five, fifth, 0), 194)
near(tail(five, fifth, Fr(4, 5) - Fr(1, 100)), 400, 10)
assert tail(five, fifth, Fr(79, 100)) < 400 == tail(five, fifth, Fr(9, 10))
P.says("For the five years this holds from 80% on")

# one or two suppliers, each out with probability 0.15
q = Fr(15, 100)


def basket(t):
    out = list(product((0, 1), repeat=2))
    return [100 * (t * a + (1 - t) * b) for a, b in out], [(q if a else 1 - q) * (q if b else 1 - q) for a, b in out]


for t, v, c in ((Fr(0), 0, 75), (Fr(1), 0, 75), (Fr(1, 2), 50, Fr(445, 8))):
    near(quantile(*basket(t), Fr(4, 5)), v)
    near(tail(*basket(t), Fr(4, 5)), c)
    near(mean(*basket(t)), 15)
grid = [Fr(k, 40) for k in range(41)]
assert min(tail(*basket(t), Fr(4, 5)) for t in grid) == Fr(445, 8)
assert all(quantile(*basket(t), Fr(4, 5)) == 100 * min(t, 1 - t) for t in grid)       # the straight lines of the figure
assert all(tail(*basket(t), Fr(4, 5)) == 75 - Fr(155, 4) * min(t, 1 - t) for t in grid)
P.says("$0.85^2 = 0.7225$", "$1 - 0.15^2 = 0.9775$", "/0.2 = 75$", "/0.2 = 55.6$", "the mean loss is 15 for every $t$")
near(0.85 ** 2, 0.7225)
near(1 - 0.15 ** 2, 0.9775)


# every plan between A and B
def plan(x):
    return [20 * x + 50 * max(0, d - x) for d in (80, 120)]


near(plan(80)[0], 1600), near(plan(80)[1], 3600), near(plan(120)[0], 2400), near(plan(120)[1], 2400)
for x in range(80, 121, 5):
    near(mean(plan(x), chance), 1200 + 10 * x)
    near(tail(plan(x), chance, Fr(4, 5)), 6000 - 30 * x)
    near(tail(plan(x), chance, Fr(3, 5)), 3000 - 5 * x)
    near(tail(plan(x), chance, Fr(2, 5)), 2000 + Fr(10, 3) * x)


def best(beta, a):
    J = {x: (1 - beta) * mean(plan(x), chance) + beta * tail(plan(x), chance, a) for x in range(40, 181)}
    low = min(J.values())
    return [x for x in J if J[x] == low], low


assert best(Fr(24, 100), Fr(4, 5))[0] == [80] and best(Fr(26, 100), Fr(4, 5))[0] == [120]
xs, low = best(Fr(1, 4), Fr(4, 5))
assert xs == list(range(80, 121)) and low == 2400
P.says("$\\mathrm{CVaR}_{0.8} = 6{,}000 - 30x$", "= 1{,}200 + 10x$", "= 10 - 40\\beta$", "At $\\beta = 0.25$ all plans from 80 to 120 MW have a weighted cost of \\$2,400")
P.says("premium for 40 MW is \\$800 a year, and the insurance pays \\$2,000 in the bad year, \\$400 on average")
near(40 * 20, 800), near(40 * 50, 2000), near(0.2 * 2000, 400)
for x in (80, 100, 120):                                  # the table behind the lab
    m, t = mean(plan(x), chance), tail(plan(x), chance, Fr(4, 5))
    P.says(f"<td>{x} MW</td><td>${int(m):,}</td><td>${int(t):,}</td>" + "".join(f"<td>${float((1 - b) * m + b * t):,.0f}</td>" for b in (Fr(1, 10), Fr(1, 4), Fr(1, 2))))


# districts that share a budget
def pooled(n):
    p = [comb(n, j) * Fr(1, 5) ** j * Fr(4, 5) ** (n - j) for j in range(n + 1)]
    return float(tail([1600 + Fr(2000 * j, n) for j in range(n + 1)], p, Fr(4, 5)))


P.says("".join(f"<td>${pooled(n):,.0f}</td>" for n in (1, 2, 9, 25, 100)))
first = min(n for n in range(1, 40) if pooled(n) < 2400)
assert all(pooled(n) < 2400 for n in range(first, 60))
P.says(f"With {first} or more districts", f"is {pooled(8):,.0f} for eight districts and {pooled(9):,.0f} for nine. For 100 it is {pooled(100):,.0f}")
P.says("\\$400 a year more in the mean for \\$1,200 less in the tail")
P.says("Tail mean of the budget for 80 MW, per district", f"costs the budget \\$2,000 per district on average, and \\${pooled(100):,.0f} per district over the worst 20% of the budget's years")
# with the weight one an ordinary year of plan B may cost anything up to the bad year: the tail mean stays, the mean that is reported does not
near(tail([3600, 3600], chance, Fr(4, 5)), tail(B, chance, Fr(4, 5)))
assert mean([3600, 3600], chance) > mean(B, chance)
P.says("With $\\beta = 1$ the program does not ask for cheap operation in the other scenarios, so the mean that it reports can be too high")

# exercises
P.answers("p-tail", [quantile(five, fifth, Fr(7, 10)), float(tail(five, fifth, Fr(7, 10))), 80])
near(F(150, five, fifth, Fr(7, 10)), 350)
near(F(200, five, fifth, Fr(7, 10)), Fr(1000, 3))
P.says("/0.3 = 350$", "/0.3 = 333.33$")
assert best(Fr(66, 100), Fr(3, 5))[0] == [80] and best(Fr(67, 100), Fr(3, 5))[0] == [120] and len(best(Fr(2, 3), Fr(3, 5))[0]) == 41
assert all(best(Fr(b, 20), Fr(2, 5))[0] == [80] for b in range(21))
P.answers("p-level", [float(tail(plan(80), chance, Fr(3, 5))), 2 / 3])
P.says("= 3{,}000 - 5x$", "= 10 - 15\\beta$", "= 2{,}000 + \\tfrac{10}{3}x$")


def limited(limit):
    """least mean under a limit on the tail mean, as the linear program of part (a): x, two shortfalls, eta, two s"""
    c = np.array([20, 0.8 * 50, 0.2 * 50, 0, 0, 0])
    A = np.array([[1, 1, 0, 0, 0, 0], [1, 0, 1, 0, 0, 0], [-20, -50, 0, 1, 1, 0], [-20, 0, -50, 1, 0, 1], [0, 0, 0, -1, -4, -1]], float)
    return lp(c, A, [80, 120, 0, 0, -limit], lb=[0, 0, 0, -np.inf, 0, 0])


r = limited(3000)
P.answers("p-limit", [r.x[0], r.cost, r.dual[4]])
near(r.cost - limited(3001).cost, 1 / 3, 1e-6)
near((1 / 3) / (1 + 1 / 3), 0.25)
P.answers("p-pool", [pooled(2), first])
# the program in the solution, taken from the page and run after the first cell
blocks = {k: re.search(r"#%s.*?```\{\.python\}\n(.*?)```" % k, P.raw, re.S).group(1) for k in ("cell-tail", "p-pool", "cell-weight", "cell-meridia")}
space, out = {}, io.StringIO()
with contextlib.redirect_stdout(out):
    exec(blocks["cell-tail"], space)
    exec(blocks["p-pool"], space)
got = [tuple(map(int, line.split())) for line in out.getvalue().splitlines()[-6:]]
assert got == [(n, round(pooled(n))) for n in (1, 2, 8, 9, 25, 100)], got
P.says("\\$1,600 with probability 0.64, \\$2,600 with 0.32 and \\$3,600 with 0.04")
near(0.8 ** 2, 0.64), near(2 * 0.8 * 0.2, 0.32), near(0.2 ** 2, 0.04)
value, weights = worst(five, fifth, Fr(1, 2))
near(value, 270, 1e-6)
P.answers("p-dual", [weights[2]])
P.says("$160 + 80 + 30 = 270$")
near(0.4 * 400 + 0.4 * 200 + 0.2 * 150, 270)
# the four properties on random costs, and the value-at-risk without the fourth
rng = np.random.default_rng(1)
for _ in range(200):
    p, a = rng.dirichlet(np.ones(6)), rng.uniform(0, 0.95)
    L, M = rng.uniform(0, 100, 6), rng.uniform(0, 100, 6)
    assert tail(L + M, p, a) <= tail(L, p, a) + tail(M, p, a) + 1e-9 and tail(L, p, a) <= tail(np.maximum(L, M), p, a) + 1e-9
    near(tail(3 * L + 7, p, a), 3 * tail(L, p, a) + 7, 1e-8)
    assert tail(L, p, a) >= p @ L - 1e-9
    near(worst(L, p, a)[0], tail(L, p, a), 1e-6)

# Meridia: the notes under the last two cells, from the printed output and the drawn scenarios
m = mini(regions=3, weeks=2, scenarios=24, step=6)
out = P.raw[P.raw.index("#cell-meridia"):P.raw.index("Before you leave {#close}")]
import re
new_years = [[int(v.replace(",", "")) for v in t] for t in re.findall(r"tail mean ([\d,]+) in the sample, ([\d,]+) in new years, mean ([\d,]+) M\$", out)]
(s0, n0, m0), (s1, n1, m1), (s2, n2, m2) = new_years
P.says(f"the tail mean of the sample falls by {s1 - s2}, but in new years by only {n1 - n2}, while the mean rises by {m2 - m1}")
with contextlib.redirect_stdout(io.StringIO()):
    exec(blocks["cell-weight"], space)
    exec(blocks["cell-meridia"], space)
load, gas = np.array([s[:2] for s in m.scenarios]).T
top = np.argsort(space["plans"][0][1])[-5:]                # the plan without a weight: its five costliest years
P.says(f"Under the plan without a weight, the five costliest years have a mean gas price of \\${gas[top].mean():.0f}/MWh, against \\${gas.mean():.0f} in all 24, and a load {100 * (load[top].mean() / load.mean() - 1):.0f}% above the mean")
P.done()
