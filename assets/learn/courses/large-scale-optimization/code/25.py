"""Large-Scale Optimization for Energy Systems, session 25: The offer that moves the price

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/25-bilevel.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The market as rows of a mixed-integer program
import numpy as np
from meridia import lp

def hour(demand, rivals, size, M, cost=10, cap=80):
    """KKT conditions of one hour as rows A z >= h; plant 0 leads."""
    n, size, known = len(size), np.array(size), np.r_[0, rivals]
    I, O, S = np.eye(n), np.zeros((n, n)), np.diag(size)
    zero, one, lead = np.zeros((n, 1)), np.ones((n, 1)), np.eye(n, 1)
    A = np.vstack([            # offer, price, P, mu, full, off
        np.r_[0, 0, np.ones(n), np.zeros(3 * n)],    # serve the load
        np.hstack([zero, zero, O, -I, M * I, O]),    # mu <= M full
        np.hstack([zero, zero, I, O, -S, O]),        # full: P = size
        np.hstack([zero, zero, -I, O, O, -S]),       # off: P = 0
        np.hstack([lead, -one, O, I, O, O]),         # b - price + mu >= 0
        np.hstack([-lead, one, O, -I, O, cap * I]),  # ... and 0 unless off
    ])
    h = np.r_[demand, np.zeros(2 * n), -size, -known, known]
    gain = np.r_[0, demand, -cost, -known[1:], 0, -size[1:], np.zeros(2 * n)]
    top = np.r_[cap, np.full(1 + 2 * n, np.inf), np.ones(2 * n)]
    return A, h, gain, top     # gain: the profit, linear by duality

for M in (60, 25, 10):
    A, h, gain, top = hour(150, [30, 60], [100, 100, 100], M)
    r = lp(-gain, A, h, top, equal=[0], integer=range(8, 14))
    print(f"M = {M}: profit {-r.cost:,.0f} $, price {r.x[1]:.0f} $/MWh,",
          f"{r.x[2]:.0f} MW sold")

# %% Every offer in whole cents, for both ways to break a tie
def clear(offers, size, demand, last=None):
    """Accept the lowest offers; among equal ones plant `last` waits."""
    order = sorted(range(len(size)), key=lambda i: (offers[i], i == last))
    output = np.zeros(len(size))
    for i in order:
        output[i] = min(size[i], demand - output.sum())
    price = max(offers[i] for i in order if output[i] > 0)
    return output, price

offers = np.arange(0, 8001) / 100              # $/MWh
for last, who in ((None, "the leader"), (0, "the rivals")):
    profit = []
    for b in offers:
        output, price = clear([b, 30, 60], [100, 100, 100], 150, last)
        profit.append((price - 10) * output[0])
    k = np.argmax(profit)
    print(f"offer {offers[k]:.2f}: profit {profit[k]:,.2f} $",
          f"if ties go to {who}")

# %% One offer for 24 markets
from course_tools import chart, load
from scipy import sparse

rivals, size = [20, 30, 45, 60, 75], [100, 60, 60, 60, 60, 60]
day = np.round(0.35 * load("island_2025")["load"][360:384])      # MW
A, h, gain, top = zip(*[hour(d, rivals, size, M=80) for d in day])
shared = np.vstack([a[:, :1] for a in A])    # the offer, the same all day
own = sparse.block_diag([sparse.csr_array(a[:, 1:]) for a in A])
top = np.r_[80, np.concatenate([t[1:] for t in top])]
r = lp(-np.r_[0, np.concatenate([g[1:] for g in gain])],
       sparse.hstack([shared, own]), np.concatenate(h), top,
       equal=range(0, own.shape[0], len(h[0])),   # the 24 balances
       integer=top == 1)                          # the binaries
print(f"{-r.cost:,.0f} $ a day, offer {r.x[0]:.2f}, by the solver;",
      f"upper bound {-r.bound:,.0f} $")

def earned(b):
    """Profit of the day in k$ if equal offers go against the leader."""
    hours = [clear([b] + rivals, size, d, last=0) for d in day]
    return sum((price - 10) * output[0] for output, price in hours) / 1000

for b, note in ((44.99, "sure at every tie"), (10, "at cost")):
    print(f"{1000 * earned(b):,.0f} $ a day, offer {b:.2f}, {note}")
tries = np.arange(0.99, 80, 1)
chart(tries, [earned(b) for b in tries], xlabel="Offer, $/MWh",
      ylabel="Profit of the day, k$",
      marks=[(44.99, earned(44.99), "best offer")])
