"""Optimization and Economics of Energy Systems, session 18: Search without trying everything

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/18-branch-and-bound.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The relaxation of a node
import cvxpy as cp
import numpy as np

def relaxation(units, demand, M=None):
    """A function: node {unit: 0 or 1} in, value and u of its relaxation out."""
    cap, n = np.array(units["capacity"]), len(units["cost"])
    P, u = cp.Variable(n, nonneg=True), cp.Variable(n)
    low, high = cp.Parameter(n), cp.Parameter(n)    # all that a node changes
    model = cp.Problem(cp.Minimize(units["cost"] @ P + units["on"] @ u),
                       [cp.sum(P) == demand, P <= cap, low <= u, u <= high,
                        P <= cp.multiply(cap if M is None else M, u)])
    def relax(node):
        low.value = np.array([node.get(i, 0) for i in range(n)])
        high.value = np.array([node.get(i, 1) for i in range(n)])
        model.solve(solver=cp.HIGHS)
        return model.value, u.value                 # infeasible: inf, None
    return relax

three = dict(capacity=[100, 80, 50], on=[500, 300, 100], cost=[20, 30, 45])
relax = relaxation(three, 130)
for node in ({}, {1: 1}, {1: 0}):                   # position 1 is unit U2
    value, u = relax(node)
    share = None if u is None else abs(u).round(3)
    print(f"{value:8,.2f}  u = {share}  fixed: {node}")

# %% Branch and bound, written out
def search(relax, first, limit=np.inf):
    """Rows of: relaxations solved, cost of the incumbent, best bound."""
    best, solved, rows, nodes, new = np.inf, 0, [], [], [{}]
    while new and solved < limit:
        for node in new:
            value, u = relax(node)
            solved += 1
            if value >= best:                       # rules (a) and (b)
                continue
            rest = abs(u - u.round()).round(6)
            if rest.max() == 0:                     # rule (c)
                best = value
            else:
                nodes.append((value, solved, node, rest.argmax()))
        nodes = sorted([v for v in nodes if v[0] < best], key=first)
        rows.append((solved, best, min([v[0] for v in nodes], default=best)))
        new = []
        if nodes:                                   # split the first node
            _, _, node, j = nodes.pop(0)
            new = [{**node, j: 0}, {**node, j: 1}]
    return rows

print("incumbent  best bound  solved")
for solved, best, bound in search(relax, first=lambda v: v[0]):
    print(f"{best:9,.2f} {bound:11,.2f} {solved:7d}")

# %% Two rules for the next node, and a solver
five = dict(capacity=[100, 80, 50, 60, 140], on=[500, 300, 100, 300, 700],
            cost=[20, 30, 45, 24, 22])
rules = {"lowest bound": lambda v: v[0],            # v holds the bound of a
         "newest node": lambda v: -v[1]}            # node, then its number
for name, first in rules.items():
    rows = search(relaxation(five, 150), first)
    plan = next(solved for solved, best, _ in rows if best < np.inf)
    print(f"{rows[-1][0]:2d} relaxations, first plan after {plan}: {name}")

P, u = cp.Variable(5, nonneg=True), cp.Variable(5, boolean=True)
model = cp.Problem(cp.Minimize(five["cost"] @ P + five["on"] @ u),
                   [cp.sum(P) == 150, P <= cp.multiply(five["capacity"], u)])
model.solve(solver=cp.HIGHS)                        # the whole program at once
print(f"optimum ${rows[-1][1]:,.0f}, by HiGHS ${model.value:,.0f}")

# %% Fifty units, written with a small and with a large M
from course_tools import chart

rng = np.random.default_rng(26)                     # random data, seed 26
fifty = dict(capacity=10 * rng.integers(4, 16, 50),             # 40 to 150 MW
             on=100 * rng.integers(2, 13, 50),                  # 200 to 1,200 $
             cost=rng.uniform(20, 60, 50))                      # $/MWh
small = search(relaxation(fifty, 3000), rules["newest node"])
large = search(relaxation(fifty, 3000, M=1000), rules["newest node"], 300)

print("  gap solved   bound    plan  M")
for name, rows in {"capacity": small, "1,000": large}.items():
    solved, best, bound = rows[-1]
    gap = (best - bound) / best
    print(f"{gap:5.1%} {solved:6d} {bound:7,.0f} {best:7,.0f}  {name}")

solved, plans, bounds = np.array(large).T
proved = [row[2] for row in small] + [small[-1][2]] * (len(large) - len(small))
chart(solved, {"Bound, small M": np.array(proved) / 1000,
               "Bound, large M": bounds / 1000, "Plan, large M": plans / 1000},
      xlabel="Relaxations solved", ylabel="Cost, thousand $")
