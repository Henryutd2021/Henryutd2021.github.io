"""Optimization and Economics of Energy Systems, session 10: Three prices from one full line

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/10-locational-prices.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Prices from the solver, each checked by one more megawatt
import cvxpy as cp
import numpy as np

def solve(H, cost, capacity, demand, limit):
    """Least cost in $ per hour, prices of the buses, shadow prices."""
    P, injection = cp.Variable(len(cost), nonneg=True), cp.Variable(len(cost))
    balance = P - injection == demand
    ahead, against = H @ injection <= limit, -H @ injection <= limit
    model = cp.Problem(cp.Minimize(cost @ P), [
        balance, cp.sum(injection) == 0, P <= capacity, ahead, against])
    model.solve(solver=cp.HIGHS)
    assert model.status == "optimal", "no dispatch serves this load"
    # For a balance in this order CVXPY returns minus the price
    return (model.value, -balance.dual_value,
            ahead.dual_value - against.dual_value)

H = np.array([[1, -1, 0], [2, 1, 0], [1, 2, 0]]) / 3    # reference bus 3
triangle = [H, np.array([10, 30, 0]), np.array([400, 400, 0])]
demand, limit = np.array([0, 0, 300]), np.array([1000, 150, 1000])  # MW
least, price, mu = solve(*triangle, demand, limit)
for bus in range(3):
    more = solve(*triangle, demand + np.eye(3)[bus], limit)[0] - least
    print(f"bus {bus + 1}: {price[bus]:.0f} $/MWh, +1 MW: {more:+.0f} $")
more = solve(*triangle, demand, limit + np.array([0, 1, 0]))[0] - least
print(f"limit: price {mu[1]:.0f}, +1 MW: {more:+.0f} $")

# %% Six prices on the island
from course_tools import chart, load

buses, grid = load("island_buses"), load("island_lines")
names = buses["bus"]
A = np.zeros((8, 6))                    # lines by buses, as in session 9
for row, (start, end) in enumerate(zip(grid["from"], grid["to"])):
    A[row, names.index(start)], A[row, names.index(end)] = 1, -1
by_angle = A / (grid["x"][:, None] / 100)       # MW per radian
rest = [0, 1, 2, 4, 5]                  # Old Town is the reference bus
H = np.zeros((8, 6))
H[:, rest] = by_angle[:, rest] @ np.linalg.inv(
    (A.T @ by_angle)[np.ix_(rest, rest)])

island = [H, buses["cost"], buses["pmax"]]
demand, limit = buses["load"], grid["limit"]
least, price, mu = solve(*island, demand, limit)
print("price   +1 MW   bus")
for bus, name in enumerate(names):
    more = solve(*island, demand + np.eye(6)[bus], limit)[0] - least
    print(f"{price[bus]:5.2f}  {more:+6.2f}   {name}")
for row in np.flatnonzero(np.abs(mu) > 0.01):
    print(f"limit: price {abs(mu[row]):.0f}, "
          f"{grid['from'][row]} - {grid['to'][row]}")
print(f"rent {np.abs(mu) @ limit:,.0f} $ per hour")

# %% The prices as the load of the island grows
share = demand / demand.sum()           # each bus keeps its share
levels = np.arange(300, 761, 10)        # load of the island in MW

# The price of a step of 10 MW is taken in its middle
prices = np.array([solve(*island, share * (level + 5), limit)[1]
                   for level in levels])
shown = ["Old Town", "Airport", "Harbor", "North Point"]
chart(levels, {name: prices[:, names.index(name)].round(2) for name in shown},
      kind="step", xlabel="Load of the island, MW", ylabel="Price, $/MWh")
print(f"highest price: ${prices.max():.0f}/MWh")
print(f"highest offer: ${max(buses['cost']):.0f}/MWh")
