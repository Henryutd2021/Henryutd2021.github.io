"""Optimization and Economics of Energy Systems, Readiness check

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/readiness.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run its test
import numpy as np


def day_cost(demand):
    """Cost of a day in dollars; demand lists the MWh of each hour."""
    total = 0
    # Go through the hours of demand. Add the cost of each one to total.
    return total


# The test. You do not need to change anything below this line.
tests = [([50], 2000, "Each of the 50 MWh costs $40, none costs $60."),
         ([150], 7000, "100 MWh cost $40 each, only the other 50 cost $60."),
         ([50, 150], 9000, "The two hours cost $2,000 and $7,000.")]
slips = {2000: "It stops after the first hour: move return out of the loop.",
         7000: "Only the last hour counts: add to total, do not replace it.",
         10000: "Every hour has its own first 100 MWh. Price each on its own."}
for demand, cost, hint in tests:
    answer = day_cost(demand)
    if np.array_equal(answer, cost):
        continue
    if answer is None:
        hint = "It returns nothing. Its last line has to be: return total"
    elif np.ndim(answer) > 0:
        hint = "It returns a list. Return one number, the total."
    elif demand == [50, 150]:
        hint = slips.get(answer, hint)
    print(f"day_cost({demand}) is {answer}, it should be {cost}.")
    print(hint)
    break
else:  # no break: every test was passed
    total = day_cost([80, 120, 160, 100])
    print("The function is right.")
    print(f"A day with 80, 120, 160 and 100 MWh costs ${total:,.0f}.")
