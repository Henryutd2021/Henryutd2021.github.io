"""Optimization and Economics of Energy Systems, session 17: On, off and the big M

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/17-integers.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Bound and optimum for several values of M
import cvxpy as cp

def one_hour(demand, M, relax=False):
    """Units A and B: cost in $ and the value of the on-off variable."""
    A = cp.Variable(nonneg=True)                    # MW
    B = cp.Variable(nonneg=True)                    # MW
    on = cp.Variable(nonneg=True) if relax else cp.Variable(boolean=True)
    rules = [A + B == demand, A <= 100, B <= 200,
             B >= 60 * on, B <= M * on, on <= 1]
    model = cp.Problem(cp.Minimize(50 * A + 20 * B + 1000 * on), rules)
    model.solve(solver=cp.HIGHS)
    # no value of u if there is no plan; abs: no "-0.00"
    return model.value, float("nan") if on.value is None else abs(on.value)

print("bound integer  load     M     u")
for demand, M in [(70, 1000), (70, 200), (70, 70), (70, 60),
                  (30, 1000), (30, 200), (30, 30)]:
    bound, share = one_hour(demand, M, relax=True)
    optimum, _ = one_hour(demand, M)
    print(f"{bound:5,.0f}  {optimum:6,.0f}  {demand:4d} {M:5,d}  {share:4.2f}")

# %% Five units, two values of M, and rounding
import numpy as np
from course_tools import chart, load

units = load("island_units")
five = slice(2, 7)                                  # M1 to M4 and P1
low, high = units["pmin"][five], units["pmax"][five]            # MW
cost, fixed = units["cost"][five], units["noload"][five]        # $/MWh, $/h

def fleet(demand, M, relax=False, states=None):
    """Least cost of one hour in $, and the on-off variables."""
    P = cp.Variable(5, nonneg=True)                 # MW
    on = cp.Variable(5, nonneg=True) if relax else cp.Variable(5, boolean=True)
    rules = [cp.sum(P) == demand, P <= high, on <= 1,
             P >= cp.multiply(low, on), P <= cp.multiply(M, on)]
    if states is not None:                          # on or off is given
        rules.append(on == states)
    model = cp.Problem(cp.Minimize(cost @ P + fixed @ on), rules)
    model.solve(solver=cp.HIGHS)
    return model.value, on.value                    # inf: no plan exists

demands = np.arange(22, 360, 10)                    # MW
optimum = np.array([fleet(d, high)[0] for d in demands])
gap = {}
print(f"rounded plans at {len(demands)} loads")
print("feasible optimal  M")
for name, M in [("own limit", high), ("1,000", 1000)]:
    relaxed = [fleet(d, M, relax=True) for d in demands]
    plans = np.array([fleet(d, M, states=np.round(on))[0]
                      for d, (_, on) in zip(demands, relaxed)])
    gap[f"M = {name}"] = optimum - np.array([bound for bound, _ in relaxed])
    feasible, best = np.isfinite(plans), plans < optimum + 0.01
    print(f"{feasible.sum():8d} {best.sum():7d}  {name}")
chart(demands, gap, kind="line", ymin=0, xlabel="Load, MW",
      ylabel="Optimum minus bound, $")
