"""Numbers of session 16: every schedule, value and bound is computed here from the prices and the battery, with a solver and
again without one, and then looked for on the page."""
import itertools

import numpy as np
from course_tools import load as data
from page_numbers import Page, near
from scipy.optimize import linprog
from scipy.sparse import diags, hstack, identity

P = Page("energy-optimization/16-storage")
DAY = [20, 10, 60, 50]


def store(price, power=1, energy=2, ec=0.8, ed=1.0, start=0.0, refill=True, gift=None, wear=0.0, factor=None):
    """best schedule of a price-taker from scipy: profit, buys, sells, stored; factor: what a purchase adds in a faulty model"""
    T, factor = len(price), ec if factor is None else factor
    one, change = identity(T), identity(T) - diags([1.0], [-1], shape=(T, T))
    b = np.zeros(T) if gift is None else np.array(gift, float)
    b[0] += start
    limit = [(0, power)] * (2 * T) + [(0, energy)] * T
    if refill:
        limit[-1] = (start, energy)
    p = np.array(price, float)
    r = linprog(np.concatenate([p, wear - p, np.zeros(T)]), A_eq=hstack([-factor * one, one / ed, change]), b_eq=b, bounds=limit, method="highs")
    assert r.status == 0, r.message
    return -r.fun, r.x[:T], r.x[T:2 * T], r.x[2 * T:]


def grid(price, power=1, energy=2, ec=0.8, start=0.0, step=0.05):
    """the best profit without a solver: hour by hour over all stored energies on a grid (dynamic programming, eta_d = 1)"""
    level = np.arange(round(energy / step) + 1) * step
    best = np.where(np.isclose(level, start), 0.0, -np.inf)
    for p in price:
        change = level[None, :] - level[:, None]                       # from the row's level to the column's
        sell, buy = np.maximum(-change, 0), np.maximum(change, 0) / ec
        money = np.where((sell <= power + 1e-9) & (buy <= power + 1e-9), p * (sell - buy), -np.inf)
        best = (best[:, None] + money).max(axis=0)
    return best[level >= start - 1e-9].max()


def worth(price, want, h=1e-4, **battery):
    """a small gift of energy in hour t earns want[t] per megawatt-hour, and a small loss costs as much: the value is unique"""
    base = store(price, **battery)[0]
    for g, w in zip(np.eye(len(price)) * h, want):
        near((store(price, gift=g, **battery)[0] - base) / h, w, 1e-5)
        near((base - store(price, gift=-g, **battery)[0]) / h, w, 1e-5)


def bound(price, v, power=1, ec=0.8, ed=1.0):
    return power * sum(max(ec * v - p, 0) + max(p - v / ed, 0) for p in price)


# the vote
P.says(f"sell for $0.8 \\cdot 50 = {0.8 * 50:.0f}$ dollars", f"$45/0.8 = {45 / 0.8:.2f}$ dollars", f"{1 / 0.8} times")
near(store([45, 50])[0], 0)

# round 1: four schedules by plain bookkeeping, and the gift
for n, (buys, sells, says) in enumerate((((1, 1), (1, 1), "Not feasible"), ((0, 1), (0.8, 0), "It stops too early"), ((1, 1), (0.6, 1), "It sells 0.4 MWh at 50"), ((1, 1), (1, 0.6), "Nothing")), 1):
    money, left = np.dot(sells, DAY[2:]) - np.dot(buys, DAY[:2]), 0.8 * sum(buys) - sum(sells)
    P.says(rf"| {n} | {buys[0]}\ and\ {buys[1]} | {sells[0]:g}\ and\ {sells[1]:g} | ${money:.0f} | {says}")
    assert (left < -1e-9) == (says == "Not feasible")
near(store(DAY, gift=[0.1, 0, 0, 0])[0] - 60, 5)
P.says(r"$0.1 \cdot 50 = 5$ dollars", "only 1.6 MWh are in the store")

