"""Optimization and Economics of Energy Systems, session 1: One hour, one price

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/01-one-hour.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Write the model of the hour and solve it
import cvxpy as cp       # writes models and passes them to a solver
import numpy as np

# Data: one number for each plant, in the order Base, Mid, Peaker
capacity = np.array([400, 300, 200])      # MW
running_cost = np.array([10, 40, 100])    # $ per MWh
demand = 600                              # the load D, in MW

# Decision variables: three outputs in MW, none below zero
P = cp.Variable(3, nonneg=True)

# Objective, in $ per hour: 10*P[0] + 40*P[1] + 100*P[2]
cost = running_cost @ P

# Constraints: the load is served, and no plant exceeds its capacity
constraints = [cp.sum(P) >= demand, P <= capacity]

# Put the parts together and call the solver
model = cp.Problem(cp.Minimize(cost), constraints)
model.solve(solver=cp.HIGHS)

print("status:", model.status)
print("outputs in MW:", P.value)
print(f"cost: ${model.value:,.0f} per hour")

# %% The cost of one more megawatt, by subtraction
def least_cost(demand, capacity):
    """The least cost of one hour in $, for a load and capacities in MW."""
    P = cp.Variable(3, nonneg=True)
    constraints = [cp.sum(P) >= demand, P <= capacity]
    model = cp.Problem(cp.Minimize(running_cost @ P), constraints)
    model.solve(solver=cp.HIGHS)
    return model.value

print(f"600 MW cost ${least_cost(600, capacity):,.0f}")
print(f"601 MW cost ${least_cost(601, capacity):,.0f}")

# Three sets of capacities in MW. Add a line of your own, and predict
# both numbers before you run the cell again.
fleets = {
    "as it is": [400, 300, 200],
    "Base 500 MW": [500, 300, 200],
    "Mid 200 MW": [400, 200, 200],
}
print("\n$ per MWh   average one more")
for name, fleet in fleets.items():
    now, more = least_cost(600, fleet), least_cost(601, fleet)
    print(f"{name:11s} {now / 600:7.2f} {more - now:8.2f}")

# %% Every hour of a year
from course_tools import chart, load

def hourly_costs(demand):
    """The least cost of each hour in $. One model holds all the hours."""
    P = cp.Variable((3, len(demand)), nonneg=True)   # one column per hour
    cost = running_cost @ P                          # $ in each hour
    constraints = [cp.sum(P, axis=0) >= demand]      # every hour is served
    for i in range(3):
        constraints.append(P[i] <= capacity[i])      # plant i, all hours
    model = cp.Problem(cp.Minimize(cp.sum(cost)), constraints)
    model.solve(solver=cp.HIGHS)
    return cost.value

year = load("island_2025")["load"]        # MW in each of the 8,760 hours
year = year[year < 900]                   # hours with room for 1 MW more
one_more = hourly_costs(year + 1) - hourly_costs(year)
print(f"{len(year):,} hours have room for 1 MW")
for price in running_cost:
    hours = np.isclose(one_more, price).sum()
    print(f"it costs ${price} in {hours:,} of them")

# %% Five days in June
start = 159 * 24        # Monday, 9 June, is 159 days after 1 January
days = load("island_2025")["load"][start : start + 5 * 24]      # MW
print(f"load between {days.min():.0f} and {days.max():.0f} MW")

cost = hourly_costs(days)
series = {"One more megawatt": hourly_costs(days + 1) - cost,
          "Average": cost / days}
chart(range(5 * 24), series, kind="step", ymin=0,
      xlabel="Hours from Monday, 0:00", ylabel="$ per MWh")
