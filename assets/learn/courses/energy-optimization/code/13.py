"""Optimization and Economics of Energy Systems, session 13: A whole fleet on one price knob

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/13-quadratic-programs.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The lambda search in code
import numpy as np

def outputs(price, c, q, top):
    """Each unit runs until c + q P reaches the price, or to a limit (MW)."""
    return np.clip((price - c) / q, 0, top)

def lambda_search(demand, c, q, top, high=60, within=0.01):
    assert 0 < demand < sum(top), "the units cannot serve this load"
    low, calls = 0, []
    while not calls or abs(total - demand) > within:
        price = (low + high) / 2                    # call the midpoint
        total = outputs(price, c, q, top).sum()     # the units answer
        low, high = (price, high) if total < demand else (low, price)
        calls.append(price)
    return price, calls

c, q = np.array([10, 16]), np.array([0.1, 0.05])    # plants 1 and 2
for limit in (400, 120):                            # of plant 2, MW
    price, calls = lambda_search(300, c, q, [400, limit])
    P = outputs(price, c, q, [400, limit])
    print(f"{price:.2f} $/MWh, outputs {P.round(1)} MW")
    print(f"  {len(calls)} calls:", *np.round(calls[:6], 2), "...")

# %% Ten units, 24 hours, 24 prices
import cvxpy as cp
from course_tools import chart, load

fleet = load("island_units")                        # ten units
top, running = fleet["pmax"], fleet["cost"]         # MW, $/MWh
c, q = 0.9 * running, 0.2 * running / top           # marginal cost c + q P
first = 24 * 133                                    # 14 May, 0:00
demand = load("island_2025")["load"][first : first + 24]          # MW

P = cp.Variable((10, 24), nonneg=True)              # MW, units by hours
cost = c @ cp.sum(P, axis=1) + q @ cp.sum(cp.square(P), axis=1) / 2
balance = cp.sum(P, axis=0) >= demand
model = cp.Problem(cp.Minimize(cost), [balance, P <= top[:, None]])
model.solve(solver=cp.CLARABEL)

price = balance.dual_value                          # $/MWh in each hour
gap = price - (c[:, None] + q[:, None] * P.value)   # price - marginal cost
inside = (P.value > 0.01) & (P.value < top[:, None] - 0.01)
searched = [lambda_search(D, c, q, top, high=120)[0] for D in demand]
print(f"{price.min():.1f} to {price.max():.1f} $/MWh: price over the day")
print(f"{abs(gap[inside]).max():.1f} $/MWh: largest gap between the limits")
print(f"{abs(price - searched).max():.1f} $/MWh: largest difference "
      "from the lambda search")
chart(range(24), {"Base, unit B1": gap[0], "Mid, unit M1": gap[2],
                  "Peaker, unit P1": gap[6]}, kind="step",
      xlabel="Hour of 14 May", ylabel="Price minus marginal cost, $/MWh")

# %% Three cases, one function
def solve_kkt(q, c, A, b):
    """Minimize sum(q x^2 / 2 + c x) subject to A x = b, for q >= 0."""
    Q, A, m = np.diag(q), np.array(A), len(b)
    K = np.block([[Q, -A.T], [A, np.zeros((m, m))]])
    return np.linalg.solve(K, np.append(-np.array(c), b))

cases = {
    "A": solve_kkt([0.1, 0.05], [10, 16], [[1, 1]], [300]),
    "B": solve_kkt([0.1, 0.05], [10, 16], [[1, 1], [0, 1]], [300, 120]),
    "C": solve_kkt([0.1, 0.05, 0.1], [10, 16, -60], [[1, 1, -1]], [0]),
}
for case, x in cases.items():
    print(case, *(f"{value:6.1f}" for value in x))
