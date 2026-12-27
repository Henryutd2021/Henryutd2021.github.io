"""Optimization and Economics of Energy Systems, Project

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/project.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Load one week and look for gaps
import cvxpy as cp
from course_tools import chart, load

island, sheet = load("island_2025"), load("cost_sheet")
running = dict(zip(sheet["plant"], sheet["cost"]))      # $/MWh

week = slice(7 * 24, 14 * 24)                           # 8 to 14 January
demand = island["load"][week]                           # MW
limits = {"Solar": 300 * island["solar"][week],         # MW, hour by hour
          "Base": 400, "Mid": 300, "Peaker": 200}       # MW

print(f"{len(demand)} hours, load {demand.min():.0f} to {demand.max():.0f} MW, "
      f"{demand.sum():,.0f} MWh")
dark = [day + 1 for day in range(365)
        if island["solar"][24 * day:24 * day + 24].max() == 0]
print("Days of the year without any sun in the record:", dark)

# %% Operate four plants and a store
def operate(demand, power=0, energy=0):
    """Least-cost operation with a store of `power` MW and `energy` MWh.
    The sun is that of `limits`: for another week, change `week` above."""
    hours, one_way = len(demand), 0.85 ** 0.5           # efficiency one way
    output = {p: cp.Variable(hours, nonneg=True) for p in limits}
    charge, discharge, stored, unserved = [
        cp.Variable(hours, nonneg=True) for _ in range(4)]
    balance = (sum(output.values()) + discharge - charge + unserved
               >= demand)
    before = cp.hstack([stored[-1:], stored[:-1]])      # the week repeats
    rules = [balance, charge <= power, discharge <= power, stored <= energy,
             stored == before + one_way * charge - discharge / one_way]
    rules += [output[p] <= limits[p] for p in limits]
    cost = (sum(running[p] * cp.sum(output[p]) for p in limits)
            + 10_000 * cp.sum(unserved))                # $
    cp.Problem(cp.Minimize(cost), rules).solve(solver=cp.HIGHS)
    plan = dict(output, charge=charge, discharge=discharge,
                stored=stored, unserved=unserved)
    return (cost.value, balance.dual_value,
            {name: x.value for name, x in plan.items()})

power, energy = 50, 200                                 # MW, MWh
cost_0, price_0, _ = operate(demand)
cost, price, plan = operate(demand, power, energy)
print(f"Cost of the week: {cost_0:,.0f} $, with the store {cost:,.0f} $")

# %% Test the balance, the limits, the store and one price
met = (sum(plan[p] for p in limits) + plan["discharge"] - plan["charge"]
       + plan["unserved"])
print(f"Balance: largest gap in any hour {abs(met - demand).max():.3f} MW")

top = {**limits, "charge": power, "discharge": power, "stored": energy}
inside = all((plan[k] >= -1e-6).all() and (plan[k] <= top[k] + 1e-6).all()
             for k in top)
print(f"Limits: every quantity lies between zero and its limit: {inside}")

ratio = plan["discharge"].sum() / plan["charge"].sum()
print(f"Store: {ratio:.3f} MWh out for each MWh in")

hour = 24 + 19                                          # 9 January, 7 p.m.
more = demand.copy()
more[hour] += 1                                         # one more megawatt
print(f"Price at 7 p.m. on 9 January: {price[hour]:.2f} $/MWh; "
      f"one more MW costs {operate(more, power, energy)[0] - cost:.2f} $")

day = slice(24, 48)
chart(range(24), {"Without the store": price_0[day],
                  "With the store": price[day]}, kind="step",
      xlabel="Hour of 9 January 2025", ylabel="$ per MWh", ymin=0)
