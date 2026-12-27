"""Large-Scale Optimization for Energy Systems, session 16: Four methods, one instance

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/16-shoot-out.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% A record that keeps the best bounds
import time
import numpy as np

board = {}                              # for every team, a row per round

def post(team, began, lower, upper):
    """Add a round: seconds, best lower and upper bound. Return the gap."""
    rounds = board.setdefault(team, [])
    if rounds:
        lower, upper = max(lower, rounds[-1][1]), min(upper, rounds[-1][2])
    rounds.append((time.perf_counter() - began, lower, upper))
    return (upper - lower) / upper      # the costs here are positive

def show(team, unit="M$"):
    """The last line of a team's record."""
    lower, upper = board[team][-1][1:]
    print(f"gap {(upper - lower) / upper:.2%} after {len(board[team])} rounds")
    print(f"optimum from {lower:,.1f} to {upper:,.1f} {unit}")

# session 7: value of the master problem and cost of the plan it proposed
for bound, cost in ((750, 3450), (3000, 3900)):
    post("Session 7", time.perf_counter(), bound, cost)
show("Session 7", "$")

# %% The instance, and two questions per week
import scipy.sparse as sp
from meridia import lp, mini, qp, whole

m = mini(regions=3, weeks=4, step=6)          # periods of six hours
c, weeks = m.cx, m.blocks
n, B = len(c), len(weeks)
board.clear()

def cost_of(x):
    """Cost of the plan x in M$ a year, and its solved weeks."""
    runs = [lp(w.q, w.W, w.h - w.T @ x) for w in weeks]
    return c @ x + sum(r.cost for r in runs), runs

def own_plan(b, price):
    """What week b builds and runs alone if capacity costs it `price`."""
    w = weeks[b]
    top = np.append(m.ux, np.full(len(w.q), np.inf))
    return lp(np.append(price, w.q), sp.hstack([w.T, w.W]), w.h, top)

rows, cols = whole(m)[1].shape
print(f"{B} weeks share {n} capacities")
print(f"{rows:,} rows, {cols:,} columns in one piece")

# %% Benders: a cut from every week
def benders(target, limit=60):
    began, gap = time.perf_counter(), 1
    cost = np.append(c, np.ones(B))           # x, then one theta a week
    top = np.append(m.ux, np.full(B, np.inf))
    rows, right = [np.zeros(n + B)], [0]      # no cut yet, theta >= 0
    while gap > target and time.perf_counter() - began < limit:
        master = lp(cost, rows, right, top)
        total, runs = cost_of(master.x[:n])
        gap = post("Benders", began, master.cost, total)
        for b, run in enumerate(runs):
            row = np.zeros(n + B)             # theta_b + (pi T) x >= pi h
            row[:n], row[n + b] = run.dual @ weeks[b].T, 1
            rows.append(row)
            right.append(run.dual @ weeks[b].h)

benders(0.001)
show("Benders")

# %% Column generation: a plan from every week
def columns(target, limit=60):
    began, gap = time.perf_counter(), 1
    price = np.tile(c / B, (B, 1))            # first, every week pays a share
    A = [np.vstack([np.eye(n)] * B + [np.zeros((B, n))])]
    cost, right = [c], np.append(np.zeros(n * B), np.ones(B))
    while gap > target and time.perf_counter() - began < limit:
        lower = np.minimum(0, c - price.sum(axis=0)) @ m.ux
        for b in range(B):
            plan = own_plan(b, price[b])
            lower += plan.cost
            column = np.zeros((n * B + B, 1))
            column[n * b:n * b + n, 0] = -plan.x[:n]      # x >= mix of z
            column[n * B + b] = 1                         # weights add to 1
            A.append(column)
            cost.append([plan.cost - price[b] @ plan.x[:n]])
        top = np.append(m.ux, np.full(len(A) - 1, np.inf))
        master = lp(np.concatenate(cost), np.hstack(A), right, top,
                    equal=range(n * B, n * B + B))
        price = master.dual[:n * B].reshape(B, n)
        gap = post("Columns", began, lower, master.cost)

columns(0.001)
show("Columns")

# %% ADMM: a price and a penalty for every week
def near_plan(b, price, x, pull):
    """own_plan, but straying from x costs pull/2 (z - x)^2."""
    w, zero = weeks[b], np.zeros(len(weeks[b].q))
    s = qp(np.append(price - pull * x, w.q), np.append(pull, zero),
           sp.hstack([w.T, w.W]), w.h, np.append(m.ux, zero + np.inf))
    return np.maximum(s.x[:n], 0)

