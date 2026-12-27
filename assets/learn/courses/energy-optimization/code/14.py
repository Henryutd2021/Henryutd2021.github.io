"""Optimization and Economics of Energy Systems, session 14: Offer day

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/14-markets.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Clear the market and split the surplus
import cvxpy as cp
import numpy as np

cost = np.array([10, 40, 100])           # Base, Mid, Peaker, $/MWh
size = np.array([400, 300, 200])         # MW
bid = np.array([10_000, 60, 30])         # $/MWh
wanted = np.array([500, 150, 100])       # MW

def clear(offer, size):
    P = cp.Variable(len(offer), nonneg=True)
    D = cp.Variable(len(bid), nonneg=True)
    balance = cp.sum(P) >= cp.sum(D)     # written so that its price is >= 0
    welfare = cp.Maximize(bid @ D - offer @ P)
    auction = cp.Problem(welfare, [balance, P <= size, D <= wanted])
    auction.solve(solver=cp.HIGHS)
    return P.value, D.value, float(balance.dual_value)

P, D, price = clear(cost, size)          # every owner offers its cost
print(f"clearing price {price:.0f} $/MWh, the cost of one more MW of load")
print(f"the load pays    {price * D.sum():9,.0f} $")
print(f"production costs {cost @ P:9,.0f} $")
print(f"producer surplus {(price - cost) @ P:9,.0f} $")
print(f"consumer surplus {(bid - price) @ D:9,.0f} $")

# %% Profit against offer: an owner of one, four or eight units
from course_tools import chart

def profit(offer, units):
    """k$ for an owner of `units` units of Base; all others ask their cost"""
    mine, rest = 50 * units, 400 - 50 * units
    P, D, price = clear([offer, 10, 40, 100], [mine, rest, 300, 200])
    return (price - 10) * P[0] / 1000

offers = np.arange(1.99, 106, 2)         # never exactly 40, 60 or 100
curves = {f"{n} of 8 units": [profit(b, n) for b in offers] for n in (8, 4, 1)}
names = [(offers[1], y[1], name) for name, y in curves.items()]   # labels
chart(offers, curves, marks=names, xlabel="Offer, $/MWh", ylabel="Profit, k$")

# %% Would anybody prefer another quantity at this price?
P, D, price = clear(cost, size)
names = ["Base", "Mid", "Peaker", "Firm load", "Flexible 1", "Flexible 2"]
margin = np.append(price - cost, bid - price)     # $/MWh, sellers then buyers
limit = np.append(size, wanted)                   # MW
quantity = np.append(P, D)                        # MW, as cleared
gain = margin * quantity / 1000 + 0.0             # k$; + 0.0 turns -0 into 0
best = np.maximum(margin, 0) * limit / 1000       # k$, over all quantities
print("            MW gain k$ best k$")
for name, q, g, b in zip(names, quantity, gain, best):
    print(f"{name:10s} {q:3.0f} {g:7,.0f} {b:7,.0f}")