# the example: schedule, unique values, thresholds, and the same profit from the grid
profit, buy, sell, held = store(DAY)
near(profit, 60), near(grid(DAY), 60), worth(DAY, [50] * 4)
for got, want in zip(np.concatenate([buy, sell, held]), (1, 1, 0, 0, 0, 0, 1, 0.6, 0.8, 1.6, 0.6, 0)):
    near(got, want, 1e-7)
P.says("$E_1 = 0.8$, $E_2 = 1.6$, $E_3 = 0.6$ and $E_4 = 0$ MWh", r"$\eta_c v_t = 0.8 \cdot 50 = 40$", rf"$60 \cdot 1 + 50 \cdot 0.6 = {60 + 50 * 0.6:.0f}$ dollars, and the purchases cost $20 + 10 = {20 + 10}$. The profit is ${60 + 50 * 0.6 - 20 - 10:.0f}")

# the bound: the table behind the lab; random feasible schedules, also with both flows in one hour, are never above it
for v, b in ((40, 64), (60, 66), (50, 60)):
    near(bound(DAY, v), b)
    P.says(f"<td>${v}/MWh</td><td>${b}</td>")
rng = np.random.default_rng(16)
for _ in range(4000):
    ec, ed, v, price, e, money = rng.uniform(0.3, 1), rng.uniform(0.3, 1), rng.uniform(0, 90), rng.uniform(1, 90, 5), 0.0, 0.0
    for p in price:
        c = rng.uniform(0, min(1, (2 - e) / ec))
        d = rng.uniform(0, min(1, (e + ec * c) * ed))
        e, money = e + ec * c - d / ed, money + p * (d - c)
    assert money <= bound(price, v, ec=ec, ed=ed) + 1e-9

# round 2: the three groups, and all values that prove their schedules
for name, price, ec, trade, row, first, last in (("A", DAY, 0.3, (0, 1, 0.3, 0), r"0\ and\ 1 | 0.3\ and\ 0 | $8 | 60", 60, 60), ("B", [45, 50, 45, 50], 0.8, None, r"nothing | nothing | $0 | 50\ to\ 56.25", 50, 56.25),
                                                 ("C", DAY, 0.95, (1, 1, 1, 0.9), r"1\ and\ 1 | 1\ and\ 0.9 | $75 | 50", 50, 50)):
    p, b, s, _ = store(price, ec=ec)
    P.says(f"| {name} | {row} |")
    near(grid(price, ec=ec), p, 1e-6)
    P.says(f"${abs(p):.0f} | {first}")
    for got, want in zip([*b[:2], *s[2:]], trade or (0, 0, 0, 0)):
        near(got, want, 1e-7)
    proof = [v for v in np.arange(0, 90, 0.25) if abs(bound(price, v, ec=ec) - p) < 1e-9]
    near(proof[0], first), near(proof[-1], last)
P.says(f"$0.3 \\cdot 60 = {0.3 * 60:.0f}$ is less than its price of 20", "At 40 the store runs empty, and at 55 energy is left over")
assert 0.8 * (1 + 1) < 1 + 1 and 0.8 * (1 + 1) > 1                     # at 40 hours 3 and 4 both sell at the limit, at 55 only hour 3

# round 3: the three programs, and what the page says about their reports
for k, battery in ((1, dict(factor=1 / 0.8)), (2, {}), (3, dict(start=0.5, refill=False))):
    p, b, s, e = store(DAY, **battery)
    P.says(f"| {k} | ${p:.2f} | {b.sum():.3f} | {s.sum():.3f} |")
    near(e[-1], 0, 1e-7)
P.says(f"$0.8 \\cdot 2.0 - 2.5 = {0.8 * 2 - 2.5:.1f}$", f"$0.8 \\cdot 1.875 - 2.0 = {0.8 * 1.875 - 2:.1f}$", f"$0.5 \\cdot 50 = {82.5 - store(DAY, start=0.5)[0]:.0f}$ dollars", f"the profit is ${store(DAY, start=0.5)[0]:.2f}")
near(grid(DAY, start=0.5), 57.5)

