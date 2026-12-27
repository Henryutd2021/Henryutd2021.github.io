"""Optimization and Economics of Energy Systems, session 27: Audit day

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/27-audit-day.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The battery, with and without the end condition
import cvxpy as cp

def battery(price, start=1, refill=False):
    """Best schedule of 1 MW and 2 MWh; refill adds the end condition."""
    buy, sell, stored = [cp.Variable(4, nonneg=True) for _ in range(3)]
    before = cp.hstack([[start], stored[:3]])       # MWh before each hour
    rules = [stored == before + 0.8 * buy - sell,
             buy <= 1, sell <= 1, stored <= 2]
    if refill:
        rules.append(stored[3] >= start)
    model = cp.Problem(cp.Maximize(price @ (sell - buy)), rules)
    model.solve(solver=cp.HIGHS)
    return model.status, model.value, buy.value, sell.value

status, profit, buy, sell = battery([20, 10, 60, 50])
print(f"{status}, profit {profit:.0f} $")
print(f"bought {buy.sum():.2f}, sold {sell.sum():.2f} MWh")

# %% One line for each check
def check(name, expected, found):
    """One line of the audit. Write the expected value before the run."""
    passed = abs(found - expected) <= 1e-6 * max(1, abs(expected))
    word = "passed" if passed else "failed"
    print(f"{word}  {expected:6.2f} {found:6.2f}  {name}")

constant = [50, 50, 50, 50]                         # $ per MWh
print("      expected  found")
for refill in (False, True):
    status, profit, buy, sell = battery([20, 10, 60, 50], refill=refill)
    print(f"{status}, profit {profit:.0f} $")
    check("MW above the limit", 0, max(buy.max(), sell.max(), 1) - 1)
    check("MWh sold, not stored", 0, max(sell.sum() - 0.8 * buy.sum(), 0))
    check("$ at a constant price", 0, battery(constant, refill=refill)[1])

# %% The program of the farm, as it was handed over
import cvxpy as cp
import numpy as np

use = np.array([20, 10, 20, 70, 40, 50, 30, 20, 30, 80, 40, 30.])   # kW
price = np.array([5, 4, 8, 16, 11, 8, 7, 10, 20, 30, 13, 9.])  # cents/kWh

def farm(use, price):
    """Least cost of the day, value of energy, and the plan."""
    price /= 100                                    # $ per kWh
    engine, charge, discharge, stored = [
        cp.Variable(12, nonneg=True) for _ in range(4)]
    grid = cp.Variable(12)                          # above 0: bought
    before = cp.hstack([[40], stored[:11]])         # 40 kWh at midnight
    balance = engine + grid + discharge - charge == use
    rules = [balance, engine <= 60, grid <= 40, charge <= 20,
             discharge <= 20, stored <= 80,
             stored == before + 0.9 * charge - discharge]
    cost = 2 * (price @ grid + 0.12 * cp.sum(engine))
    model = cp.Problem(cp.Minimize(cost), rules)
    model.solve(solver=cp.HIGHS)
    plan = {"engine": engine, "grid": grid, "charge": charge,
            "discharge": discharge, "stored": stored}
    plan = {name: x.value for name, x in plan.items()}
    return model.value, -balance.dual_value, plan

cost, value, plan = farm(use, price)
print(f"{cost:.2f} $ for the day, optimal")
print(f"{value[9]:.2f} $ for 1 kWh more at 6 p.m.")
