"""Optimization and Economics of Energy Systems, session 25: Planner and operator pass notes

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/25-benders.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The operator: one plan in, two numbers out
import cvxpy as cp
import numpy as np

demand = np.array([100, 60])     # MW in the two blocks of the winter
hours = np.array([1, 3])         # length of each block
buy = 30                         # $ per MWh of shortfall

def operate(plan):
    """The operating cost of a plan, and what one more megawatt saves."""
    short = cp.Variable(2, nonneg=True)              # MW bought in each block
    enough = short >= demand - plan                  # the plan is on the right
    problem = cp.Problem(cp.Minimize(buy * hours @ short), [enough])
    problem.solve(solver=cp.HIGHS)
    return problem.value, np.array([enough.dual_value.sum()])

for plan in (0, 70):
    cost, saves = operate(plan)
    print(f"plan {plan:2d} MW: operation costs ${cost:,.0f}, "
          f"one more MW saves ${saves[0]:.0f}")

# %% The planner: notes, two bounds, a stopping rule
def exchange(operate, build, tolerance):
    """The planner's side. It knows what a megawatt costs and can ask the
    operator. It never sees the hours. Returns the best plan and the log."""
    notes, log, upper = [], [], np.inf
    while True:
        # Master problem: the plan that is cheapest according to the notes
        x = cp.Variable(len(build), nonneg=True)
        theta = cp.Variable(nonneg=True)
        cuts = [theta >= cost - saves @ (x - sent)
                for sent, cost, saves in notes]
        master = cp.Problem(cp.Minimize(build @ x + theta), cuts)
        master.solve(solver=cp.HIGHS)
        plan, lower = x.value, master.value
        # Subproblem: one plan out, two numbers back
        cost, saves = operate(plan)
        if build @ plan + cost < upper:
            best, upper = plan, build @ plan + cost
        log.append((plan, lower, upper))
        if upper - lower <= tolerance:
            return best, log
        notes.append((plan, cost, saves))

best, log = exchange(operate, np.array([50]), tolerance=0.01)
for plan, lower, upper in log:
    print(f"plan {plan[0]:3.0f} MW, bounds {lower:6,.0f} and {upper:6,.0f} $")

# %% The island's operator, by merit order
from course_tools import chart, load

year = np.sort(load("island_2025")["load"])[::-1]    # MW, highest hour first
edges = [0, 24, 120, 360, 720, 1200, 2000, 3000, 4000, 5200, 6400, 7600, 8760]
length = np.diff(edges)                              # hours in each block
block = np.array([year[a:b].mean() for a, b in zip(edges, edges[1:])])
run = np.array([10, 40, 100])           # $ per MWh: Base, Mid, Peaker
lost = 10_000                           # $ per MWh of load not served

def island_operator(plan):
    """Cost of the year, and what one more MW of each plant saves, in M$."""
    before = np.cumsum(plan) - plan                  # MW of cheaper plants
    output = np.clip(block[:, None] - before, 0, plan)    # MW, block by plant
    short = np.maximum(block - plan.sum(), 0)        # MW not served
    last = (run * (output > 1e-6)).max(axis=1)       # cost of the last MW used
    last = np.where(short > 1e-6, lost, last)
    cost = length @ (output @ run + lost * short)
    saves = length @ np.maximum(last[:, None] - run, 0)   # the MW it replaces
    return cost / 1e6, saves / 1e6

cost, saves = island_operator(np.array([400, 300, 200]))
print(f"400, 300, 200 MW: operation costs {cost:.1f} M$ a year")
print(f"one more MW of Peaker saves ${saves[2] * 1e6:,.0f} a year")

# %% Planned by notes, and by one linear program
build = np.array([339, 159, 99]) / 1000      # M$ per MW per year
best, log = exchange(island_operator, build, tolerance=0.001)
print(f"{len(log)} rounds: {log[-1][2]:.2f} M$ a year with", best.round(), "MW")

# The same problem as one linear program, with the data of both offices
K, short = cp.Variable(3, nonneg=True), cp.Variable(12, nonneg=True)
P = cp.Variable((3, 12), nonneg=True)
cost = build @ K + length @ (run @ P + lost * short) / 1e6
rows = [cp.sum(P, axis=0) + short >= block] + [P[i] <= K[i] for i in range(3)]
whole = cp.Problem(cp.Minimize(cost), rows)
whole.solve(solver=cp.HIGHS)
print(f"one program: {whole.value:.2f} M$ a year with", K.value.round(), "MW")

plans = np.array([plan for plan, lower, upper in log]) + 0.0
start = np.arange(len(log)) + 0.5            # the bar of round 1 is 0.5 to 1.5
chart(start, {"Base": plans[:, 0], "Mid": plans[:, 1], "Peaker": plans[:, 2]},
      kind="stack", xlabel="Round", ylabel="Capacity proposed, MW")
