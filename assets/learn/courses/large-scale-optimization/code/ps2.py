"""Large-Scale Optimization for Energy Systems, Problem set 2: interior-point methods, cutting planes and Benders decomposition

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/ps2.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import numpy as np
from types import SimpleNamespace
from meridia import again, lp, mini, whole


def renew(b, pi):
    """A cut of block b, theta >= constant - slope @ x, that is valid
    for the data b.q, b.W, b.T and b.h of this year. The multipliers
    pi >= 0 were feasible for the data of another year."""
    slope, constant = np.zeros(b.T.shape[1]), 0.0
    # Are they still feasible? If not, scale them with the largest t of (a).
    return slope, constant


def benders(m, old=()):
    """The method of session 7, with the cuts of old multipliers in the
    first master. Returns a log with lower bound, cost of the plan and
    upper bound, and the multipliers: rounds, then one for each block."""
    n, B, best, log, kept = len(m.cx), len(m.blocks), np.inf, [], []
    master = lp(np.r_[m.cx, np.ones(B)], np.zeros((0, n + B)), [],
                np.r_[m.ux, np.full(B, np.inf)])         # theta >= 0
    new = list(old)
    while len(log) < 100:
        cuts = [(i, *renew(b, pi)) for pis in new
                for i, (b, pi) in enumerate(zip(m.blocks, pis))]
        if cuts:
            rows = [np.r_[slope, np.arange(B) == i] for i, slope, _ in cuts]
            master = again(master, rows=(rows, [c for *_, c in cuts]))
        x, low = master.x[:n], master.cost
        for b in m.blocks:
            need = b.h - b.T @ x
            b.run = again(b.run, b=need) if hasattr(b, "run") else \
                lp(b.q, b.W, need)
        new = [[b.run.dual for b in m.blocks]]
        kept += new
        cost = m.cx @ x + sum(b.run.cost for b in m.blocks)
        best = min(best, cost)
        log.append((low, cost, best))
        if best - low <= 1e-6*best:
            break
    return log, kept


# The tests. You do not need to change anything below this line.
def two_plants(need, new, old):
    """New capacity x that runs at new $/MWh, 70 MW that run at old."""
    return SimpleNamespace(q=np.array([new, old]), h=np.array([need, 0, -70]),
                           W=np.array([[1, 1], [-1, 0], [0, -1]]),
                           T=np.array([[0], [1], [0]]))


pi = np.array([50, 35, 0])               # for 100 MW, $15 and $50/MWh
tests = [("10 MW more", two_plants(110, 15, 50), 35, 5500),
         ("both plants cheaper", two_plants(100, 12, 45), 28, 4000)]
passed = True
for what, b, slope, constant in tests:
    s, c = renew(b, pi)
    if abs(s[0] - slope) + abs(c - constant) > 1e-6:
        print(f"Not yet: {what}.")
        print(f"your cut:  theta >= {c:,.0f} - {s[0]:.1f}x")
        print(f"should be: theta >= {constant:,} - {slope:.1f}x")
        passed = False
        break
if passed:                               # a small Meridia, two years
    small = dict(regions=2, weeks=2, step=6)
    _, kept = benders(mini(**small))
    m = mini(**small, scenarios=[(1.05, 30, 1, 1)])
    low, cost, best = benders(m, kept)[0][-1]
    least = lp(*whole(m)).cost
    if abs(low - least) + abs(best - least) > 0.1:
        print("Not yet: a small Meridia.")
        print(f"bounds {low:,.1f} and {best:,.1f}, least cost {least:,.1f}")
    else:
        print("All tests are passed. Go on with (c).")
