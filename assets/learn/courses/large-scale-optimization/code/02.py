"""Large-Scale Optimization for Energy Systems, session 2: The best bound a price can give

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/02-duality.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Solve the primal problem and read the dual
from meridia import qp

demand = 400                           # MW, for one hour
a = [0.1, 0.025]                       # area i costs a[i]*p**2, $

# qp minimizes c'p + sum of d*p**2 / 2, so d is twice a
s = qp([0, 0], [2*a[0], 2*a[1]], [[1, 1]], [demand])

print(f"{s.x[0]:.0f} and {s.x[1]:.0f} MW, cost {s.cost:,.0f} $")
print(f"{s.dual[0]:.2f} $ for one more MWh (the dual)")

# %% Maximize the dual function, with and without convexity
from scipy.optimize import minimize_scalar

def dual(price, block=0):
    """Cost of the best answers plus the price of what is missing."""
    p1, p2 = price/(2*a[0]), price/(2*a[1])
    if block:                          # area 2: the whole block or nothing
        p2 = block if price*block > a[1]*block**2 else 0
    return a[0]*p1**2 + a[1]*p2**2 + price*(demand - p1 - p2)

plant = 400                            # MW, or nothing
on_off = min(a[0]*max(demand - p, 0)**2 + a[1]*p**2 for p in (0, plant))
print("area 2      bound $   cost $  $/MWh")
for name, block, cost in [("any output", 0, s.cost),
                          (f"0 or {plant} MW", plant, on_off)]:
    # at 2*a[0]*demand area 1 alone serves the load: no higher price helps
    top = minimize_scalar(lambda y: -dual(y, block), method="bounded",
                          bounds=(0, 2*a[0]*demand))
    print(f"{name:12}{-top.fun:7,.1f}{cost:9,.1f}{top.x:7.2f}")

# %% One price on the carbon cap of Meridia
import numpy as np
from course_tools import chart
from meridia import lp, mini, whole

# Meridia is fictional; its hourly shapes are EIA-930 data of 2025
cap = 2.0                              # million tonnes of CO2 a year
size = dict(regions=2, weeks=1, step=12)

def priced(tax, options):
    """The dual function of the cap: tax CO2, then subtract tax*cap."""
    taxed = whole(mini(**size, co2_price=tax))
    return lp(*taxed, **options).cost - tax*cap

plants = range(len(mini(**size).cx))   # columns that build something, GW
cases = {"any size": {}, "whole GW": dict(integer=plants, mip_rel_gap=0)}
taxes, curves, costs = np.arange(0, 161, 10), {}, {}
print("plants   bound M$  cost M$     $/t")
for name, options in cases.items():
    costs[name] = lp(*whole(mini(**size), cap=cap), **options).cost
    top = minimize_scalar(lambda t: -priced(t, options), bounds=(0, 400),
                          method="bounded")
    print(f"{name:9}{-top.fun:8,.1f}{costs[name]:9,.1f}{top.x:8.2f}")
    curves[name] = [priced(t, options) for t in taxes]
chart(taxes, curves, xlabel="price of CO2, $/t", ylabel="dual function, M$",
      refs=[(cost, "optimal cost, " + n) for n, cost in costs.items()])
