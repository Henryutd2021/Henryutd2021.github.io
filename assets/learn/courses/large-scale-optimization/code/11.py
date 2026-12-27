"""Large-Scale Optimization for Energy Systems, session 11: The price that clears nothing

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/11-lagrangian-relaxation.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One unit plans its own day
import numpy as np

def own_day(unit, price):
    """Best profit and output of a unit, from the last hour backward."""
    size, least, run, noload, start, up, down = unit
    T, output = len(price), np.where(price > run, size, least)
    earned = np.append(0, np.cumsum((price - run) * output - noload))
    best = [(0, np.zeros(T))] * (T + 1)        # best plan from hour t on
    for t in reversed(range(T)):
        best[t] = best[t + 1]                  # stay off in hour t, or
        for e in range(min(t + int(up), T), T + 1):     # run from t to e
            value, day = best[min(e + int(down), T)]
            value = value + earned[e] - earned[t] - start
            if value > best[t][0]:
                best[t] = value, np.r_[day[:t], output[t:e], day[e:]]
    return best[0]

# MW at most and at least, $/MWh, $ per hour on, $ per start, hours on, off
toy = np.array([[100, 0, 30, 0, 0, 1, 1], [100, 0, 10, 1200, 0, 1, 1]])
for price in (20, 25, 35):
    (p1, g1), (p2, g2) = [own_day(unit, np.array([price])) for unit in toy]
    print(f"{price} $/MWh: G1 {g1[0]:3.0f} MW, G2 {g2[0]:3.0f} MW,",
          f"profits {p1:,.0f} and {p2:,.0f} $")

# %% The subgradient method, with the repair
def serve(units, demand, days):
    """Cost of the answers after a repair, infinite if it fails."""
    size, least, run, noload, start, up, down = units.T
    on = days > 0                           # on where the output is positive
    for i in np.flatnonzero(np.maximum(up, down) == 1):
        on[i] |= size @ on < demand         # quick units join while short
    P = least[:, None] * on
    for i in np.argsort(run):               # the cheapest units fill up first
        short = demand - P.sum(axis=0)
        P[i] += np.clip(short, 0, (size[i] - least[i]) * on[i])
    starts = np.diff(on * 1, prepend=0) > 0
    cost = (run @ P + noload @ on + start @ starts).sum()
    return cost if np.all(P.sum(axis=0) > demand - 1e-6) else np.inf

def price_loop(units, demand, price, step, rounds):
    """The subgradient method: price, bound and schedule of every round."""
    log = []
    for k in range(1, rounds + 1):
        profit, days = zip(*[own_day(unit, price) for unit in units])
        bound = price @ demand - sum(profit)
        log.append((price, bound, serve(units, demand, np.array(days))))
        price = np.maximum(0, price + step / k * (demand - sum(days)))
    return log

demand, first = np.array([80]), np.array([16])             # MW, $/MWh
print(" $/MWh   bound, $  schedule, $")
for price, bound, cost in price_loop(toy, demand, first, 0.1, 7):
    print(f"{price[0]:6.3f} {bound:10,.0f} {cost:12,.0f}")

# %% Prices for a day of Meridian Island
from course_tools import chart, load
fleet, year = load("island_units"), load("island_2025")
units = np.array([fleet[k] for k in ("pmax", "pmin", "cost", "noload",
                                     "start", "up", "down")]).T
demand = year["load"][257 * 24:258 * 24]  # MW, 15 September; the units have 900
log = price_loop(units, demand, np.full(24, 50.0), 0.2, 100)
bounds = np.maximum.accumulate([bound for _, bound, _ in log])
costs = np.minimum.accumulate([cost for _, _, cost in log])
print(f"{bounds[-1]:,.0f} to {costs[-1]:,.0f} $ after 100 rounds")
chart(range(10, 101), {"Best schedule": costs[9:], "Best bound": bounds[9:]},
      xlabel="Round", ylabel="Dollars")

# %% One linear program for the best price
from scipy.linalg import block_diag
from meridia import lp

T, n = 24, len(units)
I, O = np.eye(T), np.zeros((T, T))
last = lambda h: np.tri(T) - np.tri(T, k=-int(h))       # sums over h hours
rows = [np.block([[-I, size * I, O], [I, -least * I, O],         # limits
                  [O, np.eye(T, k=-1) - I, I],                   # starts
                  [O, I, -last(up)],                             # time on
                  [O, -np.eye(T, k=-int(down)), -last(down)]])   # time off
        for size, least, _, _, _, up, down in units]
A = np.vstack([np.tile(np.hstack([I, O, O]), n), block_diag(*rows)])
b = np.append(demand, np.tile(np.repeat([0, 0, 0, 0, -1], T), n))
c = np.repeat(units[:, 2:5], T)              # of output, on and start
top = np.tile(np.repeat([np.inf, 1, 1], T), n)
hull, exact = lp(c, A, b, top), lp(c, A, b, top, integer=top == 1)

best = hull.dual[:T]                         # convex-hull prices, $/MWh
bound = best @ demand - sum(own_day(unit, best)[0] for unit in units)
print(f"{bounds[-1]:,.0f} $  best bound after 100 rounds")
print(f"{hull.cost:,.0f} $  LP over the convex hulls")
print(f"{bound:,.0f} $  bound at its prices")
print(f"{exact.cost:,.0f} $  optimal schedule")