def admm(target, limit=60, rho=0.3):
    began, gap, pull = time.perf_counter(), 1, rho * c / B
    price = np.tile(c / B, (B, 1))            # the prices always add up to c
    z = np.array([own_plan(b, price[b]).x[:n] for b in range(B)])
    while gap > target and time.perf_counter() - began < limit:
        x = z.mean(axis=0)
        price += pull * (z - x)
        lower = sum(own_plan(b, price[b]).cost for b in range(B))
        gap = post("ADMM", began, lower, cost_of(x)[0])
        z = np.array([near_plan(b, price[b], x, pull) for b in range(B)])

admm(0.001)
show("ADMM")

# %% First order: 500 cheap steps per round
def first_order(target, limit=60, weight=3, steps=500):
    began, gap = time.perf_counter(), 1
    cost, A, right, top = whole(m)
    top = np.minimum(top, max(m.ux))          # no best plan needs more
    At = A.T.tocsr()
    step_z = 1 / weight / (abs(At) @ np.ones(len(right)))
    step_y = weight / (abs(A) @ np.ones(len(cost)))
    z, y = np.zeros(len(cost)), np.zeros(len(right))
    while gap > target and time.perf_counter() - began < limit:
        sum_z, sum_y = 0, 0
        for _ in range(steps):
            ahead = np.clip(z - step_z * (cost - At @ y), 0, top)
            y = np.maximum(0, y + step_y * (right - A @ (2 * ahead - z)))
            z = ahead
            sum_z, sum_y = sum_z + z, sum_y + y
        z, y = sum_z / steps, sum_y / steps   # restart from the mean
        lower = right @ y + np.minimum(0, cost - At @ y) @ top
        gap = post("First order", began, lower, cost_of(z[:n])[0])

first_order(0.001)
show("First order")

# %% The board of the referees
def rounds_to(team, target):
    for k, (_, lower, upper) in enumerate(board[team], 1):
        if upper - lower <= target * upper:
            return k
    return "none"

print("Rounds to      5%    1%  0.1%")
for team in board:
    counts = [rounds_to(team, g) for g in (0.05, 0.01, 0.001)]
    print(f"{team:<12}" + "".join(f"{k:>6}" for k in counts))

began = time.perf_counter()
answer = lp(*whole(m))                        # known to the referees only
seconds = time.perf_counter() - began
print(f"{answer.cost:,.1f} M$ is the optimal cost")
inside = [run[-1][1] <= answer.cost <= run[-1][2] for run in board.values()]
print(f"{sum(inside)} of {len(inside)} intervals contain it")
show_seconds = False                          # True: times of your computer
if show_seconds:
    for team, run in board.items():
        print(f"{run[-1][0]:.3f} s {team}")
    print(f"{seconds:.3f} s whole model")

# %% At which size does decomposition pay?
from course_tools import chart, load

runs = load("race_runs")                      # recorded on one computer
ratio = runs["big_benders"] / runs["big_whole"]
for k in (0, -1):                             # the smallest, the largest
    print(f"ratio {ratio[k]:.1f} at {runs['big_rows'][k]:,.0f} rows, "
          f"{runs['big_rounds'][k]:.0f} rounds")

chart([f"{s:.0f}" for s in runs["big_scenarios"]],
      {"Benders to 0.1% / whole model": ratio}, kind="bar",
      xlabel="Scenarios of twelve weeks each", ylabel="Ratio of the times",
      refs=[(1, "equal")])

# %% A profile from a table of times
def profile(times, tau):
    """Share of the instances (rows) that each method (column) solves
    within tau times the fastest time. A failure has the time inf."""
    fastest = times.min(axis=1, keepdims=True)
    return (times <= tau * fastest).mean(axis=0)

def seconds_to(case, method, target):
    """The time to a gap in the recorded runs."""
    hit = ((runs["case"] == case) & (runs["method"] == method)
           & (runs["upper"] - runs["lower"] <= target * runs["upper"]))
    return runs["seconds"][hit].min() if hit.any() else np.inf

hand = np.array([[10, 20, np.inf], [60, 30, 15], [80, 60, 20], [32, 24, 8]])
recorded = np.array([[seconds_to(i, s, 0.01) for s in range(4)]
                     for i in range(len(runs["regions"]))])
for names, times in (("ABC", hand), (runs["methods"][:4], recorded)):
    print("tau" + "".join(f"{name.split()[0]:>8}" for name in names))
    for tau in (1, 2, 3, 4, 8, 16, 32):
        shares = "".join(f"{v:8.0%}" for v in profile(times, tau))
        print(f"{tau:3}" + shares)
