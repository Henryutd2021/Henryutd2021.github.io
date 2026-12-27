"""Large-Scale Optimization for Energy Systems, session 6: A bound from slopes alone

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/06-cutting-planes.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Kelley's method for any oracle
import numpy as np
from meridia import lp

def kelley(ask, lo, hi, tol):
    """Least value of a convex function from values and slopes."""
    t, best, rows, right, log = lo, np.inf, [], [], []
    while True:
        value, slope = ask(t)
        best = min(best, value)              # upper bound
        rows.append([-slope, 1])             # theta - slope*t >= ...
        right.append(value - slope*t)
        model = lp([0, 1], rows, right, lb=[lo, -np.inf], ub=[hi, np.inf])
        log.append((t, value, slope, model.cost, best))
        if best - model.cost <= tol:
            return np.array(log)
        t = model.x[0]                       # where the model is lowest

cable = lambda t: (3*t + 48/t, 3 - 48/t**2)
for t, value, slope, low, best in kelley(cable, 1, 12, tol=0.01):
    print(f"{t:5.2f}{value:7.2f}{low:9.3f}{best:8.3f}")   # value, bounds

# %% Twelve weeks of Meridia answer a query
from meridia import mini

m = mini(regions=3, weeks=12)
plan = np.array([12, 0, 0, 1, 0, 0, 8, 1, 18, 1, 0.])  # GW, see m.x_names
j = m.x_names.index("wind Plains")                     # the one we vary

def year(wind):
    """Yearly cost in M$ with this much wind, and its slope."""
    plan[j] = wind
    cost, slope = m.cx @ plan, m.cx[j]            # building
    for b in m.blocks:                            # one week each
        r = lp(b.q, b.W, b.h - b.T @ plan)
        cost += r.cost
        slope -= (b.T.T @ r.dual)[j]              # minus T'pi
    return cost, slope

log = kelley(year, 0, m.ux[j], tol=1)
t, cost, slope, low, best = log.T
print(f"{len(log)} queries, 0 to {m.ux[j]:.0f} GW")
print(f"{t[cost.argmin()]:.1f} GW: {best[-1]:,.1f} M$ a year")
print(f"no plan below {low[-1]:,.1f} M$")

# %% What five answers say about every plan
from course_tools import chart

q, value, slope = log[log[:5, 0].argsort()].T[:3]    # five queries
kinks = np.diff(slope*q - value) / np.diff(slope)    # of the model
grid = np.sort(np.r_[np.linspace(0, 30, 41), kinks[kinks < 30]])
true = np.array([year(w)[0] for w in grid])
model = np.array([max(value + slope*(w - q)) for w in grid])
gap = true - model
print(f"Largest gap {gap.max():.0f} M$ at {grid[gap.argmax()]:.1f} GW")
chart(grid, {"Yearly cost": true, "Model": model},
      xlabel="Wind in the Plains, GW", ylabel="Million $ a year")
