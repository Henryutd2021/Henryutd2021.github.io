"""Large-Scale Optimization for Energy Systems, session 5: Through the middle

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/05-interior-point.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One step for linear and quadratic programs
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

def residuals(problem, x, lam, s, z):
    """What the three linear equations of the conditions still lack."""
    Q, c, A, b, G, h = problem                 # cost x'Qx/2 + c'x
    return A.T @ lam - G.T @ z - Q @ x - c, b - A @ x, h - G @ x - s

def newton_step(problem, x, lam, s, z, mu):
    """The step toward s*z = mu."""
    Q, c, A, b, G, h = problem
    r1, r2, r3 = residuals(problem, x, lam, s, z)
    K = sp.block_array([[Q + G.T @ sp.diags_array(z/s) @ G, -A.T],
                        [A, None]], format="csc")
    r1 = r1 - G.T @ ((mu - z*(s + r3))/s)
    d = spsolve(K, np.concatenate([r1, r2]))
    dx, dlam = d[:len(c)], d[len(c):]
    ds = r3 - G @ dx
    return dx, dlam, ds, (mu - z*(s + ds))/s

balance, none = sp.csc_array([[1, 1]]), np.zeros(0)      # no inequality
areas = [sp.diags_array([0.2, 0.05]), np.zeros(2), balance, [400],
         sp.csc_array((0, 2)), none]
dp, price, _, _ = newton_step(areas, np.zeros(2), np.zeros(1), none, none, 0)
print(f"{dp[0]:.0f} and {dp[1]:.0f} MW at {price[0]:.0f} $/MWh")

# %% The method on the dispatch of two plants
def interior_point(problem, sigma=0.1, tol=1e-8, start=None):
    """Steps until s'z and every violation are at most tol."""
    Q, c, A, b, G, h = problem
    x, lam, s, z = start or (np.zeros(len(c)), np.zeros(len(b)),
                             np.maximum(h, 1), np.ones(len(h)))
    log = []
    while len(log) < 200:
        bad = abs(np.concatenate(residuals(problem, x, lam, s, z)))
        if max(s @ z, bad.max()) <= tol:
            return x, lam, s, z, log
        d = newton_step(problem, x, lam, s, z, sigma*(s @ z)/len(s))
        fall = max((-d[2]/s).max(), (-d[3]/z).max())   # 1/(the bound)
        a = 0.99/max(0.99, fall)
        log.append((x[0], s @ z, a))
        x, lam, s, z = [v + a*dv for v, dv in zip((x, lam, s, z), d)]
    raise RuntimeError("200 steps, and the test is not met")

plants = [sp.csc_array((2, 2)), np.array([10, 30]), balance, [100],
          sp.csc_array([[-1, 0], [1, 0], [0, -1]]), np.array([0, 80, 0])]
x, lam, s, z, log = interior_point(plants)
print("step     p1       s'z  share")
for k in (0, 4, 8):
    print(f"{k:4}{log[k][0]:7.2f}{log[k][1]:10.2g}{log[k][2]:7.2f}")
print(f"{len(log):4}{x[0]:7.2f} lam {lam[0]:.2f}, z2 {z[1]:.2f}")

# %% Where the method stops, with and without crossover
from meridia import lp, mini, whole

same = [plants[0], np.array([10, 10]), *plants[2:]]        # equal costs
for sigma in (0.1, 0.5):
    p = interior_point(same, sigma)[0]
    print(f"sigma {sigma}: {p[0]:.2f} and {p[1]:.2f} MW")

def between(x, ub):
    """How many variables are strictly between their limits."""
    return int(((x > 1e-3) & (x < ub - 1e-3)).sum())

tie = [10, 10], [[1, 1]], [100], np.array([80, np.inf])    # c, A, b, ub
model = whole(mini(regions=5, weeks=2, step=3, co2_price=100))
print("crossover  plants   planning")
for crossover in ("off", "on"):
    how = dict(solver="ipm", run_crossover=crossover)
    a = between(lp(*tie, equal=[0], presolve="off", **how).x, tie[3])
    b = between(lp(*model, **how).x, model[3])
    print(f"{crossover:9}  {a} of 2 {round(b, -2):6,} of {len(model[0]):,}")

# %% The same function on planning models
from course_tools import chart

def planning(regions, weeks, **how):
    """A planning model as min c'x, G x <= h, and the cost by HiGHS."""
    c, A, b, ub = model = whole(mini(regions=regions, weeks=weeks,
                                     step=3, **how))
    n, top, one = len(c), np.isfinite(ub), sp.identity(len(c), format="csr")
    G = sp.csc_array(sp.vstack([-A, -one, one[top]]))
    h = np.concatenate([-b, np.zeros(n), ub[top]])
    return [sp.csc_array((n, n)), c, sp.csc_array((0, n)), none, G, h], \
        lp(*model).cost

curves = {}
print("    m       cost    HiGHS")
for regions, weeks in ((3, 1), (5, 1), (5, 2)):
    program, best = planning(regions, weeks)
    x, lam, s, z, log = interior_point(program, tol=1e-4)  # million $
    print(f"{len(s):5,}{program[1] @ x:11,.2f}{best:9,.0f}")
    curves[f"m = {len(s):,}"] = [np.log10(g) for _, g, _ in log]
longest = max(map(len, curves.values()))
chart(range(longest), {k: v + [None]*(longest - len(v))
                       for k, v in curves.items()},
      xlabel="step", ylabel="log10 of s'z")