# the week in June: a merit order without the battery, a linear program with it, prices from changed loads
LOAD = np.array(data("island_2025")["load"])[159 * 24:166 * 24] + 0.5
CAP, COST, T, ETA = np.array([400, 300, 200.0]), np.array([10, 40, 100.0]), 168, 0.85


def merit(load):
    left, total = load.copy(), 0.0
    for c, k in zip(COST, CAP):
        g = np.minimum(left, k)
        total, left = total + c * g.sum(), left - g
    return total


def island(load, power):
    one, none, change = identity(T), 0 * identity(T), identity(T) - diags([1.0], [-1], shape=(T, T))
    r = linprog(np.concatenate([np.repeat(COST, T), np.zeros(3 * T)]), A_eq=hstack([none, none, none, -ETA * one, one, change]).tocsr(), b_eq=np.zeros(T),
                A_ub=hstack([-one, -one, -one, one, -one, none]).tocsr(), b_ub=-load, bounds=[(0, c) for c in CAP for _ in range(T)] + [(0, power)] * (2 * T) + [(0, 4 * power)] * T, method="highs")
    assert r.status == 0
    return r.fun, -r.ineqlin.marginals


assert LOAD.min() > 400
before, cost0, (cost1, after) = np.where(LOAD > 700, 100.0, 40.0), merit(LOAD), island(LOAD, 100)
near(island(LOAD, 0)[0], cost0, 1e-3)
hours = {round(float(v), 2): int(n) for v, n in zip(*np.unique(after.round(4), return_counts=True))}
assert hours == {40.0: 116, 47.06: 42, 100.0: 10}, hours
for t in range(0, T, 3):                                               # a price is what a little more load costs, and a little less saves
    d = 0.01 * (np.arange(T) == t)
    near((island(LOAD + d, 100)[0] - cost1) / 0.01, after[t], 1e-2), near((cost1 - island(LOAD - d, 100)[0]) / 0.01, after[t], 1e-2)
P.says(f"| {(before > 99).sum()} | {hours[100.0]} |", f"${40 / 0.85:.2f}/MWh, which is $40/0.85$ | 0 | {hours[47.06]} |", f"| ${cost0:,.0f} | ${cost1:,.0f} |")
friday = slice(4 * 24, 5 * 24)
assert np.maximum(LOAD[friday] - 700, 0).sum() - 0.5 * 10 > 500 and (after[friday] > 99).sum() == 10 and set(after[3 * 24:4 * 24].round(2)) == {40.0, 47.06}
P.says("On Friday more than 500 MWh are needed above the 700 MW of Base and Mid", "the price stays at 100 in all ten hours", "On Thursday, look for the price of 47.06")
old, new = (store(p, power=100, energy=400, ec=ETA)[0] for p in (before, after))
P.says(f"| ${old:,.0f} | ${new:,.0f} |", f"saves the island ${cost0 - cost1:,.0f} in this week and earns ${new:,.0f}", f"the ${cost0 - cost1:,.0f} of saved running cost")
P.says(f"from ${before @ LOAD / LOAD.sum():.2f} to ${after @ LOAD / LOAD.sum():.2f}/MWh")
gain = (before - after) @ LOAD                                         # what the consumers save; the plants lose what is left of it
assert 0.9 * gain < gain + new - (cost0 - cost1) < gain
P.says(f"far more than the rest, about \\${gain / 1e6:.2f} million, because the owners of the plants lose about \\${(gain + new - (cost0 - cost1)) / 1e6:.2f} million")
small, b, s, _ = store(before, power=1, energy=4, ec=ETA)
P.says(f"1 MW and 4 MWh earn ${small:,.0f} in the week", f"bought {b.sum():.2f} MWh, sold {s.sum():.2f} MWh")
gift = lambda t, h: (store(before, power=1, energy=4, ec=ETA, gift=h * (np.arange(T) == t))[0] - small) / h
tuesday = np.array([[gift(t, 1e-3), gift(t, -1e-3)] for t in range(24, 48)])
near(np.abs(tuesday[:, 0] - tuesday[:, 1]).max(), 0, 1e-4)
P.says(f"value of stored energy on Tuesday: {tuesday.min():.2f} at night, {tuesday.max():.2f} in the peak")

