"""Numbers of session 19: each is computed here from the statement of the problem and by a second method where there is one, then looked for on the page.
The reservoir: exact recursion in whole MWh, one linear program over the tree, and forward and backward passes written again. The valley: one linear
program over the tree of its first five months, bounds from both sides for twelve months, and the statements on eight draws with the seeds 1 to 8."""
import contextlib
import io
import re
from fractions import Fraction as Fr
from functools import lru_cache
from itertools import product

import numpy as np
from meridia import lp
from page_numbers import Page, near

P = Page("large-scale-optimization/19-sddp")
usd = lambda v, d=0: f"${float(v):,.{d}f}"
HALF, FULL, NEED, TURBINE = Fr(1, 2), 9, 10, 8
fuel = lambda g: 20 * min(g, 5) + 100 * max(g - 5, 0)


# ---------------------------------------------------------------- the reservoir, exactly: all releases in whole MWh (every kink of the problem is at a whole number)
@lru_cache(None)
def stage(t, kept, wet, p=HALF):
    """least cost of stage t and of all later ones, and the best releases"""
    water = FULL if wet else kept
    cost = {r: fuel(NEED - r) + togo(t + 1, water - r, p) for r in range(min(TURBINE, water) + 1)}
    least = min(cost.values())
    return least, tuple(r for r, v in cost.items() if v == least)


def togo(t, kept, p=HALF):
    return 0 if t > 3 else (1 - p) * stage(t, kept, False, p)[0] + p * stage(t, kept, True, p)[0]


def tree(p=0.5, extra=0, first=None, memory=None):
    """one linear program over the seven nodes; memory: the chance that the second season is like the first one"""
    nodes = [(1, None, 1.0, 0)] + [(2, 0, q, a) for q, a in ((1 - p, 0), (p, 9))]
    for i, (q, a) in enumerate(((1 - p, 0), (p, 9)), 1):
        again = memory if memory is not None else (p if a else 1 - p)
        nodes += [(3, i, q * (again if (b > 0) == (a > 0) else 1 - again), b) for b in (0, 9)]
    c, A, b, ub = [], [], [], []
    for k, (_, up, q, a) in enumerate(nodes):
        c += [0, 0, 20 * q, 100 * q]
        ub += [8 if k or first is None else first, 9, 5, np.inf]
        need, water, size = (np.zeros(4 * len(nodes)) for _ in range(3))
        need[[4 * k, 4 * k + 2, 4 * k + 3]] = 1
        water[[4 * k, 4 * k + 1]] = -1
        size[[4 * k, 4 * k + 1]] = -1
        if up is not None:
            water[4 * up + 1] = 1
        A += [need, water, size]
        b += [NEED + (extra if k == 0 else 0), -a - (FULL if up is None else 0), -FULL]
    lb = np.zeros(len(c))
    if first is not None:
        lb[0] = first
    return lp(c, np.array(A), b, ub, lb)


Q3 = [togo(3, k) for k in range(10)]
Q2 = [togo(2, k) for k in range(10)]
for k, v in ((0, 320), (1, 270), (4, 120), (5, 70), (7, 50), (8, 40), (9, 40)):
    assert Q3[k] == v
P.says("| Dry season | " + " | ".join(str(fuel(NEED - min(8, k))) for k in (0, 1, 4, 5, 7, 8, 9)) + " |", "| Wet season | 40 | 40 | 40 | 40 | 40 | 40 | 40 |",
       "| Mean, $Q_3$ | " + " | ".join(str(Q3[k]) for k in (0, 1, 4, 5, 7, 8, 9)) + " |")
slopes = [a - b for a, b in zip(Q3, Q3[1:])]
assert slopes == [50] * 5 + [10] * 3 + [0] and all(fuel(NEED - k) == fuel(NEED - k - 1) + (100 if k < 5 else 20) for k in range(8))
P.says("$Q_3$ falls by \\$50 per megawatt-hour up to 5 MWh, then by \\$10 up to 8 MWh", "replaces energy at \\$100, and each of the next three replaces energy at \\$20")

