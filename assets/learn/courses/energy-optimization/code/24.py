"""Optimization and Economics of Energy Systems, session 24: A cap and a tax are the same line

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/24-carbon.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Find every optimal dispatch of a tax
import cvxpy as cp
import numpy as np

cost = np.array([20, 50])               # coal and gas, $ per MWh
rate = np.array([1.0, 0.4])             # t per MWh
power = cp.Variable(2, nonneg=True)     # MW for one hour
tonnes = rate @ power
rules = [cp.sum(power) >= 100, power <= 80]

def solve(goal, extra):
    cp.Problem(goal, rules + extra).solve(solver=cp.HIGHS)
    coal, gas = power.value
    print(f"{tonnes.value:4.0f} t with coal {coal:.0f} and gas {gas:.0f} MW")

cap = tonnes <= 70
solve(cp.Minimize(cost @ power), [cap])
print(f"{cap.dual_value:4.0f} $ for one tonne less")

taxed = (cost + cap.dual_value * rate) @ power       # the tax is this price
least = cp.Problem(cp.Minimize(taxed), rules).solve(solver=cp.HIGHS)
print(f"{least:,.0f} $ with the tax, between")
solve(cp.Minimize(tonnes), [taxed <= least])         # least emissions
solve(cp.Maximize(tonnes), [taxed <= least])         # most emissions

# %% The plan of session 22, with its emissions
from course_tools import chart, load

island = load("island_2025")
demand = island["load"]                           # MW
fixed = np.array([339, 159, 99, 138, 71, 124])    # k$ per MW-yr, battery last
running = np.array([10, 40, 100, 0, 0])           # $ per MWh
rates = np.array([0, 0.37, 0.55, 0, 0])           # t per MWh

def island_plan(hours, weight, period):
    """Variables, rules, cost (k$) and emissions (thousand t) of a plan."""
    n = len(hours)
    K, P = cp.Variable(6, nonneg=True), cp.Variable((5, n), nonneg=True)  # MW
    lost, charge, out, stored = [cp.Variable(n, nonneg=True) for _ in range(4)]
    before = np.arange(n) - 1
    before[::period] += period                    # last hour of the period
    share = [1, 1, 1, island["wind"][hours], island["solar"][hours]]
    rules = [P[i] <= share[i] * K[i] for i in range(5)]
    supply = sum(P[i] for i in range(5)) + out + lost
    rules += [supply >= demand[hours] + charge,
              stored == stored[before] + 0.85 * charge - out,
              charge <= K[5], out <= K[5], stored <= 4 * K[5]]
    cost = fixed @ K + (running @ P + 10_000 * lost) @ weight / 1000
    return K, P, lost, rules, cost, rates @ P @ weight / 1000

# %% One more row and one more term
weeks = np.array([5, 23, 30, 50, 29])             # the weeks of session 22
hours = (168 * weeks[:, None] + np.arange(168)).ravel()
weight = np.repeat([13, 13, 12, 13, 1], 168) * 8760 / 8736
K, P, lost, rules, cost, tonnes = island_plan(hours, weight, period=168)

cap, tax = cp.Parameter(nonneg=True), cp.Parameter(nonneg=True)
limit = tonnes <= cap                             # one more row
goal = cp.Minimize(cost + tax * tonnes)           # one more term
model = cp.Problem(goal, rules + [limit])

def plan(cap_is=1e6, tax_is=0):
    """Cost (million $), emissions (thousand t), price of a tonne ($)."""
    cap.value, tax.value = cap_is, tax_is         # 1e6 is no limit
    model.solve(solver=cp.HIGHS)
    return cost.value / 1000, tonnes.value, limit.dual_value

print(f"{plan()[1]:5.1f} thousand t without a rule")
price = plan(cap_is=60)[2]                        # shadow price of the cap
for level in (price - 0.01, price + 0.01):
    print(f"{plan(tax_is=level)[1]:5.1f} thousand t, tax ${level:.2f}")

# %% Ten caps and the cost of each
caps = range(10, 101, 10)                         # thousand tonnes a year
found = [plan(cap_is=size) for size in caps]

print("cap, least cost, last tonne")
for k in (9, 5, 2, 0):
    value, _, price = found[k]
    print(f"{caps[k]:3}: {value:.1f} million $, {price:3.0f} $/t")
chart(caps, {"Least cost": [value for value, _, _ in found]},
      xlabel="Cap, thousand tonnes a year", ylabel="Million $ a year")

# %% The plants of the plan in the whole year
chosen = plan(cap_is=60)[2]                       # $ per tonne
built = K.value                                   # MW, for 60,000 t
capacity, _, unserved, limits, paid, emitted = island_plan(
    np.arange(8760), np.ones(8760), period=8760)
limits += [capacity == built]

for name, term, extra in (("cap", 0, [emitted <= 60]), ("tax", chosen, [])):
    goal = cp.Minimize(paid + term * emitted)
    cp.Problem(goal, limits + extra).solve(solver=cp.HIGHS)
    print(f"{paid.value / 1000:6.1f} million $ under the {name}")
    print(f"{emitted.value:6.1f} thousand tonnes")
    print(f"{unserved.value.sum():6,.0f} MWh not served")
