"""Optimization and Economics of Energy Systems, Problem set 1: models, money and screening curves

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/ps1.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the test
from course_tools import load

# fixed cost in $ per MW per year, running cost in $ per MWh
plants = {"Base": (339e3, 10), "Mid": (159e3, 40),
          "Peaker": (99e3, 100), "Unserved": (0, 10000)}


def mix(demand, options):
    """The cheapest capacities in MW, and the cost of all hours in $."""
    size, cost = {name: 0 for name in options}, 0
    # Sort the hours by their load. The slice of load between two
    # neighbors in this list runs in a known number of hours. Give it
    # to the option that serves it at the least cost.
    return size, cost


# The test. You do not need to change anything below this line.
year = load("island_2025")["load"]
tests = [("four hours, checked by hand", [70, 100, 70, 40],
          {"A": (30, 5), "B": (10, 14)}, "A", 70, 4070),
         ("session 3 with the load of 2025", year,
          plants, "Base", 566, 324.787e6)]
for what, demand, options, name, capacity, total in tests:
    size, cost = mix(demand, options)
    if abs(size[name] - capacity) > 0.5 or abs(cost/total - 1) > 1e-5:
        print(f"Not yet: {what}.")
        print(f"{name}: {size[name]:,.0f} MW, should be {capacity:,} MW")
        print(f"cost: ${cost:,.0f}, should be ${total:,.0f}")
        break
else:  # no break: both tests were passed
    print("Both tests are passed. Go on with the load of 2024.")
