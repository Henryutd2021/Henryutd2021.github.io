"""Optimization and Economics of Energy Systems, session 5: Why the best plan sits in a corner

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/05-corners.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Solve every pair of constraints
from itertools import combinations
import numpy as np

cost = np.array([20, 50])                      # coal and gas, $ per MWh
# six constraints A @ plan >= b: load, cap, two plant limits, two signs
A = np.array([[1, 1], [-1, -0.4], [-1, 0], [0, -1], [1, 0], [0, 1]])

def right_side(cap):
    return np.array([100, -cap, -80, -80, 0, 0])

def vertices(A, b):
    """Feasible plans at which n constraints cross, for n variables."""
    found = []
    for choice in combinations(range(len(b)), A.shape[1]):
        rows, values = A[list(choice)], b[list(choice)]
        if abs(np.linalg.det(rows)) < 1e-9:
            continue                           # parallel: no crossing
        plan = np.linalg.solve(rows, values)
        if np.all(A @ plan >= b - 1e-9):       # all constraints hold
            found.append(plan)
    return np.unique(np.round(found, 6), axis=0)

for plan in vertices(A, right_side(cap=70)):
    print(f"${cost @ plan:,.0f} with coal {plan[0]:.0f}, gas {plan[1]:.0f} MW")

# %% The least cost against the cap
import cvxpy as cp
from course_tools import chart

def least_cost(cap):                           # in $, infinite if infeasible
    plan = cp.Variable(2)                      # coal and gas, MW
    rules = [A @ plan >= right_side(cap)]
    return cp.Problem(cp.Minimize(cost @ plan), rules).solve(solver=cp.HIGHS)

print(f"51 t: ${least_cost(51):,.0f}, 69 t: ${least_cost(69):,.0f}")
caps = np.arange(52, 101)
chart(caps, {"Least cost": [least_cost(cap) for cap in caps]},
      xlabel="Emissions cap, t", ylabel="Least cost, $")

# %% From two plants to fifty
from math import comb

random = np.random.default_rng(5)
costs = np.append(cost, random.uniform(20, 60, 48))       # $ per MWh
rates = np.append([1, 0.4], random.uniform(0.2, 1, 48))   # t per MWh

print("plants  systems vertices random")
for n in (2, 4, 8, 50):                        # n plants of up to 80 MW
    c, e = costs[:n], rates[:n]
    rows = np.vstack([np.ones(n), -e, -np.eye(n), np.eye(n)])
    b = np.concatenate([[50 * n, -35 * n], np.full(n, -80), np.zeros(n)])
    plan = cp.Variable(n)
    model = cp.Problem(cp.Minimize(c @ plan), [rows @ plan >= b])
    best = model.solve(solver=cp.HIGHS)
    # 20,000 random plans: how far is the cheapest feasible one above best?
    trials = random.uniform(0, 80, (20_000, n))
    feasible = trials[np.all(trials @ rows.T >= b, axis=1)]
    gap = (feasible @ c).min() / best - 1
    number = len(vertices(rows, b)) if n <= 8 else "?"
    print(f"{n:6} {comb(2 * n + 2, n):8.3g} {number:>8} {gap:+6.1%}")
