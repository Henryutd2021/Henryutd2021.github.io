"""Large-Scale Optimization for Energy Systems, session 13: When raising the price is not enough

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/13-admm.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Run 3 with both bounds
import numpy as np
from course_tools import chart

demand = 400                                  # MW, for one hour
slope = np.array([0.2, 0.05])                 # marginal cost: slope * output

def exchange(rho, sweeps):
    """ADMM for the two areas, from zero, with both bounds."""
    p, price, log = np.zeros(2), 0.0, []
    for k in range(sweeps):
        for i in (0, 1):                      # area 1, then area 2
            still_open = demand - p[1 - i]
            p[i] = (price + rho * still_open) / (slope[i] + rho)
        missing = demand - p.sum()
        price += rho * missing
        profit = price**2 / slope / 2         # best answers to the price alone
        full = p * demand / p.sum()           # the outputs, scaled to the load
        plan = (slope * full**2 / 2).sum()
        log.append((demand * price - profit.sum(), plan, price, missing))
    return np.array(log)

log = exchange(0.05, 8)
print("bound $  plan $ $/MWh missing")
for bound, plan, price, missing in log[:4]:
    print(f"{bound:7,.1f} {plan:7,.1f} {price:5.1f} {missing:4.0f} MW")
chart(range(1, 9), {"Repaired plan": log[:, 1], "Lower bound": log[:, 0]},
      xlabel="Sweep", ylabel="Cost, $", refs=[(3200, "optimum")])

# %% Three regions that share the flows on their links
from meridia import lp, mini, qp, whole

m = mini(regions=3, weeks=1, step=6)          # one week, 28 periods
week = m.blocks[0]
best = lp(*whole(m)).x[:len(m.cx)]            # the best plants and links
needs = week.h - week.T @ best
rows = np.tile(m.row_names, m.periods)
cols = np.tile(m.col_names, m.periods)
flow = np.char.startswith(cols, "flow")       # every flow has two regions,
cost = np.where(flow, week.q / 2, week.q)     # and each pays half of it

parts = []                                    # all that bears a region's name
for name in m.regions:
    own, mine = [np.char.find(names, name) >= 0 for names in (cols, rows)]
    parts.append((own, week.W[mine][:, own], needs[mine]))
    print(f"{name}: {own.sum()} columns, {(own & flow).sum()} flows")

def both_bounds(prices, z):
    """The regions at the prices alone, and with the flows fixed at z."""
    low = high = 0
    for (own, W, h), price in zip(parts, prices):
        low += lp((cost + price)[own], W, h).cost
        top = np.where(flow, z, np.inf)
        high += lp(cost[own], W, h, top[own], (flow * z)[own]).cost
    return low, high

# %% The regions agree on the flows
def agree(rho, tol=0.001):
    """Consensus ADMM on the flows: sweeps, best bound, best plan."""
    pull = rho * 52 * m.step / 1000 * flow    # from $/MWh to M$ per GW
    prices, z = [0 * cost for _ in parts], 0 * cost
    k, gap, bound, plan = 0, 1, -np.inf, np.inf
    while gap > tol:
        copies = [0 * cost for _ in parts]
        for (own, W, h), price, copy in zip(parts, prices, copies):
            c = cost + price - pull * z
            copy[own] = qp(c[own], pull[own], W, h).x
        z = flow * sum(copies) / 2            # the mean of the two copies
        prices = [p + pull * (copy - z) for p, copy in zip(prices, copies)]
        low, high = both_bounds(prices, z)
        bound, plan = max(bound, low), min(plan, high)
        k, gap = k + 1, 1 - bound / plan
    return k, bound, plan

print("rho sweeps  bound M$   plan M$")
for rho in (3, 10, 30, 100):
    k, bound, plan = agree(rho)
    print(f"{rho:3} {k:6} {bound:9,.1f} {plan:9,.1f}")
print(f"one linear program: {lp(week.q, week.W, needs).cost:,.1f} M$")

# %% Three blocks, one after another
A = np.array([[1, 1, 1], [1, 1, 2], [1, 2, 2]])  # one column for each block

def in_turn(rho, sweeps):
    """Three blocks without costs and A x = 0, one after another."""
    x, price = np.ones(3), np.zeros(3)
    for k in range(sweeps):
        for i, a in enumerate(A.T):
            still_open = a * x[i] - A @ x     # what the other two leave
            x[i] = a @ (still_open + price / rho) / (a @ a)
        price -= rho * A @ x
    return abs(x).max()

print("largest |x| after 100, 200, 300")       # the solution is 0
for rho in (0.1, 1, 10):
    sizes = [f"{in_turn(rho, sweeps):6,.0f}" for sweeps in (100, 200, 300)]
    print(f"rho {rho:3}:", *sizes)
