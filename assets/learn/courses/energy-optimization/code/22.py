"""Optimization and Economics of Energy Systems, session 22: The next megawatt of solar is worth less

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/22-wind-solar-storage.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The staircase from the prices of the dispatch
import cvxpy as cp
import numpy as np

hours = np.array([2000, 6760])      # sunny and dark hours of the year
sun = np.array([0.8, 0.0])          # output of one megawatt of solar, MW

def prices(solar, yearly_cost=0):
    """Prices of a sunny and a dark hour. `solar` is a number of megawatts
    or a cvxpy variable, which is then chosen at its yearly cost."""
    base = cp.Variable(2, nonneg=True)           # MW, sunny and dark
    mid = cp.Variable(2, nonneg=True)
    used = cp.Variable(2, nonneg=True)           # solar output, MW
    balance = base + mid + used >= 1000
    limits = [base <= 700, mid <= 400, used <= sun * solar]
    cost = hours @ (10 * base + 40 * mid) + yearly_cost * solar
    cp.Problem(cp.Minimize(cost), [balance] + limits).solve(solver=cp.HIGHS)
    return balance.dual_value / hours    # one row stands for many hours

for solar in (374, 376, 1249, 1251):
    value = np.sum(hours * sun * prices(solar))      # no running cost
    print(f"{value:7,.0f} $ for the next megawatt after {solar:5,} MW")
size = cp.Variable(nonneg=True)
sunny = prices(size, yearly_cost=50_000)[0]
print(f"{size.value:7.0f} MW in the plan, sunny price {sunny:.2f} $/MWh")

# %% What the next megawatt of solar earns on the island
from course_tools import chart, load

island = load("island_2025")
demand, solar = island["load"], island["solar"]      # MW, MW per MW built
ranked = np.repeat([10_000, 100, 40, 10], [10, 990, 5000, 2760])    # $ per MWh

def hourly_prices(installed):
    """Prices if Base, Mid and Peaker are chosen anew for this much solar."""
    residual = demand - installed * solar
    price = np.empty(8760)
    price[np.argsort(-residual, kind="stable")] = ranked    # highest first
    price[residual < 0] = 0                                 # curtailed
    return price

print("next MW  earns  average  value  after")
print("k$/year  $/MWh    price  factor    MW")
for installed in (50, 100, 200, 400, 800):
    price = hourly_prices(installed)
    value, average = solar @ price, price.mean()     # $ per MW per year
    earned = value / solar.sum()                     # $ per MWh
    print(f"{value / 1000:7.0f} {earned:6.0f} {average:8.2f} "
          f"{earned / average:7.2f} {installed:5}")

# %% Which hours pay for solar
names = {10_000: "Unserved", 100: "Peaker", 40: "Mid", 10: "Base"}
sizes, parts = range(50, 1001, 50), {name: [] for name in names.values()}
for installed in sizes:
    price = hourly_prices(installed)
    for level, name in names.items():        # who sets the price of the hour
        paid = (solar * price)[price == level].sum() / 1000      # k$ per year
        parts[name].append(round(paid, 1))
chart(sizes, parts, kind="stack", xlabel="MW", refs=[(71, "cost of solar")],
      ylabel="Next megawatt, k$ per year")

for k in (0, 3, 7):
    total = sum(parts[name][k] for name in parts)
    print(f"{parts['Unserved'][k] / total:4.0%} of the value is paid in the "
          f"hours of shortage, with {sizes[k]} MW")

# %% The plan with wind, solar and a battery, for any set of hours
fixed = np.array([339, 159, 99, 138, 71])    # k$ per MW-yr: Base ... Solar
running = np.array([10, 40, 100, 0, 0])      # $ per MWh

def plan(hours, weight, period, built=None):
    """Least-cost plan for these hours. The battery ends every period at the
    level at which it began. With `built`, only the dispatch is optimized."""
    n = len(hours)
    K, B = cp.Variable(5, nonneg=True), cp.Variable(nonneg=True)     # MW
    P = cp.Variable((5, n), nonneg=True)
    lost, charge, out, stored = [cp.Variable(n, nonneg=True) for _ in range(4)]
    before = np.arange(n) - 1
    before[::period] += period               # last hour of the same period
    share = [1, 1, 1, island["wind"][hours], island["solar"][hours]]
    rules = [P[i] <= share[i] * K[i] for i in range(5)]
    supply = sum(P[i] for i in range(5)) + out + lost
    rules += [supply >= demand[hours] + charge,
              stored == stored[before] + 0.85 * charge - out,
              charge <= B, out <= B, stored <= 4 * B]
    if built is not None:
        rules += [K == built[0], B == built[1]]
    cost = fixed @ K + 124 * B + (running @ P + 10_000 * lost) @ weight / 1000
    cp.Problem(cp.Minimize(cost), rules).solve(solver=cp.HIGHS)
    return cost.value / 1000, (K.value, B.value), lost.value @ weight

# %% Plan on a few weeks, test on all hours
year = np.arange(52 * 168).reshape(52, 168)          # the hours of each week

def typical_weeks(count):
    """Cut the year into blocks, take the week closest to each block's mean."""
    data = np.stack([demand / 1000, island["wind"], island["solar"]])[:, year]
    weeks, weight = [], []
    for block in np.array_split(np.arange(52), count):
        gap = data[:, block] - data[:, block].mean(axis=1, keepdims=True)
        weeks.append(block[(gap ** 2).sum(axis=(0, 2)).argmin()])
        weight.append(len(block))
    return weeks, weight

def study(name, weeks, weight):
    each_hour = np.repeat(weight, 168) * 8760 / 8736     # 52 weeks: 8,736 h
    promise, built, _ = plan(year[weeks].ravel(), each_hour, 168)
    cost, _, lost = plan(np.arange(8760), np.ones(8760), 8760, built)
    print(f"{promise:7.1f} {cost:9.1f} {lost:9,.0f}   {name}")

print("million $ a year     MWh not")
print("promise  all hours   served")
weeks, weight = typical_weeks(4)
study("four typical weeks", weeks, weight)
study("with the peak week", weeks + [29], [13, 13, 12, 13, 1])
