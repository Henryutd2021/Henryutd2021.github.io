"""Large-Scale Optimization for Energy Systems, session 18: The average of good plans is not a good plan

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/18-scenario-decomposition.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One scenario answers
import numpy as np
import scipy.sparse as sp
from types import SimpleNamespace
from meridia import lp, mini, qp, whole

def answer(b, c, top, w, rho=0, mean=0):
    """Plan of scenario b and its cost, times the probability (as b.q is)."""
    n = len(c)
    cost = np.r_[b.prob * (c + w - rho * mean), b.q]
    curve = np.r_[b.prob * rho * np.ones(n), 0 * b.q]      # of the penalty
    limit = np.r_[top, np.full(len(b.q), np.inf)]
    model = sp.hstack([b.T, b.W]), b.h, limit
    s = qp(cost, curve, *model) if np.any(rho) else lp(cost, *model)
    return s.x[:n].clip(0, top), s.cost

one, c, top = sp.eye(1), np.array([20]), np.array([200])   # $ per MW, MW
toy = [SimpleNamespace(prob=0.5, q=np.array([25]), T=one, W=one,
                       h=np.array([d])) for d in (80, 120)]
for b, w, new in zip(toy, (-40, 40), (-25, 25)):
    plan, _ = answer(b, c, top, w, rho=2, mean=100)
    least = answer(b, c, top, new)[1] / b.prob             # no penalty
    print(f"{plan[0]:.0f} MW for demand {b.h[0]}; {least:,.0f} $ at w = {new}")

# %% Progressive hedging, for two demands and for ten years
def hedge(blocks, c, top, rho, tol=0.01):
    """By iteration: average plan, bound, cost, best bound, best cost."""
    p = np.array([b.prob for b in blocks])
    w = np.zeros((len(blocks), len(c)))
    found = [answer(b, c, top, v) for b, v in zip(blocks, w)]
    best, least, log = sum(cost for _, cost in found), np.inf, []
    while best < (1 - tol) * least and len(log) < 100:
        x = np.array([plan for plan, _ in found])
        mean = p @ x                       # weighted by the probabilities
        w += rho * (x - mean)
        low = sum(answer(b, c, top, v)[1] for b, v in zip(blocks, w))
        runs = [lp(b.q, b.W, b.h - b.T @ mean) for b in blocks]
        cost = c @ mean + sum(r.cost for r in runs)
        best, least = max(best, low), min(least, cost)
        log.append((mean, low, cost, best, least))
        found = [answer(b, c, top, v, rho, mean) for b, v in zip(blocks, w)]
    return log

print(len(hedge(toy, c, top, 2, 1e-4)) - 1, "iterations for two demands")
for years in (3, 10):
    m = mini(regions=2, weeks=1, step=6, scenarios=years)
    log = hedge(m.blocks, m.cx, m.ux, rho=m.cx)            # GW, M$
    extra = log[0][2] / lp(*whole(m)).cost - 1
    print(f"{extra:.0%} extra for the average of {years} years,",
          f"gap below 1% in iteration {len(log) - 1}")

# %% Three penalties for ten years
from course_tools import chart

gaps = {}
for r in (0.3, 1, 10):
    log = hedge(m.blocks, m.cx, m.ux, r * m.cx)            # ten years
    gaps[f"rho = {r} c"] = [100 * (1 - row[3] / row[4]) for row in log]
    print(f"{len(log) - 1} iterations with rho = {r} c")
longest = max(map(len, gaps.values()))
chart(range(longest), {name: gap + [None] * (longest - len(gap))
                       for name, gap in gaps.items()},
      xlabel="Iteration", ylabel="Gap, %", refs=[(1, "1%")], ymin=0)

# %% The L-shaped method for the same ten years
from meridia import again

def l_shaped(m, single, tol=0.01):
    """Rounds of the L-shaped method, with one cut a round or one for each."""
    n, B = len(m.cx), len(m.blocks)
    G = np.ones((1, B)) if single else np.eye(B)   # a row for each new cut
    one = np.ones(len(G))                          # a theta for each row
    master = lp(np.r_[m.cx, one], np.zeros((0, n + len(G))), [],
                np.r_[m.ux, np.inf * one])
    best, rounds = np.inf, 0
    while master.cost < (1 - tol) * best:
        x, rounds = master.x[:n], rounds + 1
        runs = [lp(b.q, b.W, b.h - b.T @ x) for b in m.blocks]
        best = min(best, m.cx @ x + sum(r.cost for r in runs))
        slopes = [b.T.T @ r.dual for b, r in zip(m.blocks, runs)]
        heights = [b.h @ r.dual for b, r in zip(m.blocks, runs)]
        master = again(master, rows=(np.c_[G @ slopes, np.diag(one)],
                                     G @ heights))
    return rounds

for single in (True, False):
    print(l_shaped(m, single), "rounds with",
          "one cut" if single else "a cut for every year")