# the opening vote: each release in stage 1, by recursion and by the linear program of the tree
least, best = stage(1, FULL, True)
assert (least, best) == (470, (5,))
near(tree().cost, 470)
for r, v in ((5, 470), (8, 560), (3, 595), (0, 820)):
    assert fuel(NEED - r) + togo(2, FULL - r) == v
    near(tree(first=r).cost, v)
P.says("the expected cost is \\$470. It is \\$560 after a release of 8 MWh, \\$595 after 3 MWh and \\$820 after none")
assert fuel(5) - fuel(4) == 20 and fuel(6) - fuel(5) == 100 and Q2[3] - Q2[4] == 50 and Q2[4] - Q2[5] == 50      # the sixth and the fifth megawatt-hour of release
P.says("A sixth megawatt-hour would save \\$20 now", "it saves \\$50 on average. The fifth saves \\$100 now")

# the growth of the tree
assert 3 ** 11 == 177147 and 2e24 < 3.0 ** 51 < 2.5e24 and sum(3 ** k for k in range(11)) == 88573
P.says("| 12 months | 3 | 177,147 |", "| 52 weeks | 3 | $2 \\cdot 10^{24}$ |", "11 functions in place of 88,573", "here $1 + 2 + 4 = 7$")


# ---------------------------------------------------------------- forward and backward passes, written again: cuts are pairs (height at 0, saving per MWh)
def estimate(cuts, kept):
    return max([Fr(0)] + [a - b * kept for a, b in cuts])


def solve(water, cuts):
    """least cost of a stage with an estimate of the later cost: at the kinks of the fuel cost and of the estimate; the value and the water kept"""
    points = {Fr(max(0, water - TURBINE)), Fr(water), Fr(water - 5)}
    lines = [(Fr(0), Fr(0))] + list(cuts)
    points |= {(a - c) / (b - d) for a, b in lines for c, d in lines if b != d}
    value = lambda k: fuel(NEED - (water - k)) + estimate(cuts, k)
    kept = min((k for k in points if max(0, water - TURBINE) <= k <= water), key=lambda k: (value(k), k))
    return value(kept), kept


def cut(kept, later, p=HALF):
    """the averaged cut from the water kept: (height, slope), the costs if dry and if wet, the mean"""
    tiny = Fr(1, 1000)
    dry, wet = solve(kept, later)[0], solve(FULL, later)[0]
    saves = (1 - p) * (dry - solve(min(FULL, kept + tiny), later)[0]) / tiny
    mean = (1 - p) * dry + p * wet
    return (mean + saves * kept, saves), dry, wet, mean


def policy(two, three):
    """releases of stage 1, of stage 2 if dry and if wet, and the cost of the four paths"""
    k1 = solve(FULL, two)[1]
    out, keep = [], []
    for wet in (False, True):
        water = FULL if wet else k1
        k2 = solve(water, three)[1]
        keep.append((water - k2, k2))
        out += [fuel(NEED - (FULL - k1)) + fuel(NEED - (water - k2)) + fuel(NEED - min(8, FULL if last else k2)) for last in (False, True)]
    return FULL - k1, k1, keep, out


one = policy([], [])
assert one == (8, 1, [(1, 0), (8, 1)], [1140, 580, 580, 120]) and solve(FULL, [])[0] == 40
c3, dry3, wet3, mean3 = cut(1, [])
assert (c3, dry3, wet3, mean3) == ((320, 50), 500, 40, 270) and cut(0, [])[0] == c3 and cut(0, [])[1:] == (600, 40, 320)      # a dry coin gives the same cut
c2, dry2, wet2, mean2 = cut(1, [c3])
assert (c2, dry2, wet2, mean2) == ((570, 50), 820, 220, 520) and solve(FULL, [c3])[1] == 4
two = policy([c2], [c3])
assert two == (5, 4, [(4, 0), (5, 4)], [900, 340, 400, 240]) and solve(FULL, [c2])[0] == 470
assert sum(one[3]) == 4 * 605 and sum(two[3]) == 4 * 470
P.says("release 8, buy 2, keep 1. The value of this problem, 40,", "${\\theta_3 \\ge 270 - 50\\,(E_2 - 1)} = 320 - 50 E_2$", "for $500 + 320 = 820$", "for $100 + 120 = 220$", "$\\theta_2 \\ge 570 - 50 E_1$",
       "Then stage 3 costs 600 or 40, on average 320", "Release 5, buy 5, keep 4. The value is $100 + 570 - 50 \\cdot 4 = 470$ dollars", "Dry: release 4, keep 0. Wet: release 5, keep 4.")
