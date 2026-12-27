"""Large-Scale Optimization for Energy Systems, session 14: Seventy-one cheap steps

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/14-first-order.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The method and its bound
import numpy as np
import scipy.sparse as sp

def pdhg(c, A, b, top, tau, sigma):
    """Yield x, y after every iteration, from zero. A x >= b, 0 <= x <= top."""
    A = sp.csr_array(A)
    At = A.T.tocsr()
    x, y = np.zeros(len(c)), np.zeros(len(b))
    while True:
        new = np.clip(x - tau * (c - At @ y), 0, top)
        y = np.maximum(0, y + sigma * (b - A @ (2 * new - x)))
        x = new
        yield x, y

def bound(y, c, A, b, top):
    """No x with A x >= b and 0 <= x <= top costs less than this."""
    reduced = c - A.T @ y
    low = reduced < 0                         # these count at the upper limit
    return b @ y + reduced[low] @ top[low]

cost, row, one = np.array([1, 3]), np.array([[1, 1]]), np.array([1])
limit = np.array([0.8, 1])                    # no best plan needs x2 > 1
print("  k    x1    x2   price   bound")
for k, (x, y) in enumerate(pdhg(cost, row, one, limit, 0.5, 0.5), 1):
    if k in (3, 6, 18, 20, 71):
        print(f"{k:3}  {x[0]:.2f}  {x[1]:.2f}  {y[0]:.4f} "
              f"{bound(y, cost, row, one, limit):7.4f}")
    if k == 71:
        break

# %% Meridia as one linear program, and a repair
from meridia import lp, mini, whole

m = mini(regions=3, weeks=4, step=6)          # one linear program
c, A, b, top = whole(m)
top = np.minimum(top, max(m.ux))              # no best plan needs more
n, periods = len(m.cx), m.periods * len(m.blocks)
balance = np.char.startswith(np.tile(m.row_names, periods), "balance")
outputs = np.tile(m.col_names, periods)
gas = np.char.startswith(outputs, "gas")
limited = ~np.char.startswith(outputs, "unserved")
gas_plants = np.char.startswith(m.x_names, "gas")

def repair(x):
    """A plan that serves the load, built from any iterate."""
    plants, made = x[:n].copy(), x[n:].copy()
    made[limited] -= np.maximum(0, b - A @ x)[~balance]    # keep the limits
    short = np.maximum(0, b - A @ np.append(plants, made))[balance]
    made[gas] += short                        # gas plants make the rest
    peak = made[gas].reshape(periods, -1).max(axis=0)
    plants[gas_plants] = np.maximum(plants[gas_plants], peak)
    return np.append(plants, made)

tau = 1 / (abs(A).T @ np.ones(len(b)))        # one step for each column
sigma = 1 / (abs(A) @ np.ones(len(c)))        # and one for each row
print(f"{A.shape[0]:,} rows, {A.nnz:,} entries")
print(f"{np.diff(A.tocsc().indptr).max()} rows share one capacity")

# %% Nine thousand iterations for Meridia
low, high = -np.inf, np.inf
print("    k   cost bound  plan    gap")
for k, (x, y) in enumerate(pdhg(c, A, b, top, tau, sigma), 1):
    if k % 100 == 0:                          # both bounds, best so far
        low = max(low, bound(y, c, A, b, top))
        high = min(high, c @ repair(x))
    if k in (100, 300, 1000, 3000, 9000):
        print(f"{k:5,} {c @ x:6,.0f} {low:5,.0f} {high:5,.0f}"
              f" {1 - low / high:6.2%}")
    if k == 9000:
        break
print(f"{lp(c, A, b, top).cost:,.0f} M$, optimal cost (HiGHS)")

# %% What a factorization is worth
from scipy.sparse.linalg import splu

def path(n):
    """n - 1 links along a row of n: each leaves one, enters the next."""
    return sp.diags([-1.0, 1.0], [0, -1], shape=(n, n - 1))

def network(side, hours, lines, storage):
    """The balances of side x side regions, hour by hour."""
    one = sp.identity(side)
    flows = sp.hstack([sp.kron(one, path(side)), sp.kron(path(side), one)])
    N = sp.csc_array(sp.hstack([
        sp.identity(side**2 * hours),                     # output
        lines * sp.kron(sp.identity(hours), flows),
        storage * sp.kron(path(hours), sp.identity(side**2))]))
    N.eliminate_zeros()
    return N

def worth(N, last=0, order="NATURAL"):
    """Multiplications of one factorization / those of one iteration."""
    T, W = N[:, :last], N[:, last:]           # T: plants, eliminated last
    weights = np.random.default_rng(1).uniform(1, 2, W.shape[1])
    K = W @ sp.diags(weights) @ W.T + sp.identity(N.shape[0])
    K = sp.csc_array(sp.bmat([[K, T], [T.T, -sp.identity(last)]]))
    L = splu(K, permc_spec=order, diag_pivot_thresh=0,
             options=dict(SymmetricMode=True)).L
    links = np.diff(L.indptr) - 1.0           # rows linked to each pivot
    return (links * (links + 1) / 2).sum() / (2 * N.nnz)

print("regions  lines  storage   both")
for side in (2, 4, 6, 8, 10):
    row = [worth(network(side, 24, *w)) for w in ((1, 0), (0, 1), (1, 1))]
    print(f"{side**2:7} {row[0]:6.1f} {row[1]:8.1f} {row[2]:6.0f}")
large = mini(regions=5, weeks=12)
N = whole(large)[1].tocsc()
print(f"{worth(N, len(large.cx), 'MMD_AT_PLUS_A'):.1f} in Meridia,"
      f" {N.shape[0]:,} rows")
