"""Optimization and Economics of Energy Systems, session 8: How far can you trust a shadow price?

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/08-shadow-prices.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Two hours, and one megawatt more
import cvxpy as cp
import numpy as np

def two_hours(load_1, ramp=50):
    """Least cost of both hours in $, and their prices in $/MWh."""
    P = cp.Variable((2, 2), nonneg=True)         # MW: plant, hour
    balance = cp.sum(P, axis=0) == np.array([load_1, 200])
    change = P[0, 1] - P[0, 0]                   # of G1, MW
    problem = cp.Problem(cp.Minimize(cp.sum(np.array([10, 50]) @ P)),
                         [balance, change <= ramp, -change <= ramp])
    problem.solve(solver=cp.HIGHS)
    return problem.value, -balance.dual_value    # minus: see session 7

first = 100                                      # MW, load of hour 1
cost, price = two_hours(first)
print(f"{cost:,.0f} $ for both hours")
print(f"{price[0]:.0f} $/MWh, price of hour 1")
print(f"{price[1]:.0f} $/MWh, price of hour 2")
print(f"{two_hours(first + 1)[0] - cost:.0f} $ for one more MW in hour 1")
# Predict all four lines for first = 300. Then change it and run.

# %% Sweep the load of hour 1
from course_tools import chart

at_150 = two_hours(150)[0]
print(f"{two_hours(151)[0] - at_150:.0f} $ for one more MW at 150 MW")
print(f"{two_hours(149)[0] - at_150:.0f} $ for one MW less")
loads = np.arange(0, 360, 10)                              # MW, in steps
prices = np.array([two_hours(d + 5)[1] for d in loads])    # between the kinks
chart(loads, {"Hour 1": prices[:, 0], "Hour 2": prices[:, 1]}, kind="step",
      xlabel="Load of hour 1, MW", ylabel="$/MWh")
# Print two_hours(150)[1]. Are these the only optimal prices at 150 MW?

# %% A day with two negative prices
from course_tools import load

capacity = np.array([400, 300, 200])             # MW: Base, Mid, Peaker
running_cost = np.array([10, 40, 100])           # $/MWh
day = load("island_2025")["load"].reshape(365, 24)[343]    # 10 December, MW

def least_cost(loads, steady_base):
    """Least cost of the day in $, and the hourly prices in $/MWh."""
    P = cp.Variable((3, 24), nonneg=True)        # MW: plant, hour
    balance = cp.sum(P, axis=0) == loads
    limits = [P <= capacity[:, None], cp.abs(cp.diff(P[1])) <= 25]
    if steady_base:
        limits.append(cp.diff(P[0]) == 0)
    problem = cp.Problem(cp.Minimize(running_cost @ cp.sum(P, axis=1)),
                         [balance] + limits)
    problem.solve(solver=cp.HIGHS)
    return problem.value, -balance.dual_value

cost, price = least_cost(day, steady_base=True)
for hour in np.flatnonzero(price < 0):
    print(f"{price[hour]:.0f} $/MWh from {hour}:00 to {hour + 1}:00")
easier, other = least_cost(day, steady_base=False)
print(f"{cost - easier:,.0f} $ less if Base may follow")
print(f"{other.min():.0f} $/MWh, the lowest price then")
chart(np.arange(24), {"Price": price}, kind="step",
      xlabel="Hour of the day", ylabel="$/MWh")
