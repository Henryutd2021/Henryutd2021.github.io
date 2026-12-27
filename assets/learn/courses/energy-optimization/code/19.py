"""Optimization and Economics of Energy Systems, session 19: When the price does not cover the start

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/19-unit-commitment.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Find the schedule of the example
import cvxpy as cp
import numpy as np

def commit(units, D):
    """The least-cost schedule for the loads D; ramp limits are left out."""
    N, T = len(units["cost"]), len(D)
    P, u = cp.Variable((N, T)), cp.Variable((N, T), boolean=True)
    v, w = cp.Variable((N, T), nonneg=True), cp.Variable((N, T), nonneg=True)
    last = cp.hstack([np.vstack(units["before"]), u[:, :-1]])   # an hour ago
    rules = [cp.sum(P, axis=0) == D, v - w == u - last]    # starts and stops
    for i in range(N):
        up, down = int(units["up"][i]), int(units["down"][i])
        rules += [P[i] >= units["pmin"][i]*u[i], P[i] <= units["pmax"][i]*u[i]]
        for t in range(T):
            rules += [cp.sum(v[i, max(0, t+1-up):t+1]) <= u[i, t],
                      cp.sum(w[i, max(0, t+1-down):t+1]) <= 1 - u[i, t]]
    cost = units["cost"] @ P + units["noload"] @ u + units["start"] @ v
    plan = cp.Problem(cp.Minimize(cp.sum(cost)), rules)
    plan.solve(solver=cp.HIGHS, mip_rel_gap=0)             # a proven optimum
    if u.value is None:
        raise ValueError("no schedule serves this load")
    return np.round(u.value), plan.value

two = dict(cost=[50, 20], noload=[0, 1000], start=[0, 500], pmin=[0, 60],
           pmax=[100, 200], up=[1, 1], down=[1, 1], before=[0, 0])
D = np.array([30, 70, 150])                                # MW
on, cost = commit(two, D)
print(f"unit B is on in hours {np.flatnonzero(on[1]) + 1}, cost {cost:,.0f} $")

# %% Fix the commitment, solve again, read the prices
def settle(units, D, on):
    """Prices with the commitment fixed, and the profit of each unit."""
    P = cp.Variable(on.shape)
    balance = cp.sum(P, axis=0) == D
    low, high = np.vstack(units["pmin"])*on, np.vstack(units["pmax"])*on
    energy = cp.sum(units["cost"] @ P)
    fixed = cp.Problem(cp.Minimize(energy), [balance, P >= low, P <= high])
    fixed.solve(solver=cp.HIGHS)
    price = -balance.dual_value       # cvxpy gives minus the price for a row ==
    starts = np.diff(on, prepend=np.vstack(units["before"])) > 0
    cost = (units["cost"]*P.value.sum(axis=1) + units["noload"]*on.sum(axis=1)
            + units["start"]*starts.sum(axis=1))
    return price, P.value @ price - cost

price, profit = settle(two, D, on)
print("prices", price.round(2), "$/MWh")
for name, x in zip("AB", profit):
    print(f"unit {name}: profit {round(x):,} $, "
          f"make-whole payment {round(max(0, -x)):,} $")

# %% The island's ten units on two days
from course_tools import chart, load
fleet = load("island_units")   # Base: B1, B2; Mid: M1 to M4; Peaker: P1 to P4
fleet["before"] = [1]*6 + [0]*4     # on or off at midnight, for a long time
year = load("island_2025")["load"].reshape(365, 24)
bars = {}
for name, D in {"1 September": year[243], "5 October": year[277]}.items():
    price, profit = settle(fleet, D, commit(fleet, D)[0])
    bars[name] = profit[2:]/1000
    print(f"{name}: top price {price.max():.0f} $/MWh, the load pays "
          f"{price @ D:,.0f} $ and {-profit[profit < 0].sum():,.0f} $ on top")
chart(fleet["unit"][2:], bars, kind="bar", ylabel="Profit, k$")

# %% Two schedules with almost the same cost
D = year[277]                                   # 5 October again
rest = {name: np.delete(column, 6) for name, column in fleet.items()}
table = {}
for title, units in {"all units": fleet, "without P1": rest}.items():
    on, cost = commit(units, D)
    price, profit = settle(units, D, on)
    table[title] = cost, price @ D
    print(f"{title:11s} cost {cost:,.0f} $, the load pays {price @ D:,.0f} $, "
          f"top price {price.max():.0f} $/MWh")
(cost, pays), (cost2, pays2) = table.values()
print(f"cost {100*(cost2/cost - 1):.3f} percent higher, "
      f"energy payments {100*(pays2/pays - 1):.1f} percent higher")
