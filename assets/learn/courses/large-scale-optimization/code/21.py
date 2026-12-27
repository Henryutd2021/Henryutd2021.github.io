"""Large-Scale Optimization for Energy Systems, session 21: Safe against one failure, not against all

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/21-robust-counterparts.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Three suppliers, checked by an adversary that tries every choice
from itertools import combinations
import numpy as np
from meridia import lp

def robust(cost, dev, need, cap, budget):
    """Cheapest orders that deliver `need` at every point of the set."""
    n = len(cost)                                # columns: x, z, s
    rows = np.vstack([np.r_[np.ones(n), -budget, -np.ones(n)],
                      np.c_[-np.diag(dev), np.ones(n), np.eye(n)]])
    r = lp(np.r_[cost, np.zeros(n + 1)], rows, np.r_[need, np.zeros(n)],
           ub=np.r_[np.full(n, cap), np.full(n + 1, np.inf)])
    return r.x[:n], r.cost

def delivered(x, dev, budget):                   # after every choice
    return min(x.sum() - sum(dev[i] * x[i] for i in chosen)
               for chosen in combinations(range(len(x)), budget))

cost, dev = np.array([10, 12, 15]), np.array([0.5, 0.3, 0.1])
for budget in range(4):
    x, total = robust(cost, dev, 100, 60, budget)
    print(f"budget {budget}:", *(f"{v:.2f}" for v in x), "MW,",
          f"{total:,.2f} $, {delivered(x, dev, budget):.1f} MW arrive,",
          f"{delivered(x, dev, 3):.1f} if all fail")

# %% A hundred plants: cost and violations against the budget
n, rng = 100, np.random.default_rng(1)
dev = rng.uniform(0.1, 0.5, n)                 # as a share of the order
cost = 60 - 40 * dev + rng.uniform(0, 5, n)    # $: risky plants are cheap
sign = rng.choice([-1, 1], (20000, n))         # independent and symmetric

for budget in (0, 10, 20, 30, 100):
    x, total = robust(cost, dev, 2500, 40, budget)
    arrives = (1 + dev * sign) @ x             # MW in 20,000 cases
    short = np.mean(arrives < 2500 - 1e-6)
    print(f"budget {budget:3d}: {total:,.0f} $, short in {short:.2%}",
          f"of the cases, guarantee {np.exp(-budget**2 / (2 * n)):.2%}")

# %% A common cause breaks the probability
from course_tools import chart, load

wind = load("island_2025")["wind"].reshape(365, 24)   # MW per MW built
mean = wind.mean(axis=0)                              # for each hour
dev = np.abs(wind - mean).max(axis=0)                 # largest deviation
zeta = (wind - mean) / dev                            # between -1 and 1
mixed = np.column_stack([rng.choice(zeta[:, hour], 20000)
                         for hour in range(24)])      # hours of many days
cover = np.r_[0, np.cumsum(np.sort(dev)[::-1])]       # worst hours first
budgets = np.arange(25)
real = np.array([np.mean(zeta @ dev < -c) for c in cover])
apart = np.array([np.mean(mixed @ dev < -c) for c in cover])
bound = np.exp(-budgets**2 / 48)
for b in (0, 6, 10, 14, 18):
    promise = 1 - cover[b] / mean.sum()               # of a mean day
    print(f"budget {b:2d}: short on {real[b]:.1%} of real days,",
          f"{apart[b]:.1%} mixed, bound {bound[b]:.1%}, promise {promise:.0%}")
chart(budgets, {"Real days": 100 * real, "Hours of many days": 100 * apart,
                "Guarantee for independent hours": 100 * bound},
      xlabel="Budget, hours at their worst", ylabel="Days short, %")
