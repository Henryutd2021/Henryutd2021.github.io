"""Optimization and Economics of Energy Systems, session 7: Every limit has a price

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/07-duality.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Solve the dispatch and its dual
import cvxpy as cp
import numpy as np

capacity = np.array([400, 300, 200])       # MW: Base, Mid, Peaker
running_cost = np.array([10, 40, 100])     # $/MWh
demand = 600                               # MW

P = cp.Variable(3, nonneg=True)            # output of each plant, MW
balance, limits = cp.sum(P) >= demand, P <= capacity
dispatch = cp.Problem(cp.Minimize(running_cost @ P), [balance, limits])
dispatch.solve(solver=cp.HIGHS)

price = cp.Variable(nonneg=True)           # $/MWh
rent = cp.Variable(3, nonneg=True)         # $/MWh for each plant
dual = cp.Problem(cp.Maximize(price*demand - rent @ capacity),
                  [price - rent <= running_cost])
dual.solve(solver=cp.HIGHS)

print(f"{dispatch.value:,.0f} $/h  least cost")
print(f"{dual.value:,.0f} $/h  highest bound")
print(f"{price.value:.0f} $/MWh energy price")
print(f"{rent.value.round() + 0} $/MWh rents")       # + 0 turns -0. into 0.

# %% Read the prices from the dispatch itself
print(f"{balance.dual_value:.0f} $/MWh, balance with >=")
print(f"{limits.dual_value.round() + 0} $/MWh, capacities")

# the same dispatch with an equation for the balance
equation = cp.sum(P) == demand
again = cp.Problem(dispatch.objective, [equation, limits])
again.solve(solver=cp.HIGHS)
print(f"{equation.dual_value:.0f} $/MWh, balance with ==")
# Predict all three lines for a load of 750 MW. Then change demand and run.

# %% Prove the least cost of a year without a solver
from course_tools import chart, load

year = load("island_2025")["load"]         # MW, hourly
year = year[year < 900]                    # hours in which a plant has room
full = np.cumsum(capacity)                 # MW at which each plant is full
output = np.clip(year[:, None] - (full - capacity), 0, capacity)
marginal = (year[:, None] >= full).sum(axis=1)     # first plant with room
hourly_price = running_cost[marginal]
rents = np.maximum(0, hourly_price[:, None] - running_cost)

cost = output @ running_cost               # $/h, merit order
bound = hourly_price*year - rents @ capacity
feasible = np.all(hourly_price[:, None] - rents <= running_cost)
print(f"{np.isclose(cost, bound).sum():,} of {len(year):,} hours: no gap")
print(f"{feasible}: all prices are feasible")
print(f"{np.sum(hourly_price*year)/1e6:.1f} M$ paid by the load")
print(f"{np.sum(cost)/1e6:.1f} M$ running cost")
print(f"{np.sum(rents @ capacity)/1e6:.1f} M$ rent")
shown = np.arange(0, len(year), 24)        # every 24th hour is enough here
chart(shown, {"Energy price": np.sort(hourly_price)[::-1][shown]},
      kind="step", refs=[(10, "running cost of Base")], ymin=0,
      xlabel="Hours, from the highest price", ylabel="$/MWh")
