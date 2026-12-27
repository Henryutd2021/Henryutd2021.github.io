"""Numbers of session 21: each is computed here from the statement of the problem, then looked for on the page.
Plans are found by naming every case of the adversary as a row of its own (no dual), the counterpart is a second method."""
from fractions import Fraction as Fr
from itertools import combinations, product
from math import ceil, comb, exp, floor, hypot, log, sqrt

import numpy as np
from course_tools import load
from meridia import lp
from page_numbers import Page, near

P = Page("large-scale-optimization/21-robust-counterparts")
price, share = np.array([10., 12, 15]), np.array([.5, .3, .1])


def corners(n, G):
    """extreme points of {0 <= t <= 1, sum t <= G}: at most floor(G) ones, and one more coordinate at the fraction"""
    f, out = G - floor(G), []
    for k in range(floor(G) + 1):
        for S in combinations(range(n), k):
            t = np.zeros(n); t[list(S)] = 1; out.append(t)
            if k == floor(G) and f > 0:
                out += [t + f * np.eye(n)[j] for j in range(n) if j not in S]
    return out


def plan(c, d, G, need=100., cap=60.):
    """cheapest plan with one row for every corner, its cost, and whether the plan is the only optimal one"""
    n = len(c); A = np.array([1 - d * t for t in corners(n, G)]); b = np.full(len(A), need); ub = np.full(n, cap)
    r = lp(c, A, b, ub); B, h = np.vstack([A, -c]), np.r_[b, -r.cost - 1e-7]
    width = max(-lp(-e, B, h, ub).cost - lp(e, B, h, ub).cost for e in np.eye(n))
    return r.x, r.cost, width < 1e-4


def counterpart(c, d, G, need=100., cap=60.):
    n = len(c)
    r = lp(np.r_[c, np.zeros(n + 1)], np.vstack([np.r_[np.ones(n), -G, -np.ones(n)], np.c_[-np.diag(d), np.ones(n), np.eye(n)]]),
           np.r_[need, np.zeros(n)], ub=np.r_[np.full(n, cap), np.full(n + 1, np.inf)])
    return r.x[:n], r.cost


loss = lambda x, d, G: max((d * x) @ t for t in corners(len(x), G))      # what the adversary takes, by trying all corners

# the vote: 36, 60 and 22 MW
x = np.array([36., 60, 22]); l = share * x
near(l[0], 18); near(l[1], 18); near(l[2], 2.2); near(x.sum() - l.max(), 100)
P.says(f"orders add up to {x.sum():.0f} MW, and the possible shortfalls are {l[0]:.0f}, {l[1]:.0f} and {l[2]:.1f} MW", f"{x.sum() - l.sum():.1f} MW would arrive",
       f"30% of 60 MW is as much as 50% of 36 MW")

# the drawing of the three sets: losses 20 and 10
near(max(20 * a + 10 * b for a, b in product((-1, 1), repeat=2)), 30); near(max(20 * t[0] + 10 * t[1] for t in corners(2, 1.5)), 25)
P.says("loss 30 MW", "loss 25 MW", f"loss {hypot(20, 10):.1f} MW", f"worst case ({20 / hypot(20, 10):.2f}, {10 / hypot(20, 10):.2f})", "worst case (1, 0.5)")

# the example: cost as a function of z, then the plans for every budget by two methods
for z in np.linspace(9.5, 30, 42):
    r = lp(price, np.ones((1, 3)), [100 + z], np.minimum(60, z / share))
    near(r.cost, 1500 - 5 * z if z <= 18 else 1320 + 5 * z, 1e-6)
