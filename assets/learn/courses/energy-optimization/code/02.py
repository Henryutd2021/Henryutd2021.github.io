"""Optimization and Economics of Energy Systems, session 2: Money over time

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/02-money-over-time.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The cost sheet for any discount rate
import numpy as np
from course_tools import load

def crf(rate, years):
    """Yearly payment for each $ of capital, over a number of years."""
    if rate == 0:
        return 1 / years                 # equal shares, no interest
    return rate / (1 - (1 + rate) ** -years)

rate = 0.07                              # per year, in real terms
sheet = load("cost_sheet")               # one entry per technology

print(f"k$/MW-yr at a rate of {rate:.0%}")
print("         capital  O&M  total")
for i, name in enumerate(sheet["plant"]):
    # $ per kW and thousand $ per MW are the same number
    capital = sheet["capex"][i] * crf(rate, sheet["life"][i])
    total = capital + sheet["fom"][i]
    print(f"{name:8s} {capital:7.0f} {sheet['fom'][i]:4.0f} {total:6.0f}")

# %% Net present value and internal rate of return
def npv(rate, payments):
    """Net present value; payments[t] is due at the end of year t."""
    year = np.arange(len(payments))              # 0, 1, 2, ...
    return np.sum(payments / (1 + rate) ** year)

def irr(payments, low, high):
    """The rate between low and high at which the NPV is zero.
    The NPV must have different signs at low and high."""
    positive_at_low = npv(low, payments) > 0
    for step in range(60):                # each step halves the interval
        middle = (low + high) / 2
        if (npv(middle, payments) > 0) == positive_at_low:
            low = middle                  # same sign as at low: move on
        else:
            high = middle                 # the sign has changed: turn back
    return middle

pump = np.array([-1000] + 20 * [110])     # $ today, then 20 savings
for r in [0.07, 0.09, 0.10]:
    print(f"NPV at {r:3.0%}: {npv(r, pump):7.2f} $")
print(f"internal rate: {irr(pump, 0, 1):.2%}")

# %% How much inflation makes the lease the better offer
from course_tools import chart

loan = np.array([-9.0] + 15 * [1.1])      # million $, for the lender
rate = irr(loan, 0, 1)                    # nominal, like the payments
print(f"the lease is a loan at {rate:.2%}")

# Inflation at which the council's 7% real is this nominal rate
equal = (1 + rate) / 1.07 - 1
print(f"equal cost at {equal:.1%} inflation")

# Value of the lease today when inflation is 0 to 6 percent
inflation = np.linspace(0, 0.06, 61)
lease = [1.1 / crf(1.07 * (1 + i) - 1, 15) for i in inflation]
purchase = [9.0 for i in inflation]
chart(100 * inflation, {"Lease": lease, "Purchase": purchase},
      xlabel="Inflation, % per year", ylabel="Million $ today")
