"""Optimization and Economics of Energy Systems, session 4: From words to algebra

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/04-words-to-algebra.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The model of the campus
import cvxpy as cp
import numpy as np

def campus(demand, energy_price, power=2, energy=4):
    """The cheapest plan with a battery of `power` MW and `energy` MWh."""
    hours = len(demand)
    draw = cp.Variable(hours, nonneg=True)         # from the grid, MW
    charge = cp.Variable(hours, nonneg=True)       # into the battery, MW
    discharge = cp.Variable(hours, nonneg=True)    # out of the battery, MW
    stored = cp.Variable(hours, nonneg=True)       # at the end of an hour, MWh
    peak = cp.Variable()                           # billed peak, MW
    before = cp.hstack([0, stored[:-1]])           # at the start of an hour
    constraints = [draw + discharge >= demand + charge,
                   stored == before + charge - discharge,
                   charge <= power, discharge <= power, stored <= energy,
                   peak >= draw]                   # one row for each hour
    bill = energy_price @ draw + 10_000 * peak     # $
    cp.Problem(cp.Minimize(bill), constraints).solve(solver=cp.HIGHS)
    return bill.value, peak.value, draw.value, stored.value

demand, energy_price = np.array([3, 5, 9, 4]), np.array([40, 50, 50, 40])
bill, peak, draw, stored = campus(demand, energy_price)
print("draw in MW:", draw.round(1), " stored in MWh:", stored.round(1))
print(f"p = {peak:.1f} MW, bill ${bill:,.0f}")
print(f"without a battery ${campus(demand, energy_price, power=0)[0]:,.0f}")

# %% One week instead of four hours
from course_tools import chart, load

start = 250 * 24                             # Monday, 8 September, 0:00
week = load("island_2025")["load"][start : start + 7 * 24]
demand = 9 * week / week.max()               # MW
energy_price = 30 + 20 * week / week.max()   # $ per MWh, 50 at the peak

for energy in (4, 8, 16, 24):
    peak = campus(demand, energy_price, energy=energy)[1]
    print(f"battery of 2 MW and {energy:2d} MWh: peak {peak:.2f} MW")

draw = campus(demand, energy_price, energy=4)[2]
print(f"hours above 7 MW on Friday: {(demand[96:120] > 7).sum()}")
chart(np.arange(7 * 24) / 24, {"Load": demand, "Grid draw": draw},
      kind="step", xlabel="Days from Monday, 0:00", ylabel="MW", ymin=0)

# %% Remove one device at a time
def hub(unit=10, pump=2, boiler=100):
    """Least cost of the hour, with limits on the inputs in MW."""
    grid = cp.Variable(nonneg=True)          # power from the grid, MW
    gas_unit = cp.Variable(nonneg=True)      # gas into the unit, MW
    gas_boiler = cp.Variable(nonneg=True)    # gas into the boiler, MW
    power_pump = cp.Variable(nonneg=True)    # power into the heat pump, MW
    constraints = [
        grid + 0.4 * gas_unit >= 10 + power_pump,                    # power
        0.5 * gas_unit + 0.8 * gas_boiler + 3 * power_pump >= 12,    # heat
        gas_unit <= unit, power_pump <= pump, gas_boiler <= boiler]
    cost = 60 * grid + 20 * (gas_unit + gas_boiler)
    model = cp.Problem(cp.Minimize(cost), constraints)
    model.solve(solver=cp.HIGHS)
    if model.status == "optimal":
        return f"${model.value:.0f}"
    return model.status

print("all devices:         ", hub())
print("no cogeneration unit:", hub(unit=0))
print("no heat pump:        ", hub(pump=0))
print("no boiler:           ", hub(boiler=0))
