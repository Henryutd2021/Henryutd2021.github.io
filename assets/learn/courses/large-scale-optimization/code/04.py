"""Large-Scale Optimization for Energy Systems, session 4: One new row, one pivot

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/04-warm-starts.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Both methods in one function
import numpy as np

def simplex(c, A, b, basis):
    """Maximize c'x with A x = b, x >= 0. Returns basis, x and pivots."""
    basis, pivots = list(basis), 0
    while True:
        B = A[:, basis]
        plan, y = np.linalg.solve(B, b), np.linalg.solve(B.T, c[basis])
        reduced = c - y @ A
        if plan.min() > -1e-9:                 # primal feasible
            e = reduced.argmax()               # enters
            if reduced[e] < 1e-9:              # dual feasible too
                x = np.zeros(len(c))
                x[basis] = plan
                return basis, x, pivots
            d = np.linalg.solve(B, A[:, e])
            rows = np.flatnonzero(d > 1e-9)
            assert len(rows), "unbounded"
            r = min(rows, key=lambda i: plan[i]/d[i])
        else:                                  # the dual simplex method
            assert reduced.max() < 1e-9, "neither method can start"
            r = plan.argmin()                  # leaves
            row = -np.linalg.solve(B.T, np.eye(len(b))[r]) @ A
            columns = np.flatnonzero(row > 1e-9)
            assert len(columns), "infeasible"
            e = min(columns, key=lambda j: -reduced[j]/row[j])
        basis[r] = int(e)
        pivots += 1

value, limits = np.array([50.0, 40, 0, 0]), np.array([120.0, 200])
A = np.array([[1.0, 1, 1, 0], [2, 1, 0, 1]])   # x1, x2, s1, s2
old, x, pivots = simplex(value, A, limits, [2, 3])
print(f"{pivots} pivots from (0, 0) to ({x[0]:.0f}, {x[1]:.0f}),"
      f" worth {value @ x:,.0f}")

# %% Three rounds, counted twice
def add_row(c, A, b, row, limit):
    """The model with one more row, row @ x <= limit, and its slack."""
    m, n = A.shape
    row = np.append(row, np.zeros(n - len(row)))
    A = np.block([[A, np.zeros((m, 1))], [row, 1]])
    return np.append(c, 0), A, np.append(b, limit)

model, basis = (value, A, limits), old
print("old basis  scratch  optimum")
for row, limit in [([5, 3], 510), ([3, 2], 312), ([4, 3], 430)]:
    model = add_row(*model, row, limit)
    n = len(model[0])                       # the new slack is column n - 1
    basis, x, warm = simplex(*model, basis + [n - 1])
    scratch = simplex(*model, range(2, n))[2]        # all slacks: (0, 0)
    print(f"{warm:5}{scratch:10}      ({x[0]:.0f}, {x[1]:.0f})")

# %% A master problem that gains a row in every round
from meridia import lp, again

rng = np.random.default_rng(4)
share = rng.uniform(0, 1, (200, 10))**1.5      # output per MW built, by hour
demand = rng.uniform(50, 100, 200)             # MW
cost = np.append(rng.uniform(60, 120, 10), 1)  # $ per MW built, then theta
plan, rows, rhs, count = np.zeros(10), [], [], []
for k in range(40):
    short = np.maximum(0, demand - share @ plan)       # MW not served
    slope = -10*share[short > 0].sum(axis=0)           # $ per MW built
    rows.append(np.append(-slope, 1))                  # theta - slope @ x
    rhs.append(10*short.sum() - slope @ plan)
    fresh = lp(cost, rows, rhs, presolve="off")
    master = again(master, rows=(rows[-1:], rhs[-1:])) if k else fresh
    count.append((master.iterations, fresh.iterations))
    plan = master.x[:10]

print("old basis  scratch  in rounds")
for first in range(0, 40, 10):
    warm, cold = np.mean(count[first:first + 10], axis=0)
    print(f"{warm:7.1f}{cold:10.1f}   {first + 1} to {first + 10}")

# %% One change at a time on the model of Meridia
from meridia import mini, whole

five = dict(regions=5, weeks=4)                # 7,616 rows
m = mini(**five)
c, A5, b5, ub = whole(m)
co2 = np.concatenate([0*m.cx] + [w.co2 for w in m.blocks])
more = np.where(b5 > 0, 1.1*b5, b5)            # every load 10% higher
dear = whole(mini(**five, gas_price=45))[0]    # gas was 40 $/MWh
simple = dict(solver="simplex", presolve="off")

changes = [  # name, the change, the new model, HiGHS: 1 dual, 4 primal
    ("a cap of 28 Mt of CO2", dict(rows=([-co2], [-28])),
     (c, whole(m, cap=28)[1], np.append(b5, -28)), 1),
    ("10% more load", dict(b=more), (c, A5, more), 1),
    ("gas at 45 $/MWh", dict(c=dear), (dear, A5, b5), 4)]
print("iterations, scratch = 100%")
for name, change, model5, method in changes:
    s = lp(c, A5, b5, ub, **simple)
    s.highs.setOptionValue("simplex_strategy", method)
    warm, fresh = again(s, **change), lp(*model5, ub, **simple)
    print(f"{warm.iterations/fresh.iterations:4.0%}  {name}")
