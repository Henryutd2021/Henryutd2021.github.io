"""Optimization and Economics of Energy Systems, session 26: Plan for the average year, regret it in most

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/26-two-stage.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One function gives all three values
import cvxpy as cp
import numpy as np

demand, chance = [60, 100], [0.5, 0.5]    # MW; mild and cold winter

def program(demand, chance, plan=None):
    """Extensive form: least expected cost in $, and its plan in MW."""
    x = cp.Variable(nonneg=True)                    # one plan for all winters
    short = cp.Variable(len(demand), nonneg=True)   # one shortfall per winter
    rules = [short >= np.array(demand) - x]
    if plan is not None:                            # evaluate a given plan
        rules.append(x == plan)
    cost = 10 * x + 30 * np.array(chance) @ short
    problem = cp.Problem(cp.Minimize(cost), rules)
    problem.solve(solver=cp.HIGHS)
    return problem.value, float(x.value)

rp, best = program(demand, chance)
promise, average = program([np.dot(chance, demand)], [1])
eev, _ = program(demand, chance, plan=average)
ws = sum(p * program([d], [1])[0] for d, p in zip(demand, chance))
print(f"${rp:,.0f} stochastic plan, {best:.0f} MW")
print(f"${eev:,.0f} plan for the mean, {average:.0f} MW")
print(f"${promise:,.0f} promised for that plan")
print(f"${ws:,.0f} with perfect information")

# %% The island: one plan, an operation for every year
from course_tools import load

year = np.sort(load("island_2025")["load"])[::-1]    # MW, highest hour first
edges = [0, 24, 120, 360, 720, 1200, 2000, 3000, 4000, 5200, 6400, 7600, 8760]
hours = np.diff(edges)                               # length of 12 blocks
block = np.array([year[a:b].mean() for a, b in zip(edges, edges[1:])])
build = np.array([339, 159, 99]) / 1000    # M$ per MW-yr: Base, Mid, Peaker

def expand(years, plan=None):
    """Expected cost, plan, and cost in every year; in M$ a year and MW."""
    K = cp.Variable(3, nonneg=True)                  # before the loop
    expected, costs, rules = 0, [], []
    for chance, level, mid in years:
        P = cp.Variable((3, 12), nonneg=True)        # MW, in this year
        short = cp.Variable(12, nonneg=True)
        rules += [cp.sum(P, axis=0) + short >= level * block]
        rules += [P[i] <= K[i] for i in range(3)]
        run = np.array([10, mid, 100])               # $ per MWh
        costs.append(build @ K + hours @ (run @ P + 10_000 * short) / 1e6)
        expected += chance * costs[-1]
    if plan is not None:
        rules.append(K == plan)
    problem = cp.Problem(cp.Minimize(expected), rules)
    problem.solve(solver=cp.HIGHS)
    return problem.value, K.value, np.array([c.value for c in costs])

mean_plan = expand([(1, 1.0, 40)])[1]
print(mean_plan.round(), "MW, mean year")

# %% Both plans in all three years
# chance of the year, load against 2025, running cost of Mid in $/MWh
years = [(0.25, 0.9, 20), (0.50, 1.0, 40), (0.25, 1.1, 60)]
rp, best, costs = expand(years)
eev, _, mean_costs = expand(years, plan=mean_plan)
least = np.array([expand([(1, level, mid)])[0] for _, level, mid in years])
ws = sum(p * cost for (p, _, _), cost in zip(years, least))

print(best.round(), "MW, all years")
print(f"VSS  {eev - rp:4.1f} M$ a year")
print(f"EVPI {rp - ws:4.1f} M$ a year")
print("mean   all    least  M$ a year")
for name, a, b, c in zip(["low", "average", "high"], mean_costs, costs, least):
    print(f"{a:.1f}  {b:.1f}  {c:.1f}  {name}")

# %% Which uncertainty matters?
chances = (0.25, 0.50, 0.25)
cases = {"cost of Mid": zip(chances, (1, 1, 1), (20, 40, 60)),
         "load": zip(chances, (0.9, 1, 1.1), (40, 40, 40)),
         "both": years}

print("VSS and EVPI (M$) if uncertain:")
for name, case in cases.items():
    case = list(case)
    rp = expand(case)[0]
    eev = expand(case, plan=mean_plan)[0]
    ws = sum(p * expand([(1, level, mid)])[0] for p, level, mid in case)
    vss = max(eev - rp, 0)            # never negative, up to rounding
    print(f"{vss:.1f} and {rp - ws:4.1f}  {name}")