for name, a, b in zip(("Dry, dry", "Dry, wet", "Wet, dry", "Wet, wet"), one[3], two[3]):
    P.says(f"| {name} | ¼ | {a:,} | {b:,} |")
P.says("| Expected cost | | 605 | 470 |", "| Lower bound | | 40 | 470 |", *("| " + name + " | " + " | ".join(str(f(k)) for k in (1, 2, 4, 5, 6, 8, 9, 10)) + " |" for name, f in (("MWh", int), ("\\$", fuel))))
assert all(estimate([c3], k) == Q3[k] and estimate([c2], k) == Q2[k] for k in range(6)) and all(estimate([c3], k) < Q3[k] and estimate([c2], k) < Q2[k] for k in range(6, 10))
P.says("Both cuts are exact up to 5 MWh, and the best policy never keeps more than 4.", "Two wet seasons cost \\$240, far below the optimum of \\$470")
x, y = lambda v: 44 + v / 9 * 268, lambda v: 204 - float(v) / 600 * 170                             # the dots of the figure with the cuts, in the units of the drawing
for k, v in ((1, Q3[1]), (0, Q3[0]), (4, Q3[4]), (1, Q2[1]), (4, Q2[4])):
    P.says(f'cx="{x(k):.1f}" cy="{y(v):.1f}"')

# ---------------------------------------------------------------- water value and price: from the linear program of the tree with a little more demand, and from the merit order
up, down = (tree(extra=e).cost for e in (0.01, -0.01))
near((up - 470) / 0.01, 50, 1e-6), near((470 - down) / 0.01, 50, 1e-6)
near(tree().dual[0], 50)
assert Q2[3] - Q2[4] == Q2[4] - Q2[5] == 50
P.says("With 4 MWh kept, $Q_2$ falls by \\$50 per megawatt-hour", "Energy in stage 1 is worth \\$50 per megawatt-hour")
water = [Q2[k - 1] - Q2[k] for k in range(9, 1, -1)]                                                 # the later cost of releasing the first to the eighth megawatt-hour
assert water == [25] * 4 + [50] * 4
offers = sorted([20] * 5 + water + [100] * 9)
assert offers[NEED - 1] == 50 and offers[:NEED].count(25) == 4 and sorted([0] * 8 + [20] * 5 + [100] * 9)[NEED - 1] == 20
P.says("The turbine then produces 4 MWh at $25 and one at $50, and the price is $50", "the turbine runs first and the price is $20")
mx, my = lambda q: 44 + q / 15 * 268, lambda c: 204 - c / 110 * 170
for q, w, c in ((8, 5, 20), (13, 2, 100), (0, 5, 20), (5, 4, 25), (9, 4, 50)):
    P.says(f'x="{mx(q):.1f}" y="{my(c):.1f}" width="{mx(q + w) - mx(q):.1f}" height="{204 - my(c):.1f}"')

# audit, ledger, summary, closing question
P.says("Without cuts, stage 1 releases 8 MWh, buys 2 MWh of thermal energy and keeps 1 MWh. The lower bound is \\$40.", "stage 3 costs \\$500 if dry and \\$40 if wet. The mean is \\$270 and the slope is −50", "The lower bound is \\$470, and this policy costs \\$470",
       "Below, for certain: the first-stage problem, 40 and then 470. Above: the expected cost of the policy, 605 and then 470", "Using the water first costs \\$605 instead of \\$470", "costs \\$470 on average and \\$900 when both seasons are dry")

# ---------------------------------------------------------------- the valley: the cells of the page against a linear program over the tree of its first months
cells = re.findall(r"::: \{\.cx-py(?: \.cx-home)? #cell-(\w+)[^\n]*\n```\{\.python\}\n(.*?)```", P.raw, re.S)
assert [name for name, _ in cells] == ["stage", "passes", "valley", "years"]
space, code = {}, dict(cells)
for name, text in cells:
    with contextlib.redirect_stdout(io.StringIO()):
        exec(text, space)
