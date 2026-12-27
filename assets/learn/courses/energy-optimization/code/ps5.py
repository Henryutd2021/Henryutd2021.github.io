"""Optimization and Economics of Energy Systems, Problem set 5: commitment, reserves and planning

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/ps5.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the test
import itertools


def by_words(u):
    """The handbook's rules 2 and 3: allowed or not, and the cost in $."""
    allowed, cost, on, off = True, 0, 0, 3     # off for 3 hours so far
    for state in u:
        if state and on == 0:                  # a start
            cost += 4000 if off <= 5 else 11000
        if not state and 0 < on < 4:           # off again too early
            allowed = False
        on, off = (on + 1, 0) if state else (0, off + 1)
    return allowed, cost


def by_rows(u):
    """The same with your constraints. Compute the other variables of the
    model from u, test the constraints, and add up the cost."""
    return True, 0


# The test. You do not need to change anything below this line.
for u in itertools.product((0, 1), repeat=12):
    words, rows = by_words(u), by_rows(u)
    if words != rows:
        print("Not yet:", "".join(map(str, u)))
        for name, (allowed, cost) in (("rules", words), ("yours", rows)):
            print(f"{name}: {'' if allowed else 'not '}allowed, ${cost:,}")
        break
else:  # no break: the two agree on every schedule
    print("All 4,096 schedules agree.")

# %% Complete the function, then run the tests
import cvxpy as cp
import numpy as np
from course_tools import load


def plan(demand, fixed, running, lost=10_000):
    """The least-cost plan of session 21 for any set of technologies.

    demand  MW, one number for each hour
    fixed   $ per MW, one number for each technology
    running $ per MWh, a row for each technology, a column for each hour
    """
    size, hours = np.shape(running)
    cost = 0                       # $ for all hours
    capacity = np.zeros(size)      # MW
    price = np.zeros(hours)        # $ per MWh
    # Write the linear program here and solve it with cp.HIGHS.
    return cost, capacity, price


# The tests. You do not need to change anything below this line.
year = load("island_2025")["load"]
tests = [("four hours, by hand", np.array([90, 40, 60, 80]),
          [40, 20], [[6, 6, 6, 6], [3, 25, 3, 25]], 40, 4680),
         ("session 21, 2025", year,
          [339e3, 159e3, 99e3], np.outer([10, 40, 100], np.ones(8760)),
          566, 324.787e6)]
for what, demand, fixed, running, first, total in tests:
    cost, size, price = plan(demand, np.array(fixed), np.array(running))
    # The size of the first plant, the cost, and what the load pays.
    # By strong duality the last two are equal.
    rows = [("size, MW", size[0], first), ("cost, $", cost, total),
            ("paid, $", price @ demand, total)]
    if any(abs(yours/right - 1) > 1e-5 for _, yours, right in rows):
        print(f"Not yet: {what}.")
        print(f"{'yours':>19}{'right':>12}")
        for name, yours, right in rows:
            print(f"{name:<8}{yours:>11,.0f}{right:>12,.0f}")
        break
else:  # no break: both tests were passed
    print("Both tests are passed.")
    print("Go on with the load of 2024.")
