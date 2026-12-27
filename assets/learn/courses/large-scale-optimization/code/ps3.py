"""Large-Scale Optimization for Energy Systems, Problem set 3: formulations, lazy constraints, Lagrangian relaxation and column generation

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/ps3.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import numpy as np
from course_tools import load
from meridia import again, lp


def factors(start, end, x):
    """PTDF and outage factors, as in session 10."""
    unit = np.eye(max(*start, *end) + 1)      # one row for each bus
    A = unit[start] - unit[end]
    by_angle = A / x[:, None]
    H = np.zeros(A.shape)
    H[:, 1:] = by_angle[:, 1:] @ np.linalg.inv((A.T @ by_angle)[1:, 1:])
    share = H @ A.T
    return H, (share - np.eye(len(x))) / (1 - np.diag(share))


def losses(P, demand, H, LODF):
    """Flow on each line (row) after the loss of each line (column)."""
    flow = H @ (P - demand)
    return flow[:, None] + LODF * flow


def secure_from(safe, cost, most, demand, H, LODF, limit, rating):
    """Bounds on the least cost of a secure dispatch, and the best one
    that was found. The dispatch `safe` is secure."""
    flat, lower, upper = H @ demand, -np.inf, cost @ safe
    s = lp(cost, np.vstack([np.ones(len(cost)), -H, H]),
           np.r_[demand.sum(), -limit - flat, flat - limit],
           ub=most, equal=[0])
    for k in range(1, 31):
        here = losses(safe, demand, H, LODF)
        goal = losses(s.x, demand, H, LODF)
        # 1. What does s.cost prove?
        # 2. How far can safe move toward s.x? Which limit stops it?
        #    A flow that changes by less than 1e-6 MW stops nothing.
        # 3. Move safe. Print both bounds, the gap in % of upper, the limit.
        # 4. Stop, or write the limit. For line l after the loss of j:
        #    s = again(s, rows=(-row, -rating*limit[l] - row @ demand))
        #    with row = H[l] + LODF[l, j]*H[j], or minus this sum.
    return lower, upper, safe


# The tests. You do not need to change anything below this line.
bus, grid = load("island_buses"), load("island_lines")
place = {name: i for i, name in enumerate(bus["bus"])}
start, end = [np.array([place[name] for name in grid[side]])
              for side in ("from", "to")]
island = (bus["cost"], bus["pmax"], bus["load"],
          *factors(start, end, grid["x"]), grid["limit"], 1.25)
running = np.array([240, 160, 200, 0, 0, 0])   # Base, Mid, Peaker, MW

n, rng = 50, np.random.default_rng(1)          # the grid of session 10
start = np.tile(np.arange(n), 2)
end = (start + np.repeat([1, 7], n)) % n
net = factors(start, end, rng.uniform(0.1, 0.3, 2*n))
demand, cost = rng.uniform(20, 100, n), rng.uniform(10, 100, n)
most = np.where(np.arange(n) % 4, 0, 400)
large = (cost, most, demand, *net, np.full(2*n, 100), 1.2)
equal = demand.sum() / most.sum() * most       # the same share each

tests = [("the island", running, island, 28162.50),
         ("one hundred lines", equal, large, 115109.81)]
for what, first, system, least in tests:
    lower, upper, plan = secure_from(first, *system)
    *_, demand, H, LODF, limit, rating = system
    after = abs(losses(plan, demand, H, LODF))
    excess = (after - rating * limit[:, None]).max()
    if max(abs(lower - least), abs(upper - least), excess) > 0.01:
        print(f"Not yet: {what}. Both bounds should be {least:,.2f}.")
        print(f"lower {lower:,.2f}, upper {upper:,.2f}")
        print(f"largest flow beyond its rating: {excess:.2f} MW")
        break
else:  # no break: both tests were passed
    print("Both tests are passed. Go on with (c).")