P.says("1{,}500 - 5z", "1{,}320 + 5z", "3.33 MW to supplier 2, which saves \\$20")
rest = lambda z, x1=2, x2=1 / .3: 100 + z - x1 * z - x2 * z                    # what supplier 3 must deliver: 60 MW at the smallest cover
near(rest(60 / 6.5), 60); P.says(f"for $z \\ge {60 / 6.5:.2f}$"); assert lp(price, np.ones((1, 3)), [109.2], np.minimum(60, 9.2 / share)).x is None
near(lp(price, np.ones((1, 3)), [131], np.minimum(60, 31 / share)).cost, 1320 + 5 * 31 + 10); P.says("as $1{,}320 + 5z$ up to ${z = 30}$")
near(2 * (15 - 10) + (1 / .3) * (15 - 12), 20)
base = plan(price, share, 0)[1]; short = lambda v: f"{v:.1f}".rstrip("0").rstrip(".") if "." in f"{v:.1f}" else f"{v:.0f}"
names = {0: (60, 40, 0), 1: (36, 60, 22), 2: (12, 340 / 7, 60), 3: (8, 60, 60)}
for G in range(4):
    x, cost, only = plan(price, share, G); y, again = counterpart(price, share, G); assert only
    near(cost, again, 1e-6); near(np.abs(x - y).max(), 0, 1e-5); near(np.abs(x - names[G]).max(), 0, 1e-5); near(x.sum() - loss(x, share, G), 100, 1e-6)
    orders = ", ".join(short(v) for v in x); arrive = x.sum() - (share * x).sum()
    P.says(f"| {G} | {orders.replace(', ', ',' + chr(92) + ' ')} | {short(x.sum())} | {cost:,.0f} | {cost - base:.0f} | {'100' if G == 3 else f'{arrive:.1f}'} |",
           f"<tr><td>{G}</td><td>{orders}</td><td>{', '.join(short(v) for v in share * x)}</td><td>{short(loss(x, share, G))}</td><td>100</td><td>${cost:,.0f}</td></tr>")
near(plan(price, share, 1.5)[1], counterpart(price, share, 1.5)[1], 1e-6)
P.says(f"costs \\${plan(price, share, 1.5)[1]:,.2f}", "118 MW for \\$1,410", "118 - 38.2 = 79.8", "The price of this protection is \\$330", "\\$1,080, \\$1,410 and \\$1,700 for $\\Gamma = 0$, 1 and 3",
       "falls from 60 to 8 MW, while the sum rises from 100 to 128 MW")
# the discussion after the lab: ten megawatts more from supplier 3; its loss counts from 180 MW on
x = np.array([36., 60, 32]); near(x.sum() - loss(x, share, 1), 110); near(18 / share[2], 180)
more = lambda v: 96 + v - max(18, .1 * v)          # what is guaranteed with v MW from supplier 3, without the limit of 60 MW
near(more(180) - more(170), 10); near(more(190) - more(180), 9)
P.says(f"Its order of 32 MW can lose {(share * x)[2]:.1f} MW", f"an order of {18 / share[2]:.0f} MW")
# one number z is enough: the bound for every z, equality between two neighboring losses
rng = np.random.default_rng(3)
for _ in range(200):
    n = int(rng.integers(2, 7)); l = np.sort(rng.uniform(0, 30, n))[::-1]; G = rng.uniform(0, n)
    F = lambda z, G: G * z + np.maximum(l - z, 0).sum()
    true = lambda G: l[:floor(G)].sum() + (G - floor(G)) * (l[floor(G)] if G < n else 0)
    near(loss(l, np.ones(n), G), true(G), 1e-9); near(min(F(z, G) for z in [0, *l]), true(G), 1e-9)
    assert all(F(z, G) >= true(G) - 1e-9 for z in rng.uniform(0, 35, 5))
    k = int(rng.integers(0, n)); near(F(rng.uniform(l[k], l[k - 1] if k else l[0] + 5), k), true(k), 1e-9)
    # divided by the budget it is the function of the tail mean at the level 1 - G/n
    z, a = rng.uniform(0, 30), 1 - G / n; near(F(z, G) / G, z + np.maximum(l - z, 0).sum() / n / (1 - a), 1e-6)

# the probability: the budgets for 1 percent, and the proposition on sums of signs (exact binomial probabilities)
need = lambda n, e: sqrt(2 * n * log(1 / e))
P.says(f"= {need(100, .01):.1f}$ is enough", "| " + " | ".join(["Budget for $\\varepsilon = 1\\%$"] + [f"{need(n, .01):.1f}" for n in (10, 100, 1000)]) + " |",
       "| Its share of $n$ | " + " | ".join(f"{need(n, .01) / n:.0%}" for n in (10, 100, 1000)) + " |")
