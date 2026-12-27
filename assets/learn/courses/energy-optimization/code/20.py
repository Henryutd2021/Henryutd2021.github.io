"""Optimization and Economics of Energy Systems, session 20: The price of standing ready

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/20-reserves.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Both prices, checked with one more megawatt
import cvxpy as cp
import numpy as np

def cooptimize(cost, size, quick, demand, need):
    """Least-cost output and reserve: rows are plants, columns are hours."""
    shape = len(cost), len(demand)
    P, R = cp.Variable(shape, nonneg=True), cp.Variable(shape, nonneg=True)
    serve = cp.sum(P, axis=0) >= demand                   # MW in each hour
    ready = cp.sum(R, axis=0) >= need
    limits = [P + R <= np.vstack(size), R <= np.vstack(quick)]
    plan = cp.Problem(cp.Minimize(cp.sum(cost @ P)), [serve, ready, *limits])
    plan.solve(solver=cp.HIGHS)
    return plan.value, P.value, R.value, serve.dual_value, ready.dual_value

two = np.array([20, 50]), np.array([100, 100]), np.array([50, 20])   # G1, G2
cost, P, R, energy, reserve = cooptimize(*two, [150], [40])
print(f"cost {cost:,.0f} $")
print(f"prices {energy[0]:.0f} $/MWh and {reserve[0]:.0f} $/MW")
for name, p, r in zip(["G1", "G2"], P[:, 0], R[:, 0]):
    print(f"{name} makes {p:.0f} MW, holds {r:.0f} MW")
for name, demand, need in ("load", 151, 40), ("reserve", 150, 41):
    more = cooptimize(*two, [demand], [need])[0] - cost
    print(f"one more MW of {name}: {more:+.0f} $")

# %% Who holds the last megawatt, hour by hour
from course_tools import chart, load
names, quick = ["Base", "Mid", "Peaker"], np.array([160, 60, 0])     # MW
island = np.array([10, 40, 100]), np.array([400, 300, 200]), quick
day = {k: v[215*24:216*24] for k, v in load("island_2025").items()}  # 4 Aug
wind = 400 * day["wind"]                              # MW from 400 MW built
net, need = day["load"] - wind, 50 + 0.2 * wind       # 50 MW unit, wind error
cost, P, R, energy, reserve = cooptimize(*island, net, need)
part = (R > 1e-6) & (R < np.vstack(quick) - 1e-6)     # holds some, not all
last = part.argmax(axis=0)                            # holds the last megawatt
margin = energy - island[0][last]                     # gives this up, $/MWh
for price in np.unique(reserve.round(2)):
    h = np.flatnonzero(reserve.round(2) == price)
    print(f"{price:2.0f} $/MW, {len(h)} h: {names[last[h[0]]]} "
          f"gives up {margin[h[0]]:.0f}")

# %% What the requirement does to the energy price
free = cooptimize(*island, net, 0 * need)             # no reserve required
print(f"cost of the day     {cost - free[0]:+9,.0f} $")
print(f"payment for energy  {(energy - free[3]) @ day['load']:+9,.0f} $")
print(f"payment for reserve {reserve @ need:+9,.0f} $")
chart(np.arange(24), {"Reserve price": reserve,
                      "Energy price without reserve": free[3],
                      "Energy price": energy},
      kind="step", xlabel="Hour", ylabel="$/MW, $/MWh")

# %% A price for missing reserve
def scarce(demand, need=40, penalty=200):
    """Both prices when a missing megawatt of reserve costs `penalty` $."""
    cost, size, quick = two
    P, R = cp.Variable(2, nonneg=True), cp.Variable(2, nonneg=True)
    missing = cp.Variable(nonneg=True)                   # MW
    serve, ready = cp.sum(P) >= demand, cp.sum(R) + missing >= need
    plan = cp.Problem(cp.Minimize(cost @ P + penalty * missing),
                      [serve, ready, P + R <= size, R <= quick])
    plan.solve(solver=cp.HIGHS)
    return serve.dual_value, ready.dual_value

demands = np.arange(141, 200, 2)        # MW, the middle of steps of 2 MW
e, r = np.array([scarce(d) for d in demands]).T       # $/MWh and $/MW
for d in (159, 161, 181):
    i = list(demands).index(d)
    print(f"{d} MW: energy {e[i]:.0f}, reserve {r[i]:.0f}")
chart(demands - 1, {"Reserve price": r, "Energy price": e},
      kind="step", xlabel="Load, MW", ylabel="$/MW, $/MWh")
