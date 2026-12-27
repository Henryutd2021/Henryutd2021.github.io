"""Optimization and Economics of Energy Systems, session 16: What is stored energy worth?

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/16-storage.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The schedule and its values from the solver
import cvxpy as cp

price = [20, 10, 60, 50]                # $ per MWh in the four hours
power, capacity = 1, 2                  # MW, MWh
eff_in, eff_out = 0.8, 1.0              # charging and discharging

buy = cp.Variable(4, nonneg=True)       # MW at the meter
sell = cp.Variable(4, nonneg=True)      # MW at the meter
stored = cp.Variable(5, nonneg=True)    # MWh: at the start, then each hour
balance = stored[1:] == stored[:-1] + eff_in * buy - sell / eff_out
limits = [buy <= power, sell <= power, stored <= capacity]
ends = [stored[0] == 0, stored[4] >= stored[0]]
profit = price @ (sell - buy)
model = cp.Problem(cp.Maximize(profit), [balance] + limits + ends)
model.solve(solver=cp.HIGHS)

value = balance.dual_value              # $ per MWh stored
print("hour  price   buys  sells  stored  value  buy below  sell above")
for t in range(4):
    print(f"{t + 1:4d}  {price[t]:5d}  {buy.value[t]:5.1f}  "
          f"{sell.value[t]:5.1f}  {stored.value[t + 1]:6.1f}  {value[t]:5.2f}"
          f"  {eff_in * value[t]:9.2f}  {value[t] / eff_out:10.2f}")
print(f"profit ${model.value:.2f}")

# %% The check as a function, and the three reports
def accounts(buy, sell, stored, eff_in=0.8, eff_out=1.0):
    """Do the two meters and the store agree over the whole horizon?"""
    entered = eff_in * buy.sum() - sell.sum() / eff_out     # MWh
    balanced = abs(entered - (stored[-1] - stored[0])) < 1e-6
    refilled = stored[-1] >= stored[0] - 1e-6
    return balanced, refilled

# What each program does: factor on purchases, MWh at the start,
# and whether it has an end condition
programs = [(1 / 0.8, 0, True), (0.8, 0, True), (0.8, 0.5, False)]
print("report  profit  bought   sold  balance  end condition")
for number, (factor, start, refill) in enumerate(programs, start=1):
    rules = limits + [stored[0] == start]
    rules.append(stored[1:] == stored[:-1] + factor * buy - sell / eff_out)
    if refill:
        rules.append(stored[4] >= stored[0])
    model = cp.Problem(cp.Maximize(profit), rules)
    model.solve(solver=cp.HIGHS)
    tests = accounts(buy.value, sell.value, stored.value, eff_out=eff_out)
    words = ["holds" if ok else "FAILS" for ok in tests]
    print(f"{number:6d}  {model.value:6.2f}  {buy.value.sum():6.3f}"
          f"  {sell.value.sum():5.3f}  {words[0]:7s}  {words[1]}")

# %% A small battery at given prices
import numpy as np
from course_tools import chart, load

start = 159 * 24                        # Monday, 9 June, 0:00
week = load("island_2025")["load"][start : start + 7 * 24]      # MW
week = week + 0.5      # off the exact steps at 400 and 700 MW, where the
                       # price of an hour is not unique
before = np.where(week > 700, 100, 40)  # the plant at the margin: Mid, Peaker

def trade(price, power, capacity, eff_in):
    """Best schedule of a price-taker; empty at the start, eff_out is 1."""
    T = len(price)
    buy, sell = cp.Variable(T, nonneg=True), cp.Variable(T, nonneg=True)
    stored = cp.Variable(T + 1, nonneg=True)
    balance = stored[1:] == stored[:-1] + eff_in * buy - sell
    rules = [balance, buy <= power, sell <= power, stored <= capacity,
             stored[0] == 0]
    model = cp.Problem(cp.Maximize(price @ (sell - buy)), rules)
    model.solve(solver=cp.HIGHS)
    return model.value, buy.value, sell.value, stored.value, balance.dual_value

earned, bought, sold, level, value = trade(before, 1, 4, 0.85)
assert all(accounts(bought, sold, level, eff_in=0.85)), "energy is missing"
print(f"1 MW and 4 MWh earn ${earned:,.0f} in the week")
print(f"bought {bought.sum():.2f} MWh, sold {sold.sum():.2f} MWh")
tuesday = value[24:48]                  # $ per MWh stored
print(f"value of stored energy on Tuesday: {tuesday.min():.2f} at night, "
      f"{tuesday.max():.2f} in the peak")

# %% The battery inside the dispatch
running_cost = np.array([10, 40, 100])  # $ per MWh: Base, Mid, Peaker
plants = np.array([400, 300, 200])      # MW

def island(power):
    """Cost of the week and price of each hour, with a 4-hour battery."""
    T = len(week)
    P = cp.Variable((3, T), nonneg=True)
    buy, sell = cp.Variable(T, nonneg=True), cp.Variable(T, nonneg=True)
    stored = cp.Variable(T + 1, nonneg=True)
    served = cp.sum(P, axis=0) + sell >= week + buy
    rules = [served, stored[1:] == stored[:-1] + 0.85 * buy - sell,
             buy <= power, sell <= power, stored <= 4 * power,
             stored[0] == 0] + [P[i] <= plants[i] for i in range(3)]
    model = cp.Problem(cp.Minimize(running_cost @ cp.sum(P, axis=1)), rules)
    model.solve(solver=cp.HIGHS)
    return model.value, served.dual_value

cost_before, _ = island(0)
cost_after, after = island(100)
print(f"cost of the week: ${cost_before:,.0f}, then ${cost_after:,.0f}")
print(f"hours at $100: {(before > 99).sum()}, then {(after > 99).sum()}")
old, new = (trade(price, 100, 400, 0.85)[0] for price in (before, after))
print(f"best profit: ${old:,.0f} at the old prices, ${new:,.0f} at the new")
two = slice(3 * 24, 5 * 24)             # for the chart: Thursday and Friday
chart(range(48), {"Price before": before[two], "Price after": after[two]},
      kind="step", ymin=0, xlabel="Hours from Thursday, 0:00",
      ylabel="$ per MWh")
