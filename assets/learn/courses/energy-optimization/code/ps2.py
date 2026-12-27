"""Optimization and Economics of Energy Systems, Problem set 2: linear programs and duality

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/ps2.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import cvxpy as cp
import numpy as np
from course_tools import chart, load             # needed in part (c)


def day(net, capacity, cost, ramp):
    """Serve `net` MW in every hour, exactly and at least cost.

    capacity (MW) and cost ($/MWh) have one entry for each plant. Only
    the first plant has a ramp limit, in MW from one hour to the next.
    """
    total = 0                                    # $ for all hours
    price = np.zeros(len(net))                   # $/MWh, one per hour
    output = np.zeros((len(capacity), len(net)))    # MW, a row per plant
    # Write the linear program here, solve it with cp.HIGHS, and read
    # the prices from the balance. Settle their sign as in session 7.
    return total, price, output


# The tests. You do not need to change anything below this line.
# The two hours of session 8, the same hours in reverse, and two hours
# in which the first plant has only 80 MW.
run = np.array([10, 50])                         # $/MWh
tests = [([100, 200], 900, 5000, [-30, 50]),
         ([200, 100], 900, 5000, [50, -30]),
         ([150, 250], 80, 13600, [50, 50])]
for net, first, cost, right in tests:
    total, price, _ = day(np.array(net), np.array([first, 900]), run, 50)
    if abs(total - cost) > 0.5 or np.abs(price - right).max() > 0.01:
        print(f"Not yet: loads of {net[0]} and {net[1]}.")
        print(f"cost ${total:,.0f}, should be ${cost:,}")
        print(f"prices {price}")
        print(f"should be {right}")
        break
else:  # no break: every test was passed
    print("All three tests are passed. Go on with 21 March.")