for n in (3, 10, 40):
    for G in range(0, n + 1):         # equal losses, each deviation at one of its ends: the sum of the signs exceeds G
        p = sum(comb(n, k) for k in range(n + 1) if 2 * k - n > G) / 2 ** n; assert p <= exp(-G * G / (2 * n)) + 1e-12
for th in np.linspace(0, 8, 81): assert np.cosh(th) <= exp(th * th / 2) + 1e-12
# the sharper bound of the paper (Theorem 3 there): a binomial tail; for whole budgets with n + G even it is reached by equal losses at their ends
def sharp(n, G):
    v = (n + G) / 2; f = v - floor(v); return ((1 - f) * sum(comb(n, l) for l in range(floor(v), n + 1)) + f * sum(comb(n, l) for l in range(floor(v) + 1, n + 1))) / 2 ** n
P.says("allows {:.1%}, {:.1%} and {:.1%} at budgets of 10, 20 and 30".format(*(sharp(100, G) for G in (10, 20, 30))))
least = next(G / 10 for G in range(0, 1001) if sharp(100, G / 10) <= .01); P.says(f"requires {least:.1f} at $n = 100$")

# Exercise 1: losses 20 and 16
l = np.array([50 * .4, 80 * .2]); one = np.ones(2)
near(loss(l, one, 1.5), 28); near(1.5 * 16 + 4, 28); ends = [z for z in np.arange(0, 40, .5) if abs(z + np.maximum(l - z, 0).sum() - 20) < 1e-9]
near(min(ends), 16); near(max(ends), 20); near((loss(l, one, 1.1) - 20) / .1, 16); near((20 - loss(l, one, .9)) / .1, 20)
best = min(np.arange(0, 40, .5), key=lambda z: 1.5 * z + np.maximum(l - z, 0).sum()); P.answers("p-two", [loss(l, one, 1.5), best, loss(l, one, 1)])

# Exercise 2: a fourth supplier
c4, d4 = np.append(price, 11), np.append(share, .25)
x, cost, only = plan(c4, d4, 1); assert only; near(np.abs(x - [24, 40, 0, 48]).max(), 0, 1e-5); near(cost, counterpart(c4, d4, 1)[1], 1e-6); near(np.ptp((d4 * x)[[0, 1, 3]]), 0, 1e-6)
free, first, only = plan(c4, d4, 0); assert only; near(np.abs(free - [60, 0, 0, 40]).max(), 0, 1e-5)
low = 60 / 11   # the smallest z that allows a plan: the four limits add up to 100 + z, and supplier 3 then delivers all of its 10 z
fourth = lambda z: lp(c4, np.ones((1, 4)), [100 + z], np.minimum(60, z / d4)); near((1 / d4).sum() * low, 100 + low, 1e-9)
near(fourth(low + 1e-6).x[2], 10 * low, 1e-3); near(10 * low, 54.5, .05); assert fourth(low - 1e-3).x is None; P.says(f"$z = 60/11 \\approx {low:.2f}$", "No plan has a smaller largest loss")
for z in np.linspace(low + 1e-6, 15, 41): near(lp(c4, np.ones((1, 4)), [100 + z], np.minimum(60, z / d4)).cost, 1500 - 21 * z if z <= 12 else 1200 + 4 * z, 1e-6)
P.answers("p-fourth", [(d4 * x).max(), cost, cost - first])
near(plan(c4, d4, 1, need=101.)[1] - cost, cost / 100, 1e-6); near(cost / 100, 12.48); P.says("\\$12.48 per megawatt with the cover included")
P.says(f"{x.sum():.0f} MW for \\${cost:,.0f}", f"for \\${first:,.0f}", f"saves \\${base - first:.0f} without protection and \\${1410 - cost:.0f} with it", "1{,}500 - 21z", "1{,}200 + 4z", "100 - 8.33z")

