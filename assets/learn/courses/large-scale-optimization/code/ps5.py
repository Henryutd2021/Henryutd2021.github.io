"""Large-Scale Optimization for Energy Systems, Problem set 5: risk, robust optimization, chance constraints, relaxations and bilevel problems

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/ps5.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete two functions, then run the tests
from types import SimpleNamespace
import numpy as np
import scipy.sparse as sp
from meridia import lp, mini


def planner(p, known):
    """Cheapest plan for the known cases, and its cost: a lower bound."""
    k, n = len(known), len(known) * len(p.q)       # columns: x, theta, copies
    rows = sp.bmat([[sp.vstack([p.T] * k), None, sp.block_diag([p.W] * k)],
                    [None, np.ones((k, 1)), -sp.kron(sp.eye(k), p.q[None])]])
    need = np.r_[np.concatenate([p.h + p.H @ z for z in known]), np.zeros(k)]
    r = lp(np.r_[p.c, 1, np.zeros(n)], rows, need)
    return r.x[:len(p.c)], r.cost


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
    return np.round(r.x[n + k:]) + 0.0, abs(r.cost), np.abs(r.x[:n])


def operate(p, x, case):
    """Cost of the cheapest operation of plan x in one case, and its duals."""
    r = lp(p.q, p.W, p.h + p.H @ case - p.T @ x)
    return r.cost, r.dual


def guess(p, x, budget):
    """A bad case of plan x and its cost, from linear programs only."""
    case = np.ones(p.H.shape[1])                   # everything rises
    # 1. Operate this case and take the duals.
    # 2. The next case has the `budget` rises that these duals price
    #    highest. A rise with the price zero stays out.
    # 3. Go on until the cost no longer grows. The first case is not in
    #    the set, so its cost does not count.
    return case, 0.0


def robust(p, budget):
    """Bounds on the robust cost and the best plan, to a gap of 0.01%."""
    lower, upper, best = 0.0, np.inf, None
    known = [np.zeros(p.H.shape[1])]               # nothing rises
    for k in range(1, 31):
        x, lower = planner(p, known)
        # 1. Ask guess. Does its case prove that x costs more than the
        #    lower bound? Then put the case on the list and go on.
        # 2. If not, ask the adversary, and update upper and best.
        # 3. Print k, both bounds and who found the case.
        # 4. Stop, or put the case of the adversary on the list.
    return lower, upper, best


# The tests. You do not need to change anything below this line.
towns = SimpleNamespace(
    c=np.array([10, 8]), q=np.array([0, 0, 40, 40]), T=sp.eye(4, 2),
    W=sp.csr_matrix([[-1, 1, 1, 0], [1, -1, 0, 1],
                     [-1, 0, 0, 0], [0, -1, 0, 0]]),
    h=np.array([70, 45, -10, -10]), H=np.eye(4, 2) * [30, 25])

m = mini(regions=3, weeks=4, step=24)              # one period per day
n = len(m.blocks[0].h)
grid = SimpleNamespace(
    c=m.cx, q=np.concatenate([b.q for b in m.blocks]),
    T=sp.vstack([b.T for b in m.blocks]),
    W=sp.block_diag([b.W for b in m.blocks]),
    h=np.concatenate([b.h for b in m.blocks]), H=np.zeros((4 * n, 12)))
for j in range(12):                                # rise j: a week, a region
    rows = slice(j // 3 * n + j % 3, (j // 3 + 1) * n, len(m.row_names))
    grid.H[rows, j] = 0.25 * grid.h[rows]

tests = [("two towns", towns, 1, 1380.00), ("Meridia", grid, 3, 9272.95)]
for what, p, budget, least in tests:
    lower, upper, plan = robust(p, budget)
    true = np.inf                                  # what the plan really costs
    if plan is not None:
        true = p.c @ plan + adversary(p, plan, budget)[1]
    if max(abs(v - least) for v in (lower, upper, true)) > 2e-4 * least:
        print(f"Not yet: {what}. All three should be {least:,.2f}.")
        print(f"lower {lower:,.2f}, upper {upper:,.2f}")
        print(f"cost of the plan in its worst case: {true:,.2f}")
        break
else:  # no break: both tests were passed
    print("Both tests are passed. Go on with (d).")