# the exit check: 0.1 MWh in hour 1 earns 5 dollars, not 6
P.says(f"The profit rises by ${store(DAY, gift=[0.1, 0, 0, 0])[0] - 60:.0f}, not by ${0.1 * 60:.0f}")

# exercises: three prices, and a smaller store
p, b, s, e = store([30, 20, 50])
P.answers("p-three", [p, 37.5]), worth([30, 20, 50], [37.5] * 3), near(grid([30, 20, 50], step=0.01), p, 1e-6)
near(b[0], 0.25, 1e-7), near(e[0], 0.2, 1e-7), near(e[1], 1.0, 1e-7)
for g, w in ((0.2, 37.5 * 0.2), (0.3, 37.5 * 0.2 + 30 * 0.1)):              # beyond 0.2 MWh a gift is sold in hour 1 at 30
    near(store([30, 20, 50], gift=[g, 0, 0])[0] - p, w)
P.says("This holds up to 0.2 MWh, because only 0.25 MWh are bought at 30")
p, b, s, e = store(DAY, energy=1.2)
P.answers("p-capacity", [p, 25, 50, (store(DAY, energy=1.6)[0] - p) / 0.4])
worth(DAY, [25, 25, 50, 50], energy=1.2), near(grid(DAY, energy=1.2), p), near(b[0], 0.5, 1e-7), near(s[3], 0.2, 1e-7)
near((store(DAY, energy=1.3)[0] - p) / 0.1, 25, 1e-6), near(store(DAY, energy=1.7)[0], store(DAY, energy=1.6)[0])
P.says("so capacity earns $25 per megawatt-hour, up to 1.6 MWh")

# the day that ends empty
p, b, s, e = store(DAY, start=1, refill=False)
right = store(DAY, start=1)[0]
P.answers("p-repeat", [s.sum() - 0.8 * b.sum(), right])
near(b[0], 0.25, 1e-7), near(b[1], 1, 1e-7), near(e[-1], 0, 1e-7), near(grid(DAY, start=1), right)
P.says(f"best profit of ${p:.0f}", f"${365 * p:,.0f} per year", f"or ${365 * right:,.0f} per year")

# one value and four values
v = [25, 25, 50, 50]
powers = sum(max(0.8 * w - q, 0) + max(q - w, 0) for w, q in zip(v, DAY))
capacity = 1.2 * sum(max(b - a, 0) for a, b in itertools.pairwise(v))
P.answers("p-bound", [capacity])
near(powers + capacity, 50), near(min(bound(DAY, w) for w in np.arange(0, 100, 0.25)), 60)
P.says(f"$1.2 \\cdot (50 - 25) = {capacity:.0f}$")


# the hub with a tank for heat
def hub(tank, wait=None):
    """cost and marginal cost of power and heat; variables: grid, gas of the unit, gas of the boiler, power of the pump, heat in the tank"""
    A = [[1, 0, 0.4, 0, 0, 0, -1, 0, 0, 0], [0, 1, 0, 0.4, 0, 0, 0, -1, 0, 0], [0, 0, 0.5, 0, 0.8, 0, 3, 0, -1, 0], [0, 0, 0, 0.5, 0, 0.8, 0, 3, 1, -1]]
    limit = [(0, None)] * 2 + [(0, 10)] * 2 + [(0, None)] * 2 + [(0, 2)] * 2 + [(0, tank) if wait is None else (wait, wait), (0, tank)]
    r = linprog([60, 60, 20, 20, 20, 20, 0, 0, 0, 0], A_eq=A, b_eq=[10, 10, 8, 16], bounds=limit, method="highs")
    return r.fun, r.eqlin.marginals