RIVER, FLOWS, START = [25, 20, 14, 10, 10, 20, 48, 80, 66, 34, 22, 21], (0.4, 1, 1.6), (75, 30)
assert space["river"] == RIVER


def valley_tree(months):
    """the least expected cost over all paths of the first months: releases, water kept and thermal energy for every node of the tree"""
    nodes = [(0, None, 1.0, 1.0)]
    for t in range(1, months):
        nodes += [(t, i, q / 3, f) for i, (s, _, q, _) in list(enumerate(nodes)) if s == t - 1 for f in FLOWS]
    n, c, A, b, ub = 7 * len(nodes), [], [], [], []
    for k, (t, before, q, f) in enumerate(nodes):
        c += [0, 0, 0, 0, 0.02 * q, 0.06 * q, 0.15 * q]
        ub += [60, 90, 150, 60, 25, 35, np.inf]
        need, upper, lower = (np.zeros(n) for _ in range(3))
        need[[7 * k, 7 * k + 1, 7 * k + 4, 7 * k + 5, 7 * k + 6]] = [0.6, 0.4, 1, 1, 1]
        upper[[7 * k, 7 * k + 2]] = -1
        lower[[7 * k, 7 * k + 1, 7 * k + 3]] = [1, -1, -1]
        if before is not None:
            upper[7 * before + 2] = lower[7 * before + 3] = 1
        come = np.array([1, 0.3]) * RIVER[t] * f + (START if before is None else (0, 0))
        A += [need, upper, lower]
        b += [80, -come[0], -come[1]]
    return lp(c, np.array(A), b, ub).cost


P.says("| Size, hm³ | 150 | 60 |", f"| Water at the start, hm³ | {START[0]} | {START[1]} |", "| Turbine, hm³ a month | 60 | 90 |", "| Energy, GWh per hm³ | 0.6 | 0.4 |", f"| Inflow, hm³ a month | {min(RIVER)} to {max(RIVER)} | 0.3 times as much |",
       "The lower turbine can use what the upper one releases in the same month. Water spilled above is lost.", "the river brings 0.4, 1 or 1.6 times this inflow, with equal chances", "The demand is 80 GWh a month", "supply 25 GWh at \\$20 per megawatt-hour, 35 GWh at \\$60 and the rest at \\$150")
assert tuple(space["start"]) == START and space["flows"] == FLOWS
for months, passes in ((3, 15), (5, 40)):
    rng, cuts = np.random.default_rng(3), space["defaultdict"](list)
    for _ in range(passes):
        low, _, kept = space["forward"](space["valley"], space["start"], [1, *rng.choice(FLOWS, months - 1)], cuts)
        space["backward"](space["valley"], kept, FLOWS, cuts)
    low = space["valley"](1, space["start"], 1, cuts[2])[0]
    whole = valley_tree(months)
    assert whole - 0.002 * whole <= low <= whole + 1e-6, (months, low, whole)
    mean = np.mean([space["forward"](space["valley"], space["start"], [1, *path], cuts)[1] for path in product(FLOWS, repeat=months - 1)])      # the policy over all paths
    assert whole - 1e-6 <= mean <= 1.002 * whole, (months, mean, whole)

# the year of the class: the interval, one more hm3 at the start, the dearest year, the number of linear programs
cost, bound = {k: np.array(v) for k, v in space["cost"].items()}, space["bound"]
good, water_first = cost["with the cuts"], cost["water first"]
ends = [good.mean() + s * 1.96 * good.std(ddof=1) / 10 for s in (-1, 1)]
P.says(f"no less than the bound of {bound:.1f} million dollars", f"The interval, {ends[0]:.1f} to {ends[1]:.1f}, contains the bound")
assert ends[0] < bound < ends[1] and good.mean() < bound and (water_first - good).min() > 0
first = lambda more: space["valley"](1, space["start"] + np.array(more), 1, space["cuts"][2])[0]
for more, worth in (((1, 0), 0.060), ((-1, 0), -0.060), ((0, 1), 0.024), ((0, -1), -0.024)):
    near(first((0, 0)) - first(more), worth, 1e-9)
