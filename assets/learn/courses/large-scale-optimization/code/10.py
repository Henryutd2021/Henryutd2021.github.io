"""Large-Scale Optimization for Energy Systems, session 10: Ten thousand constraints you never write

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/10-lazy-constraints.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Outage factors of the island
import numpy as np
from course_tools import load
from meridia import again, lp

def factors(start, end, x):
    """PTDF for the first bus as reference, and outage factors."""
    unit = np.eye(max(*start, *end) + 1)      # one row for each bus
    A = unit[start] - unit[end]
    by_angle = A / x[:, None]                 # flows = by_angle @ angles
    H = np.zeros(A.shape)
    H[:, 1:] = by_angle[:, 1:] @ np.linalg.inv((A.T @ by_angle)[1:, 1:])
    share = H @ A.T                           # of a transfer along line k
    return H, (share - np.eye(len(x))) / (1 - np.diag(share))

bus, grid = load("island_buses"), load("island_lines")
place = {name: i for i, name in enumerate(bus["bus"])}
start = np.array([place[name] for name in grid["from"]])
end = np.array([place[name] for name in grid["to"]])
H, LODF = factors(start, end, grid["x"])      # LODF[line, lost line]
injection = np.array([377.5, 222.5, 0, 0, 0, 0]) - bus["load"]
flow = H @ injection
after = flow + LODF[:, 0] * flow[0]           # line 1 is lost
rest, _ = factors(start[1:], end[1:], grid["x"][1:])
print(f"{flow[1]:.1f} MW on line 2 before the loss of line 1")
print(f"{after[1]:.1f} MW after it, with the outage factor")
print(f"{(rest @ injection)[0]:.1f} MW in the network without line 1")

# %% An N‑1 limit is written when it is violated
def secure(cost, most, demand, H, LODF, limit, rating=1.25):
    """Least-cost dispatch; an N-1 limit is written when violated."""
    flat, log = H @ demand, []                # flows = H @ P - flat
    s = lp(cost, np.vstack([np.ones(len(cost)), -H, H]),
           np.r_[demand.sum(), -limit - flat, flat - limit], ub=most, equal=[0])
    while s.status == "optimal":
        flow = H @ s.x - flat
        after = flow[:, None] + LODF * flow   # [line, lost line]
        excess = abs(after) - rating * limit[:, None]
        l, k = np.unravel_index(excess.argmax(), excess.shape)
        log.append((s.cost, excess[l, k], l + 1, k + 1))
        if excess[l, k] < 1e-6:
            break                             # every limit holds
        row = np.sign(after[l, k]) * (H[l] + LODF[l, k] * H[k])
        s = again(s, rows=(-row, -rating * limit[l] - row @ demand))
    return s, log

island = bus["cost"], bus["pmax"], bus["load"], H, LODF, grid["limit"]
s, log = secure(*island)
for cost, excess, l, k in log:
    print(f"{cost:9,.2f} $/h", f"{excess:5.1f} MW too much on line {l}"
          f" without line {k}" if excess > 1e-6 else "  all limits hold")
print(s.x[:3], "MW from Base, Mid and Peaker")

# %% One hundred lines
n, m, rng = 50, 100, np.random.default_rng(1)
start = np.tile(np.arange(n), 2)              # a ring of 50 buses
end = (start + np.repeat([1, 7], n)) % n      # and 50 chords
H, LODF = factors(start, end, rng.uniform(0.1, 0.3, m))
demand = rng.uniform(20, 100, n)              # MW at each bus
cost = rng.uniform(10, 100, n)                # $/MWh
most = np.where(np.arange(n) % 4, 0, 400)     # 13 plants
limit = np.full(m, 100)                       # MW

s, log = secure(cost, most, demand, H, LODF, limit, 1.2)
print(f"{len(log) - 1} of {2 * m * (m - 1):,} N-1 limits written")
print(f"{log[0][0]:,.0f} $/h without N-1 limits")
print(f"{s.cost:,.0f} $/h secure, after {len(log)} solves")

rows = (H[:, None] + LODF[:, :, None] * H).reshape(-1, n)   # all pairs
rating, flat = np.repeat(1.2 * limit, m), H @ demand
full = lp(cost, np.vstack([np.ones(n), -H, H, -rows, rows]),
          np.r_[demand.sum(), -limit - flat, flat - limit,
                -rating - rows @ demand, rows @ demand - rating],
          ub=most, equal=[0])
print(f"{full.cost:,.0f} $/h with all limits written at the start")

# %% What security costs at other emergency ratings
from course_tools import chart

ratings, costs = np.arange(125, 181, 5), []   # % of the normal limits
for rating in ratings:
    s, log = secure(*island, rating / 100)
    costs.append(s.cost)
    if rating % 10 == 0:
        print(f"{s.cost:10,.2f} $/h at {rating}%, limits written:",
              len(log) - 1)
s, log = secure(*island, 1.2)
print(f"{s.status:>10} at 120%, limits written: {len(log)}")
plain = [log[0][0]] * len(ratings)     # the first solve has no N-1 limit
chart(ratings, {"Secure dispatch": costs, "Without N-1 limits": plain},
      xlabel="Emergency rating, % of the normal limit",
      ylabel="Least cost, $ per hour")
