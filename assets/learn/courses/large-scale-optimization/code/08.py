"""Large-Scale Optimization for Energy Systems, session 8: Why the fast version takes smaller steps

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/08-faster-benders.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The master problem, with and without the term
import numpy as np
from meridia import lp, qp

def master(c, limit, rows, right, rho=0, center=0):
    """The next plan, and the value of c x + sum of theta there."""
    n, groups = len(c), rows.shape[1] - len(c)     # one theta a group
    cost = np.r_[c, np.ones(groups)]
    top = np.r_[limit, np.full(groups, np.inf)]
    if rho == 0:
        z = lp(cost, rows, right, top).x
    else:                                          # rho/2 |x - center|^2
        pull = np.r_[rho * center * np.ones(n), np.zeros(groups)]
        curve = np.r_[np.full(n, rho), np.zeros(groups)]
        z = qp(cost - pull, curve, rows, right, top).x
    return z[:n], cost @ z

rows, right = np.array([[1, 0], [30, 1]]), np.array([30, 3600])
print("plan  value  with the term")
for rho in (0, 0.1):
    x, value = master(np.array([25]), [np.inf], rows, right, rho, 30)
    term = rho / 2 * (x[0] - 30)**2
    print(f"{x[0]:4.0f}{value:7,.0f}{value + term:9,.0f}")

# %% Five plans, two master problems
from meridia import again, mini, whole

def price(blocks, x, groups):
    """Operating cost of plan x, and one cut for each group of blocks."""
    for b in blocks:
        need = b.h - b.T @ x                       # left for the operation
        b.run = again(b.run, b=need) if hasattr(b, "run") else \
            lp(b.q, b.W, need)
    cuts = np.array([np.r_[b.T.T @ b.run.dual, b.h @ b.run.dual]
                     for b in blocks])             # slope, constant
    cuts = cuts.reshape(groups, -1, cuts.shape[1]).sum(axis=1)
    rows = np.c_[cuts[:, :-1], np.eye(groups)]
    return sum(b.run.cost for b in blocks), rows, cuts[:, -1]

m = mini(regions=3, weeks=12)
for groups in (1, 12):
    _, rows, right = zip(*[price(m.blocks, share * m.ux, groups)
                           for share in (0.1, 0.2, 0.3, 0.4, 0.5)])
    x, low = master(m.cx, m.ux, np.vstack(rows), np.hstack(right))
    print(f"{low:5,.0f} M$, {groups} cut{'s' * (groups > 1)} a round")
print(f"{lp(*whole(m)).cost:5,.0f} M$, least cost")

# %% The loop, and four rows of the table
def benders(c, limit, blocks, groups, rho, tol=1e-3):
    """Each round: plan, its cost, lower bound, upper bound."""
    x, best, rows, right, log = 0 * c, np.inf, [], [], []
    while len(log) < 200:
        cost, new, b = price(blocks, x, groups)
        rows.append(new); right.append(b)
        if c @ x + cost < best:
            best, center = c @ x + cost, x         # the best plan so far
        model = c, limit, np.vstack(rows), np.hstack(right)
        plan, low = master(*model)                 # gives the lower bound
        log.append((x, c @ x + cost, low, best))
        if best - low <= tol * best:
            break
        x = master(*model, rho, center)[0] if rho else plan
    return log

print("rounds weeks cuts  a round  rho")
for groups, rho in ((1, 0.3), (1, 3), (12, 0.3), (12, 3)):
    n = len(benders(m.cx, m.ux, m.blocks, groups, rho))
    print(f"{n:6}{12*n:6}{groups*n:5}{groups:9}{rho:5}")

# %% More weeks, fewer rounds?
from course_tools import chart

weeks, rounds = (1, 2, 4, 6, 8, 12), {"One cut a round": [],
                                      "One cut a week": []}
for w in weeks:
    s = mini(regions=3, weeks=w)
    for name, groups in (("One cut a round", 1), ("One cut a week", w)):
        rounds[name].append(len(benders(s.cx, s.ux, s.blocks, groups, 1)))
for name, line in rounds.items():
    print("".join(f"{n:3}" for n in line), name.lower())
chart(weeks, rounds, xlabel="Representative weeks",
      ylabel="Rounds to a gap of 0.1%")
