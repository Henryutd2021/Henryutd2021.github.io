"""Large-Scale Optimization for Energy Systems, Project

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/project.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Turn one table of the paper into 1,280 blocks
from itertools import product
import numpy as np
import scipy.sparse as sp
from meridia import lp

# Table 2.1 of paper 1, costs in 100,000 $ per MW per year
build = np.array([4.0, 2.5])                       # two plants
run = [4.3, 2.0, 0.5, 8.7, 4.0, 1.0, 10, 10, 10]   # plant, plant, unserved
# {value: probability}: available share of each plant, demand in MW
tables = [{1.0: 0.2, 0.9: 0.3, 0.5: 0.4, 0.1: 0.1},
          {1.0: 0.1, 0.9: 0.2, 0.7: 0.5, 0.1: 0.1, 0.0: 0.1},
          *[{900: 0.15, 1000: 0.45, 1100: 0.25, 1200: 0.15}] * 3]
cases = np.array(list(product(*tables)))           # one row, one scenario
prob = np.prod(list(product(*[t.values() for t in tables])), axis=1)
n = len(cases)

# One scenario: output below available capacity, every level covered
block = np.vstack([np.kron(np.eye(2, 3), -np.ones(3)),
                   np.kron(np.ones(3), np.eye(3))])
W = sp.kron(sp.eye(n), block)
T = np.vstack([np.vstack([np.diag(c[:2]), np.zeros((3, 2))]) for c in cases])
h = np.hstack([[0, 0, *c[2:]] for c in cases])
q = np.kron(prob, run)
print(f"{n:,} scenarios")
print(f"{prob.sum():.3f}: sum of probabilities")
print(f"{W.shape[0]:,} rows, {W.shape[1] + 2:,} variables")

# %% Compare with the paper, then check balance, limits and prices
def whole(h):
    """One linear program: both capacities, then every block."""
    least = np.r_[1000, 1000, np.zeros(9 * n)]     # at least 1,000 MW each
    return lp(np.r_[build, q], sp.hstack([T, W]), h, lb=least)

best = whole(h)
print("     mine    paper  agree")
for mine, paper in zip([*best.x[:2], best.cost], [1800.0, 1571.4, 24642.3]):
    print(f"{mine:9,.2f}{paper:9,.1f}  {abs(mine - paper) <= 0.05}")

y = best.x[2:].reshape(n, 9)
made = y[:, :6].reshape(n, 2, 3)                   # plant, load level
gap = made.sum(axis=1) + y[:, 6:] - cases[:, 2:]
spare = cases[:, :2] * best.x[:2] - made.sum(axis=2)
print(f"{abs(gap).max():.3f} MW: largest gap in a balance")
print(f"{min(y.min(), spare.min()) + 0:.3f} MW: least output or spare capacity")

price = best.dual.reshape(n, 5)
saving = (cases[:, :2] * price[:, :2]).sum(axis=0)
print(f"{saving[0]:.2f}, {saving[1]:.2f}: value of 1 MW more in the dual")
more = h.copy()
more[2::5] += 1                                    # the first load level
print(f"{price[:, 2].sum():.2f}: price of 1 MW more in the first level")
print(f"{whole(more).cost - best.cost:.2f}: its cost in a new run")

# %% Add Benders decomposition with three ways to group the cuts
from course_tools import chart

def benders(group, gap=1e-4):
    """Lower and upper bound of each round, with one cut for each group."""
    size = group.max() + 1
    pool = sp.csr_matrix((np.ones(n), (group, range(n))), (size, n))
    x, rows, right, upper, log = np.array([1000, 1000]), [], [], np.inf, []
    while not log or upper - log[-1][0] > gap * upper:
        reply = lp(q, W, h - T @ x)                # all blocks in one call
        upper = min(upper, build @ x + reply.cost)
        price = reply.dual.reshape(n, 5)
        slope = pool @ (cases[:, :2] * price[:, :2])
        level = pool @ (cases[:, 2:] * price[:, 2:]).sum(axis=1)
        rows.append(sp.hstack([slope, sp.eye(size)]))    # slope x + theta
        right.append(level)                              # >= level
        master = lp(np.r_[build, np.ones(size)], sp.vstack(rows),
                    np.hstack(right), lb=np.r_[1000, 1000, np.zeros(size)])
        x = master.x[:2]
        log.append((master.cost, upper))
    return np.array(log).T

groups = {"one cut": np.zeros(n, int), "20 cuts": np.arange(n) // 64,
          "1,280 cuts": np.arange(n)}
bounds = {name: benders(group) for name, group in groups.items()}
for name, (low, high) in bounds.items():
    print(f"{len(low):2} rounds with {name} a round")
low, high = bounds["one cut"]
chart(range(4, 16), {"Upper bound": high[3:], "Lower bound": low[3:]},
      refs=[(24642.3, "paper")], xlabel="Round, one cut in each",
      ylabel="100,000 $ a year")
