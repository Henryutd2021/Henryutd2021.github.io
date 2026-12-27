"""Optimization and Economics of Energy Systems, Problem set 4: dispatch, markets, storage and integers

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/ps4.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import cvxpy as cp
import numpy as np
from course_tools import load


def day(demand, power, energy, goal):
    """The best schedule of a battery for its owner, in MW for each hour.

    demand  MW, one number for each hour
    power   MW, the most that the battery buys or sells in an hour
    energy  MWh, the most that it can store
    goal    "cost" for the operator, "profit" for the company
    """
    sold = np.zeros(len(demand))
    bought = np.zeros(len(demand))
    # Write the program here and solve it with cp.CLARABEL.
    return sold, bought


# The tests. You do not need to change anything below this line.
demand = np.array([900, 500, 400, 900, 1000])
tests = [("the operator", "cost", 144_840, 4_720),
         ("the company", "profit", 144_862.50, 4_725)]
for who, goal, cost, profit in tests:
    sold, bought = day(demand, 120, 180, goal)
    made = demand - sold + bought      # MW, all plants together
    rows = [("cost", 0.05 * made @ made, cost),
            ("profit", 0.1 * made @ (sold - bought), profit)]
    if any(abs(yours - right) > 0.5 for _, yours, right in rows):
        print(f"Not yet: {who}.")
        print(f"{'in $':<7}{'yours':>12}{'right':>12}")
        for name, yours, right in rows:
            print(f"{name:<7}{yours:>12,.2f}{right:>12,.2f}")
        break
else:  # no break: both tests were passed
    print("Both tests are passed.")
    first = 24 * 195     # 15 July, 0:00; the data leave out 29 February
    demand = load("island_2024")["load"][first : first + 24]
    print(f"{demand.max():,.0f} MW: highest load on 15 July")