P.says("It is worth \\$60,000", "produces $0.6 + 0.4 = 1$ GWh", f"The most expensive of the 100 years costs {good.max():.0f} million dollars, {good.max() - good.mean():.0f} million more than the mean", 'The rule "water first" costs more in each of these years')
near(1000 * 0.4 * 60, 24000), near(1000 * 1.0 * 60, 60000)
P.says("$12 + 11 \\cdot 3 = 45$ linear programs, so 50 passes solve 2,250")

# eight draws: the cell of the page, which has the seed 7, with the seeds 1 to 8
under, more = 0, []
for seed in range(1, 9):
    assert code["valley"].count("default_rng(7)") == 1
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code["valley"].replace("default_rng(7)", f"default_rng({seed})"), space)
    a, b = (np.array(space["cost"][k]) for k in ("with the cuts", "water first"))
    under += a.mean() < space["bound"]
    more.append(b.mean() / a.mean() - 1)
    assert (b - a).min() > 0 and f"{space['bound']:.1f}" == "16.4"
assert under == 4 and f"{min(more):.0%}" == "26%" and f"{max(more):.0%}" == "29%", (under, more)
P.says("In eight such draws, four means were below it, and \"water first\" cost 26% to 29% more.")

# ---------------------------------------------------------------- exercises
a3, dry, wet, mean = cut(7, [])
assert (a3, dry, wet, mean) == ((120, 10), 60, 40, 50)
a2, dry, wet, mean = cut(7, [a3])
assert (a2, dry, wet, mean) == ((235, 10), 180, 150, 165) and solve(7, [a3])[1] == 0 and solve(FULL, [a3])[1] == 1
low, kept = solve(FULL, [a2])
P.answers("p-cut-seven", [float(a3[0]), float(a2[0]), float(low)])
assert kept == 1 and Q2[7] == 270 and [estimate([a3], k) for k in (0, 1)] == [120, 110] and all(estimate([a3], k) == Q3[k] for k in range(5, 9))
follow = policy([a2], [a3])
assert follow[1] == 1 and [k for _, k in follow[2]] == [0, 1]                                        # the next forward pass
assert cut(1, [])[0] == c3 and cut(0, [])[0] == c3 and cut(1, [a3, c3])[0] == c2
P.says("for $60 + 120 = 180$ dollars", "for $40 + 110 = 150$ dollars", "$40 + 225 = 265$ dollars", "claims 165 dollars at 7 MWh instead of 270")


@lru_cache(None)
def battery(hour, stored, price):
    """best profit from this hour on, with its price known: charge, wait or sell one MWh at most"""
    if hour > 3:
        return 0
    return max(-price * (s - stored) + sum(battery(hour + 1, s, q) for q in (20, 80)) / 2 for s in range(max(0, stored - 1), min(2, stored + 1) + 1))


later = lambda hour, stored: sum(battery(hour, stored, q) for q in (20, 80)) / 2
assert [later(3, s) for s in range(3)] == [0, 50, 50] and [later(2, s) for s in range(3)] == [15, 65, 100]
P.answers("p-battery", [later(2, 1), battery(1, 0, 20)])
for s, row in ((0, "| 0 | charge: $-20 + 50 = 30$ | wait: 0 | 15 |"), (1, "| 1 | wait: 50 | sell: $80 + 0 = 80$ | 65 |"), (2, "| 2 | sell: $20 + 50 = 70$ | sell: $80 + 50 = 130$ | 100 |")):
    P.says(row)
    assert [battery(2, s, q) for q in (20, 80)] == {0: [30, 0], 1: [50, 80], 2: [70, 130]}[s]
assert battery(1, 0, 49.99) > 15 and battery(1, 0, 50.01) == 15 and max(battery(2, 2, q) for q in (20, 80)) <= 160 and battery(3, 2, 80) == 80
P.says("$65 - 15 = 50$ dollars", "$-20 + 65 = 45$ dollars", "0, 50 and 50 dollars", "$\\theta_2 \\ge -160$ and $\\theta_3 \\ge -80$")
nodes = [(None, 1.0, 20)] + [(0, 0.5, q) for q in (20, 80)] + [(i, 0.25, q) for i in (1, 2) for q in (20, 80)]      # the same as one linear program: charge, discharge, stored
A, b, c = [], [], []
for k, (before, q, price) in enumerate(nodes):
    row = np.zeros(21)
    row[[3 * k, 3 * k + 1, 3 * k + 2]] = [1, -1, -1]
    if before is not None:
        row[3 * before + 2] = 1
    A.append(row), b.append(0), c.extend([q * price, -q * price, 0])
