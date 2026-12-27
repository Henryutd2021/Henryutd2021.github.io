"""Optimization and Economics of Energy Systems, Problem set 6: networks, carbon, decomposition and uncertainty

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/ps6.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the functions, then run the tests
import cvxpy as cp
import numpy as np
from course_tools import chart, load             # needed in parts (b) to (d)


def reply(plan, demand, run, lost):
    """One operator: the cost of a year, and what one more MW would save.

    plan    MW of each plant, the cheapest to run first
    demand  MW in every hour of the year
    run     $/MWh of each plant
    lost    $/MWh of load that is not served
    """
    cost = 0.0                                   # $ a year
    saves = np.zeros(len(plan))                  # $ per MW, for each plant
    # Fill the plants in merit order. This takes no solver.
    return cost, saves


def exchange(years, chance, build, run, lost, gap):
    """The planner: one reply and one new cut for every year in each round.

    years   the hourly loads of each possible year, MW
    chance  the probability of each year
    build   $ per MW of each plant
    Stop when the bounds are at most `gap` dollars apart, or in round 100.
    """
    best = np.zeros(len(build))                  # MW, the best plan so far
    bounds = [(0.0, np.inf)]                     # (lower, upper) by round, $
    # Write the master problem and the loop here. Solve it with cp.HIGHS.
    return best, bounds


# The tests. You do not need to change anything below this line.
def test(number):
    if number == 1:                              # three hours, by hand
        cost, saves = reply(np.array([40, 30]), np.array([30, 50, 90]),
                            np.array([10, 50]), 1000)
        return [("cost", cost, 23_100), ("plant 1", saves[0], 1_030),
                ("plant 2", saves[1], 950)]
    if number == 2:                              # the example of session 26
        best, bounds = exchange([np.array([60]), np.array([100])], [0.5, 0.5],
                                np.array([10]), np.array([0]), 30, 0.01)
        return [("plan", best[0], 100), ("lower", bounds[-1][0], 1_000),
                ("upper", bounds[-1][1], 1_000)]
    best, bounds = exchange([load("island_2025")["load"]], [1],
                            np.array([339e3, 159e3, 99e3]),
                            np.array([10, 40, 100]), 10_000, 1000)
    return [("lower", bounds[-1][0], 324.787e6),      # session 21
            ("upper", bounds[-1][1], 324.787e6)]


for number in (1, 2, 3):
    rows = test(number)
    if any(abs(yours - right) > 1e-5*right for _, yours, right in rows):
        print(f"Not yet: test {number}.")
        print(f"{'yours':>19}{'right':>12}")
        for name, yours, right in rows:
            print(f"{name:<8}{yours:>11,.0f}{right:>12,.0f}")
        break
else:  # no break: all tests were passed
    print("All three tests are passed.")
    print("Go on with the two years.")
