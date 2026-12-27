"""Large-Scale Optimization for Energy Systems, session 20: What the average hides

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/20-risk.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Five years: the definition and the linear program
import numpy as np
from meridia import lp

def tail_mean(cost, prob, alpha):
    """Value-at-risk and conditional value-at-risk at a level."""
    order = np.argsort(cost)
    cost, prob = cost[order], prob[order]
    below = np.cumsum(prob)                     # P(L <= cost)
    k = np.argmax(below >= alpha - 1e-9)        # first year to reach alpha
    split = below[k] - alpha                    # its part in the tail
    tail = split * cost[k] + prob[k + 1:] @ cost[k + 1:]
    return cost[k], tail / (1 - alpha)

def tail_lp(cost, prob, alpha):
    """The same tail mean as a linear program in eta and s."""
    S = len(cost)
    r = lp(np.r_[1, prob / (1 - alpha)],        # eta + scaled mean of s
           np.c_[np.ones(S), np.eye(S)], cost,  # eta + s >= cost
           lb=np.r_[-np.inf, np.zeros(S)])      # eta is free in sign
    return r.cost

cost, prob = np.array([100, 120, 150, 200, 400]), np.full(5, 0.2)
for alpha in (0.5, 0.6, 0.8):
    var, tail = tail_mean(cost, prob, alpha)
    print(f"level {alpha:.0%}: value-at-risk {var}, tail mean {tail:.0f},",
          f"by linear program {tail_lp(cost, prob, alpha):.0f} M$")

# %% Any two-stage model with a weight on the tail
from scipy import sparse

def mean_risk(A, h, ub, yearly, prob, beta, alpha):
    """Least (1 - beta) mean + beta CVaR over z, eta and s."""
    S, n = yearly.shape                         # one row for each scenario
    rows = sparse.bmat([[A, None, None],
                        [-yearly, np.ones((S, 1)), sparse.identity(S)]])
    cost = np.r_[(1 - beta) * (prob @ yearly), beta,
                 beta * prob / (1 - alpha)]
    low = np.r_[np.zeros(n), -np.inf, np.zeros(S)]
    r = lp(cost, rows.tocsr(), np.r_[h, np.zeros(S)],
           np.r_[ub, np.full(1 + S, np.inf)], low)
    return r.x[:n]

A = np.array([[1, 1, 0], [1, 0, 1]])            # plan + shortfall >= demand
yearly = np.array([[20, 50, 0], [20, 0, 50]])   # $ in each kind of year
prob = np.array([0.8, 0.2])
for beta in (0, 0.2, 0.3, 1):
    z = mean_risk(A, [80, 120], np.full(3, np.inf), yearly, prob, beta, 0.8)
    var, tail = tail_mean(yearly @ z, prob, 0.8)
    print(f"weight {beta:.2f}: build {z[0]:3.0f} MW,",
          f"mean {prob @ yearly @ z:,.0f} $, tail mean {tail:,.0f} $")

# %% What a milder bad year is made of in Meridia
from course_tools import chart
from meridia import mini, whole

m = mini(regions=3, weeks=2, scenarios=24, step=6)   # 24 sampled years
_, A, h, ub = whole(m)
k, S = len(m.cx), len(m.scenarios)
yearly, prob = np.zeros((S, len(ub))), np.full(S, 1 / S)
yearly[:, :k] = m.cx                          # capacity, in every year
for i, b in enumerate(m.blocks):              # operation, in its own year
    n = len(b.q)
    yearly[b.scenario, k + i * n:k + (i + 1) * n] = b.q / b.prob

plans = {}
for beta in (0, 0.5, 0.9):
    z = mean_risk(A, h, ub, sparse.csr_array(yearly), prob, beta, 0.8)
    plans[beta] = z[:k], yearly @ z
    gas = sum(x for x, name in zip(z, m.x_names) if "gas" in name)
    print(f"weight {beta}: mean {prob @ yearly @ z:,.0f} M$, tail mean",
          f"{tail_mean(yearly @ z, prob, 0.8)[1]:,.0f} M$, gas {gas:.1f} GW")
chart(range(1, S + 1), {f"Weight {b}": np.sort(plans[b][1])
                        for b in (0, 0.9)},
      xlabel="Sampled years, from cheap to costly", ylabel="Million $ a year")

# %% The same three plans on 200 new years
new = mini(regions=3, weeks=2, scenarios=200, step=6, seed=2)
even = np.full(200, 1 / 200)
for beta, (x, old) in plans.items():
    cost = np.full(200, new.cx @ x)
    for b in new.blocks:                      # operate every new year
        cost[b.scenario] += lp(b.q, b.W, b.h - b.T @ x).cost / b.prob
    print(f"weight {beta}: tail mean {tail_mean(old, prob, 0.8)[1]:,.0f}",
          f"in the sample, {tail_mean(cost, even, 0.8)[1]:,.0f} in new years,",
          f"mean {cost.mean():,.0f} M$")
