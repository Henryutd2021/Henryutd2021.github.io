"""Optimization and Economics of Energy Systems, session 23: A new line that raises the cost

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/23-networks.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The plan of the town as a mixed-integer program
import cvxpy as cp
import numpy as np

demand = np.array([600, 300, 150])     # load of the town, MW
hours = np.array([1000, 4000, 3760])   # hours of the year
x = 0.0005                             # reactance of every line, rad/MW

def plan(line_cost, M=600):
    """Best limit of the direct line, MW; line and congestion cost, $."""
    plant1, plant3 = cp.Variable(3, nonneg=True), cp.Variable(3, nonneg=True)
    direct, angle1, angle2 = cp.Variable(3), cp.Variable(3), cp.Variable(3)
    limit, built = cp.Variable(nonneg=True), cp.Variable(boolean=True)
    path = plant1 - direct                 # balance of bus 1
    cost = line_cost * limit + hours @ (20 * plant3)     # congestion cost
    model = cp.Problem(cp.Minimize(cost), [
        plant1 + plant3 == demand, cp.abs(path) <= 300,
        path == (angle1 - angle2) / x, path == angle2 / x,   # angle3 = 0
        cp.abs(direct) <= limit, limit <= 600 * built,
        cp.abs(direct - angle1 / x) <= M * (1 - built)])
    model.solve(solver=cp.HIGHS)
    return max(0, limit.value), model.value

for line_cost in (8000, 12000, 14000, 16000):
    limit, cost = plan(line_cost)
    print(f"{limit:3.0f} MW, {cost / 1e6:.1f} M$ at ${line_cost:,} per MW")

# %% The value of one more megawatt, computed twice
def year(limit):
    """Congestion cost of the year, $, and the duals of the limit."""
    plant1 = cp.Variable(3, nonneg=True)       # plant 3 makes the rest
    direct = 2 / 3 * plant1 <= limit           # the share of the line
    cost = hours @ (20 * (demand - plant1))
    model = cp.Problem(cp.Minimize(cost), [
        plant1 <= demand, plant1 / 3 <= 300, direct])
    model.solve(solver=cp.HIGHS)
    return model.value, direct.dual_value

no_line = hours @ (20 * np.maximum(demand - 300, 0))
for limit in (150, 250, 350, 450):
    cost, dual = year(limit)                   # each dual counts its hours
    saved = cost - year(limit + 1)[0]
    print(f"{dual.sum():7,.0f} $, checked {saved:7,.0f} $ at {limit} MW")
    print(f"   {(no_line - cost) / 1e6:+.1f} M$ for the whole line")

# %% Seven missing lines of the island
from itertools import combinations
from course_tools import load

buses, grid = load("island_buses"), load("island_lines")
names, old = buses["bus"], list(zip(grid["from"], grid["to"]))
island = (0.75 * load("island_2025")["load"]).round(-1)      # peak 750 MW
level, weight = np.unique(island, return_counts=True)        # hours at each
needed = np.outer(buses["load"] / buses["load"].sum(), level)

def operate(new, line_cost=8000):
    """Least cost of the year, $, and the best limits of the new lines."""
    ends = old + new
    x = np.append(grid["x"], [0.2] * len(new)) / 100          # rad/MW
    A = np.array([[(n == i) - (n == j) for n in names] for i, j in ends])
    P, angle = cp.Variable(needed.shape, nonneg=True), cp.Variable(needed.shape)
    limit, flow = cp.Variable(len(ends)), (A / x[:, None]) @ angle
    cost = buses["cost"] @ P @ weight + line_cost * cp.sum(limit[8:])
    model = cp.Problem(cp.Minimize(cost), [
        P - needed == A.T @ flow, P <= buses["pmax"][:, None],
        limit[:8] == grid["limit"], cp.abs(flow) <= limit[:, None]])
    model.solve(solver=cp.HIGHS)
    return model.value, limit.value[8:]

none = operate([])[0]
for pair in combinations(names, 2):
    if pair not in old and pair[::-1] not in old:
        cost, best = operate([pair])
        print(f"{(none - cost) / 1e6:+.2f} M$, {best[0]:3.0f} MW,",
              " - ".join(pair))
