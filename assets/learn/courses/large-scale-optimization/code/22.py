"""Large-Scale Optimization for Energy Systems, session 22: The worst case moves when you build

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/22-adaptive-robust.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The planner: one copy of the operation for each known case
from types import SimpleNamespace
import numpy as np
import scipy.sparse as sp
from meridia import lp

def planner(p, known):
    """Cheapest plan for the known cases, and its cost: a lower bound."""
    k, n = len(known), len(known) * len(p.q)       # columns: x, theta, copies
    rows = sp.bmat([[sp.vstack([p.T] * k), None, sp.block_diag([p.W] * k)],
                    [None, np.ones((k, 1)), -sp.kron(sp.eye(k), p.q[None])]])
    need = np.r_[np.concatenate([p.h + p.H @ z for z in known]), np.zeros(k)]
    r = lp(np.r_[p.c, 1, np.zeros(n)], rows, need)
    return r.x[:len(p.c)], r.cost

game = SimpleNamespace(                   # operation: two flows, two shortfalls
    c=np.array([11, 10]), q=np.array([0, 0, 30, 30]), T=sp.eye(4, 2),
    W=sp.csr_matrix([[-1, 1, 1, 0], [1, -1, 0, 1],
                     [-1, 0, 0, 0], [0, -1, 0, 0]]),
    h=np.array([50, 40, -10, -10]), H=np.eye(4, 2) * [40, 30])

for known in ([[1, 0]], [[0, 1]], [[1, 0], [0, 1]]):
    x, low = planner(game, known)
    harm = [lp(game.q, game.W, game.h + game.H @ z - game.T @ x).cost
            for z in ([0, 0], [1, 0], [0, 1])]     # the adversary tries all
    print(f"{low:,.0f} $ for {x[0]:.0f} + {x[1]:.0f} MW, in the worst case",
          f"{game.c @ x + max(harm):,.0f} $, known cases {known}")

# %% The adversary: one mixed-integer program for all cases
def adversary(p, x, budget):
    """Worst case of plan x with at most `budget` rises, its cost, and duals."""
    W, H = sp.csc_matrix(p.W), sp.coo_matrix(p.H)
    shed = np.diff(W.indptr) == 1                  # columns that only shed load
    M = (W[:, shed] @ p.q[shed])[H.row]            # their cost caps the duals
    assert (M > 0).all()            # rises only in rows where load can be shed
    n, k, K = len(p.h), H.nnz, H.shape[1]          # duals pi, products w, zeta
    pick = sp.csr_matrix((np.ones(k), (range(k), H.row)), shape=(k, n))
    top = sp.csr_matrix((M, (range(k), H.col)), shape=(k, K))
    rows = sp.bmat([[-W.T, None, None],            # W'pi <= q
                    [pick, -sp.eye(k), None],      # w <= pi
                    [None, -sp.eye(k), top],       # w <= M zeta
                    [None, None, -np.ones((1, K))]])           # the budget
    gain = np.r_[p.h - p.T @ x, H.data, np.zeros(K)]           # to be maximized
    r = lp(-gain, rows, np.r_[-p.q, np.zeros(2 * k), -budget],
           ub=np.r_[np.full(n + k, np.inf), np.ones(K)],
           integer=range(n + k, n + k + K))
    return np.round(r.x[n + k:]) + 0.0, abs(r.bound), np.abs(r.x[:n])

for x in ([0, 0], [80, 50], [80, 60]):
    z, harm, pi = adversary(game, np.array(x), 1)
    print(f"{harm:,.0f} $ of harm to the plan {x}" + (harm > 1e-6) * (
        f" in the case {z}, prices {pi[0]:.0f} and {pi[1]:.0f} $/MW"))

# %% Two rises out of twelve: the worst case moves through the year
from meridia import mini, whole

m = mini(regions=3, weeks=4, step=6)               # GW, GWh, million $
R, n = len(m.regions), len(m.blocks[0].h)
grid = SimpleNamespace(
    c=m.cx, q=np.concatenate([b.q for b in m.blocks]),
    T=sp.vstack([b.T for b in m.blocks]),
    W=sp.block_diag([b.W for b in m.blocks]),
    h=np.concatenate([b.h for b in m.blocks]), H=np.zeros((4 * n, 4 * R)))
for j in range(4 * R):                             # rise j: a week, a region
    rows = slice(j // R * n + j % R, (j // R + 1) * n, len(m.row_names))
    grid.H[rows, j] = 0.3 * grid.h[rows]
week = ["July", "January", "April", "October"]

known, best = [np.zeros(4 * R)], np.inf            # start without any rise
while True:
    x, low = planner(grid, known)
    z, harm, _ = adversary(grid, x, 2)
    if grid.c @ x + harm < best:                   # the best plan so far
        best, robust = grid.c @ x + harm, x
    if best - low < 1e-4 * best:
        break
    known.append(z)
    print(f"{low:,.0f} to {best:,.0f} M$, worst case:", " and ".join(
        f"{m.regions[j % R]} in {week[j // R]}" for j in np.flatnonzero(z)))
print(f"{best:,.0f} M$: the bounds meet, with {len(known)} of 79 cases listed")
static, cost = planner(grid, [np.ones(4 * R)])     # as if all rose together
print(f"{cost:,.0f} M$ without recourse")

# %% Three plans inside and outside the set
from itertools import product
from course_tools import chart

sets = list(product((0, 1), repeat=R))             # who is high in one week
chance = [(1 / 6) ** sum(s) * (5 / 6) ** (R - sum(s)) for s in sets]
need = [[b.h + grid.H[w * n:(w + 1) * n, w * R:(w + 1) * R] @ s for s in sets]
        for w, b in enumerate(m.blocks)]
mean = [SimpleNamespace(q=p * b.q, W=b.W, T=b.T, h=h)      # 32 weighted weeks
        for b, hs in zip(m.blocks, need) for p, h in zip(chance, hs)]
average = lp(*whole(SimpleNamespace(cx=m.cx, ux=m.ux, blocks=mean)))

plans = {"Robust": robust, "Without recourse": static,
         "Stochastic": average.x[:len(x)]}
worst = {}
for name, plan in plans.items():
    cost = [[lp(b.q, b.W, h - b.T @ plan).cost for h in hs]
            for b, hs in zip(m.blocks, need)]
    top, expected = np.zeros(4 * R + 1), 0
    for year in product(range(8), repeat=4):       # one set for each week
        total = m.cx @ plan + sum(cost[w][i] for w, i in enumerate(year))
        rises = sum(sum(sets[i]) for i in year)
        top[rises] = max(top[rises], total)
        expected += total * np.prod([chance[i] for i in year])
    worst[name] = top[:7] / 1000
    print(f"{expected:,.0f} M$ on average, {top[2]:,.0f} with two rises,",
          f"{top[3]:,.0f} with three: {name}")
chart(range(7), worst, xlabel="Rises in the year",
      ylabel="Cost of the worst such year, billion $")