by_hand = [60 * (10 + 1 - 4) + 20 * 10, 60 * (10 + 2 - 4) + 20 * 10 + 20 * (16 - 5 - 6) / 0.8]      # unit at 10 MW of gas; pump at 1 and 2 MW; boiler for the rest
(alone, heat0), (shared, heat1) = hub(0), hub(5)
near(sum(by_hand), alone)
P.answers("p-tank", [alone, shared, next(w for w in np.arange(0, 5.001, 0.05) if hub(5, w)[0] < shared + 1e-6)])
near(hub(5, 4)[0], shared, 1e-6), near(hub(5, 5)[0], shared, 1e-6)
P.says(f"the hours cost ${by_hand[0]:.0f} and ${by_hand[1]:.0f}, a total of ${alone:,.0f}", f"$1{{,}}425 - 3 \\cdot 5 = {shared:,.0f}$")
for got, want in zip([*heat0[2:], *heat1[2:]], (20, 25, 25, 25)):
    near(got, want, 1e-6)

# questions: 10 dollars of wear per megawatt-hour sold; the split of the losses
p, b, s, _ = store(DAY, wear=10)
near(s[3], 0.6, 1e-7)
P.says(f"the value of stored energy falls to {(store(DAY, wear=10, gift=[1e-3, 0, 0, 0])[0] - p) / 1e-3:.0f}, and the profit falls to ${p:.0f}")
near(store(DAY, ec=0.9, ed=0.8, energy=2)[0], store(DAY, ec=0.72, ed=1, energy=1.6)[0], 1e-6)


def thresholds(price, power=1, energy=2, ec=0.8, ed=0.9):
    """the values of stored energy and the last level; the rules for charging, discharging and waiting must hold with them"""
    T, one = len(price), np.eye(len(price))
    p = np.array(price, float)
    r = linprog(np.concatenate([p, -p, np.zeros(T)]), A_eq=np.hstack([-ec * one, one / ed, one - np.eye(T, k=-1)]), b_eq=np.zeros(T), bounds=[(0, power)] * (2 * T) + [(0, energy)] * T, method="highs")
    v, (b, s, e) = -r.eqlin.marginals, np.split(r.x, 3)
    for t in range(T):
        assert (p[t] > ec * v[t] - 1e-7 or b[t] > power - 1e-7) and (p[t] < ec * v[t] + 1e-7 or b[t] < 1e-7), "charging"
        assert (p[t] < v[t] / ed + 1e-7 or s[t] > power - 1e-7) and (p[t] > v[t] / ed - 1e-7 or s[t] < 1e-7), "discharging"
        assert t == T - 1 or ((v[t + 1] < v[t] + 1e-7 or e[t] > energy - 1e-7) and (v[t + 1] > v[t] - 1e-7 or e[t] < 1e-7)), "waiting"
    return v, e[-1]


# questions: at negative prices the rules hold as well, some values are negative, and some schedules end with energy in the store
P.says("A negative price does not break them: a value can then be negative, and $E_T = E_0$ is lost")
tried = [thresholds(rng.uniform(-40, 60, 6).round(1)) for _ in range(300)]
assert sum(v.min() < -1 for v, _ in tried) > 20 and sum(last > 0.1 for _, last in tried) > 20
tried = [thresholds(rng.uniform(1, 60, 6).round(1)) for _ in range(300)]
assert min(v.min() for v, _ in tried) > -1e-7 and max(last for _, last in tried) < 1e-7           # with positive prices neither happens
P.done()
