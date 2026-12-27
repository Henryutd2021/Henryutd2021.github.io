"""Optimization and Economics of Energy Systems, session 21: Build until nobody earns extra

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/21-capacity-expansion.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The planning problem, solved for the toy year
import cvxpy as cp
import numpy as np

fixed = np.array([339e3, 159e3, 99e3])   # Base, Mid, Peaker: $ per MW-yr
running = np.array([10, 40, 100])        # $ per MWh

def plan(load, lost=10_000):
    """The least-cost plan of a year, with the prices of every hour."""
    hours = len(load)
    K = cp.Variable(3, nonneg=True)             # capacity, MW
    P = cp.Variable((3, hours), nonneg=True)    # output, MW
    S = cp.Variable(hours, nonneg=True)         # load not served, MW
    balance = cp.sum(P, axis=0) + S >= load     # >= gives a price >= 0
    limits = [P[i] <= K[i] for i in range(3)]
    cost = fixed @ K + cp.sum(running @ P) + lost * cp.sum(S)
    cp.Problem(cp.Minimize(cost), [balance] + limits).solve(solver=cp.HIGHS)
    mu = np.array([row.dual_value for row in limits])
    return cost.value, K.value, S.value, balance.dual_value, mu

toy = 1000 - 0.05 * np.arange(1, 8761)          # MW, highest hour first
cost, K, S, price, mu = plan(toy)
for p in (10_000, 100, 40, 10):
    print(f"{np.isclose(price, p).sum():5,} hours at ${p:,}/MWh")

# %% Zero profit in the island's year, hour by hour
from course_tools import chart, load

name = ["Base", "Mid", "Peaker"]
year = load("island_2025")["load"]              # MW in 8,760 hours
cost, K, S, price, mu = plan(year)
print(f"Base {K[0]:.0f} MW, Mid and Peaker together {K[1] + K[2]:.0f} MW, "
      f"{S.sum():.0f} MWh not served")
print(f"average price ${price @ year / year.sum():.2f}/MWh, "
      f"average cost ${cost / year.sum():.2f}/MWh")

# The theorem says more than a sum: in every single hour the price of a
# capacity limit, mu, is the margin of that hour.
print("\n$ per MW    margin  fixed cost  largest gap in an hour")
for i in range(3):
    margin = np.maximum(price - running[i], 0)
    gap = np.abs(margin - mu[i]).max()
    print(f"{name[i]:8s} {margin.sum():9,.0f} {fixed[i]:11,.0f} {gap:23.2f}")

# %% When the money comes in
# In a tie the solver may split a price unevenly over hours with equal
# load. Their mean is an optimal price too, and it is the same for all.
fair = price.copy()
for level in np.unique(year):
    fair[year == level] = price[year == level].mean()

collected = {}
for i in range(3):
    margin = np.maximum(fair - running[i], 0) / 1000        # k$ per MW
    collected[name[i]] = np.cumsum(margin)[23::24]          # after each day
chart(range(1, 366), collected, xlabel="Day of the year",
      ylabel="Collected, k$ per MW")

days = np.unique(np.nonzero(fair > 101)[0] // 24)
print("days on which the price rises above $100:")
print(np.datetime64("2025-01-01") + days)

# %% A lower price and a longer shortage
# Investors who can earn at most `top` build the plan of a system in which
# lost load is worth `top`. The customers still lose $10,000 per MWh.
print("highest  hours of    MWh not  average  total cost")
print("  price  shortage     served    price   million $")
for top in (10_000, 5_000, 2_000, 500):
    cost, K, S, price, mu = plan(year, lost=top)
    short = (S > 1e-6).sum()
    average = price @ year / year.sum()
    true_cost = (cost + (10_000 - top) * S.sum()) / 1e6
    print(f"{top:7,} {short:9} {S.sum():10,.0f} {average:8.2f} "
          f"{true_cost:11.1f}")