# Exercise 3: units and outages, every choice tried
cap, run = np.array([400, 300, 300, 200, 200, 100]), np.array([20, 16, 17, 12, 13, 8])
def units(G, use=range(2)):
    ok = [(int(run @ u), u) for u in product((0, 1), repeat=6) if u[0] in use and (cap * u).sum() - np.sort(cap * np.array(u))[::-1][:G].sum() >= 700]
    return min(ok), sum(v[0] == min(ok)[0] for v in ok)
(one_, u1), ties = units(1); assert ties == 1 and u1 == (0, 1, 1, 1, 1, 0); (two_, u2), ties = units(2); assert ties == 1 and u2 == (1, 1, 1, 1, 1, 0)
near(units(1, [1])[0][0], 61); assert units(1, [1])[1] == 2; near((run / cap).argmin(), 0); near(1100 - 600, 500)
P.answers("p-outages", [one_, (cap * u1).sum(), two_]); P.says("$16 + 17 + 12 + 13 = 58$", "The cheapest way costs 41, for example with units 2, 3 and 6, so the total is 61", "$1{,}400 - 700 = 700$")
near(sum(run[[1, 2, 5]]), 41); near(cap[[1, 2, 5]].sum(), 700)

# Exercise 4: the reversed sign
for G in (1, 2, 3):
    A = np.vstack([np.r_[np.ones(3), -G, -np.ones(3)], np.c_[np.diag(share), -np.ones(3), -np.eye(3)]])
    r = lp(np.r_[price, np.zeros(4)], A, [100, 0, 0, 0], np.r_[np.full(3, 60.), np.full(4, np.inf)]); near(r.cost, 1080, 1e-6)
P.answers("p-sign", [r.cost, 100 - loss(np.array([60., 40, 0]), share, 1)])

# Exercise 5: corners of the budget set, and the count of rows
for n, G in ((3, 1), (4, 2), (5, 3)):
    grid = [t for t in product((0, Fr(1, 2), 1), repeat=n) if sum(t) <= G]           # a half grid contains every midpoint of two corners
    ext = [t for t in grid if not any(all(0 <= a + s * e <= 1 for a, e in zip(t, d) for s in (1, -1)) and max(sum(t) + sum(d), sum(t) - sum(d)) <= G
                                      for d in product((0, Fr(1, 2), Fr(-1, 2)), repeat=n) if any(d))]
    assert sorted(ext) == sorted(t for t in product((0, 1), repeat=n) if sum(t) <= G)
P.answers("p-corners", [comb(40, 5), 41]); P.says("658{,}008$ rows. The theorem needs 41 rows and 41 additional variables")

# Questions: a plan that watches supplier 1 only
r = lp(price, np.array([[.5, 1, 1]]), [100], np.full(3, 60.)); near(np.abs(r.x - [0, 60, 40]).max(), 0, 1e-6)
P.says(f"(0, 60, 40) for \\${r.cost:,.0f}. If supplier 2 falls short, {r.x.sum() - .3 * r.x[1]:.0f} MW arrive")

# the notes under the cells: the hundred plants and the wind of 2025, computed again
n, rng = 100, np.random.default_rng(1); d = rng.uniform(.1, .5, n); c = 60 - 40 * d + rng.uniform(0, 5, n); rng.choice([-1, 1], (20000, n))
cost = {G: counterpart(c, d, G, 2500., 40.)[1] for G in (0, 30, 100)}
P.says(f"costs {cost[30] / cost[0] - 1:.0%} more than no protection, and the whole box {cost[100] / cost[0] - 1:.0%} more")
wind = load("island_2025")["wind"].reshape(365, 24); m = wind.mean(axis=0); d = np.abs(wind - m).max(axis=0)
cover = np.sort(d)[::-1][:14].sum(); days = int((wind.sum(axis=1) < m.sum() - cover).sum())
link = np.mean([np.corrcoef(wind[:, h], wind[:, h + 1])[0, 1] for h in range(23)])
P.says(f"have a correlation of {link:.2f}", f"With a budget of 14 the guarantee says {exp(-14 ** 2 / 48):.1%}, but {days} of the 365 days fall short")
P.done()