near(-lp(c, np.array(A), b, [1, 1, 2] * 7, equal=list(range(7))).cost, 45)

sample = np.array([900] * 3 + [340] * 4 + [400] * 4 + [240] * 5)
sigma = round(float(np.sqrt(np.mean((np.array(two[3], float) - 470) ** 2))), 2)                      # as the exercise gives it
number = (1.96 * sigma / 4.7) ** 2
P.answers("p-paths", [sample.mean() + 1.96 * sample.std(ddof=1) / 4, np.ceil(number)])
P.says(usd(sample.mean(), 2), usd(sigma, 2), f"{((sample - sample.mean()) ** 2).sum():,.0f}", f"= {sample.std(ddof=1):.1f}$ dollars", f"gives about {sample.mean() + 2.1314 * sample.std(ddof=1) / 4:.0f}", f"\\approx {number:,.1f}$".replace(",", "{,}") + f", so {np.ceil(number):,.0f} paths")
assert len(sample) == 16 and round(2.1314, 2) == 2.13

m = Fr(7, 10)                                                                                          # seasons with memory: the chance of the second season depends on the first
dry_cut, wet_cut = cut(1, [], 1 - m), cut(1, [], m)
assert dry_cut[0] == (432, 70) and dry_cut[3] == 362 and wet_cut[0] == (208, 30) and wet_cut[3] == 178
after = lambda k, p: (1 - p) * fuel(NEED - min(8, k)) + p * 40
assert after(4, m) == 88 and estimate([dry_cut[0]], 4) == 152
false2, d, w, mean = cut(1, [dry_cut[0]])
low = solve(FULL, [false2])[0]
P.answers("p-memory", [float(dry_cut[0][0]), float(low)])
assert (false2, d, w, mean) == ((642, 50), 932, 252, 592) and fuel(2) + after(1, 1 - m) == 402
true2 = lambda k: (min(fuel(NEED - r) + after(k - r, 1 - m) for r in range(min(8, k) + 1)) + min(fuel(NEED - r) + after(FULL - r, m) for r in range(9))) / 2
least = min(fuel(NEED - r) + true2(FULL - r) for r in range(9))
assert least == 510 < low
near(tree(memory=0.7).cost, 510)
P.says("$0.7 \\cdot 500 + 0.3 \\cdot 40 = 362$", "$0.3 \\cdot 500 + 0.7 \\cdot 40 = 178$", "$0.3 \\cdot 200 + 0.7 \\cdot 40 = 88$ dollars", "$432 - 280 = 152$", "for $500 + 432 = 932$ dollars", "for $100 + 152 = 252$ dollars", "$40 + 362 = 402$",
       "$\\theta_2 \\ge 642 - 50 E_1$", "$100 + 442 = 542$ dollars", "The best policy costs \\$510")

# the bound without sampling: the solution of the page on the class year; finer and coarser grids; the lower bound after many more passes
with contextlib.redirect_stdout(io.StringIO()):
    exec(code["valley"], space)
solution = re.search(r"\{#p-inner\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
with contextlib.redirect_stdout(io.StringIO()) as text:
    exec(solution, space)
upper = space["above"](1, space["start"], 1, space["later"])
assert text.getvalue().strip() == f"{upper:.2f} M$ upper bound" and len(space["grid"]) == 91 and 91 * 3 * 11 == 3003
P.answers("p-inner", [upper])
assert f"{upper:.2f}" == "16.40" and f"{space['bound']:.2f}" == "16.38" and f"{(upper - space['bound']) / upper:.1%}" == "0.1%"
P.says("The upper bound is 16.40 million dollars, and the lower bound of the class cell is 16.38: a gap of 0.1%", "solved for 91 states and three flows, 3,003 linear programs in all")
with contextlib.redirect_stdout(io.StringIO()):
    exec(solution.replace("150, 13)", "150, 4)").replace("60, 7)", "60, 3)"), space)
assert space["above"](1, space["start"], 1, space["later"]) > upper                                   # a coarser grid gives a weaker bound
P.done()
