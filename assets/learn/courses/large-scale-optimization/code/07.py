"""Large-Scale Optimization for Energy Systems, session 7: Cuts from an operator who cannot build

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/07-benders.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The operator: one block replies to one plan
import numpy as np
from types import SimpleNamespace
from meridia import again, lp

def reply(b, x):
    """Cost of block b under plan x, and its cut: slope, constant."""
    need = b.h - b.T @ x                      # what the plan leaves to meet
    r = again(b.last, b=need) if hasattr(b, "last") else lp(b.q, b.W, need)
    b.last = r                                # the next solve starts here
    if r.status == "optimal":
        return r.cost, b.T.T @ r.dual, b.h @ r.dual    # extreme point
    return np.inf, b.T.T @ r.ray, b.h @ r.ray          # extreme ray

toy = SimpleNamespace(q=np.array([10, 40]),            # $/MWh
                      W=np.array([[1, 1], [-1, 0], [0, -1]]),
                      T=np.array([[0], [1], [0]]), h=np.array([90, 0, -60]))
print(" MW     $  cut")
for x in (0, 30, 60, 120):
    cost, slope, const = reply(toy, np.array([x]))
    left = "theta" if cost < np.inf else "    0"
    print(f"{x:3}{cost:6,.0f}  {left} >= {const:5,.0f} - {slope[0]:2.0f}x")

# %% The planner: the master problem and both bounds
def benders(c, limit, blocks, tol=1e-6):
    n, B = len(c), len(blocks)
    master = lp(np.r_[c, np.ones(B)], np.zeros((0, n + B)), [],
                np.r_[limit, np.full(B, np.inf)])  # theta >= 0, cut of pi = 0
    best, log = np.inf, []
    while True:
        x, low = master.x[:n], master.cost         # plan, lower bound
        replies = [reply(b, x) for b in blocks]
        cost = c @ x + sum(r[0] for r in replies)
        best = min(best, cost)                     # best, not latest
        log.append((x, low, cost, best))
        if best - low <= tol * low:
            return log
        rows = [np.r_[slope, (q < np.inf) * (np.arange(B) == i)]
                for i, (q, slope, _) in enumerate(replies)]
        master = again(master, rows=(np.array(rows), [r[2] for r in replies]))

print("round plan  lower   cost  upper")
for k, row in enumerate(benders(np.array([25]), [np.inf], [toy]), 1):
    x, low, cost, best = row
    print(f"{k:5}{x[0]:5.0f}{low:7,.0f}{cost:7,.0f}{best:7,.0f}")

# %% Meridia with and without load shedding
from meridia import mini, whole

runs = {}
for shed in (True, False):
    m = mini(regions=3, weeks=12, shed=shed)
    runs[shed] = benders(m.cx, m.ux, m.blocks)
    low, cost, best = np.array([row[1:] for row in runs[shed]]).T
    print("Load shedding", "allowed" if shed else "not allowed")
    print(f"  {len(cost)} rounds, {np.isinf(cost).sum()} infeasible plans")
    print(f"  bounds {low[-1]:,.1f}, {best[-1]:,.1f} M$/yr")
    print(f"  whole model {lp(*whole(m)).cost:,.1f} M$/yr")

# %% What the trial plans cost
from course_tools import chart

low, cost, best = np.array([row[1:] for row in runs[True]]).T
worse = (cost[1:] > best[:-1]).sum()
print(f"{worse} of {len(cost)} plans cost more than the best one before")
cost[cost > 20_000] = np.nan        # the first plans shed a lot of load
best[best > 20_000] = np.nan
chart(range(1, len(cost) + 1),
      {"Lower bound": low, "Cost of the trial plan": cost,
       "Upper bound": best}, xlabel="Round", ylabel="Million $ a year")
