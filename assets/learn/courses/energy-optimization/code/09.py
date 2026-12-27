"""Optimization and Economics of Energy Systems, session 9: Power does not follow the contract

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/09-power-flow.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Factors for three reference buses, one set of flows
import numpy as np

# One row per line: 1 at the bus where it starts, -1 where it ends
A = np.array([[1, -1, 0], [1, 0, -1], [0, 1, -1]])
x = np.array([0.001, 0.001, 0.001])     # reactances, rad per MW

def factors(A, x, ref):
    """MW on each line for 1 MW from each bus to the reference bus."""
    by_angle = A / x[:, None]           # flows = by_angle @ angles
    B = A.T @ by_angle                  # injections = B @ angles
    rest = [n for n in range(len(B)) if n != ref - 1]
    H = np.zeros(A.shape)
    H[:, rest] = by_angle[:, rest] @ np.linalg.inv(B[np.ix_(rest, rest)])
    return H

sales = np.array([300, 150, -450])      # MW injected at buses 1, 2, 3
print("ref bus  flows, MW    factors of line 1-3")
for ref in [1, 2, 3]:
    H = factors(A, x, ref)
    print(f"{ref:4d}   ", *(f"{f:3.0f}" for f in H @ sales),
          "  ", *(f"{h:6.3f}" for h in H[1] + 0.0))

# %% The DC optimal power flow of the triangle
import cvxpy as cp

H = factors(A, x, ref=3)
cost = np.array([10, 30, 0])            # $ per MWh
capacity = np.array([400, 400, 0])      # MW, no plant at bus 3
demand = np.array([0, 0, 300])          # MW

def dispatch(limit):
    """Least-cost outputs when line 1-3 may carry `limit` MW."""
    P = cp.Variable(3, nonneg=True)
    injection = P - demand
    flow = H @ injection
    constraints = [cp.sum(injection) == 0, P <= capacity,
                   flow[1] <= limit, flow[1] >= -limit]
    model = cp.Problem(cp.Minimize(cost @ P), constraints)
    model.solve(solver=cp.HIGHS)
    assert model.status == "optimal", "no dispatch serves this load"
    return P.value, flow.value + 0.0, model.value

print("limit  $ per hour  plants 1, 2  lines 1-2, 1-3, 2-3")
for limit in [250, 150, 120]:
    P, flow, hour = dispatch(limit)
    print(f"{limit:5d}{hour:12,.0f}{P[0]:8.0f}{P[1]:5.0f}"
          f"{flow[0]:10.0f}{flow[1]:5.0f}{flow[2]:5.0f}")

# %% Two ways to the same flows on the island
from course_tools import chart, load

buses, grid = load("island_buses"), load("island_lines")
names, limit = buses["bus"], grid["limit"]
x = grid["x"] / 100                     # rad per MW
A = np.zeros((8, 6))
for row, (start, end) in enumerate(zip(grid["from"], grid["to"])):
    A[row, names.index(start)], A[row, names.index(end)] = 1, -1

# Cheapest first, without the network: Base 400 MW, Mid 200 MW
injection = np.array([400, 200, 0, 0, 0, 0]) - buses["load"]

# First way: the balances give the angles, the angles give the flows
B = A.T @ (A / x[:, None])
rest = [0, 1, 2, 4, 5]                  # all but Old Town, bus 4
angle = np.zeros(6)
angle[rest] = np.linalg.solve(B[np.ix_(rest, rest)], injection[rest])
flow = A @ angle / x

# Second way: the factors, here with Old Town as the reference bus
H = factors(A, x, ref=4)
print(f"largest difference {np.abs(H @ injection - flow).max():.6f} MW")
for start, end, f, most in zip(grid["from"], grid["to"], flow, limit):
    note = ", above the limit" if abs(f) > most else ""
    print(f"{f:3.0f} of {most:.0f} MW  {start} - {end}{note}")

# %% What one line's limit costs the island
def island(limit):
    """Outputs in MW and least cost of the hour in $."""
    P = cp.Variable(6, nonneg=True)
    injection = P - buses["load"]
    flow = H @ injection
    constraints = [cp.sum(injection) == 0, P <= buses["pmax"],
                   flow <= limit, flow >= -limit]
    model = cp.Problem(cp.Minimize(buses["cost"] @ P), constraints)
    model.solve(solver=cp.HIGHS)
    return P.value, model.value

P, hour = island(limit)
print(f"${hour:,.0f} per hour: Base {P[0]:.1f} MW, Mid {P[1]:.1f} MW")
print(f"${island(limit + 1000)[1]:,.0f} per hour without line limits")

# Line North Point - Old Town, the second row, from 55 to 140 MW
widths, costs = np.arange(55, 141, 5), []
for width in widths:
    changed = limit.copy()
    changed[1] = width
    costs.append(island(changed)[1])
chart(widths, {"Least cost": costs}, ylabel="$ per hour",
      xlabel="Limit of the line North Point - Old Town, MW")
