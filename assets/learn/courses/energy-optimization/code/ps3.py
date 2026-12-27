"""Optimization and Economics of Energy Systems, Problem set 3: networks and optimality conditions

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/ps3.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import cvxpy as cp
import numpy as np
from course_tools import load


def factors(A, x, ref):
    """MW on each line for 1 MW from each bus to the reference bus."""
    by_angle = A / x[:, None]               # as in session 9
    B = A.T @ by_angle
    rest = [n for n in range(len(B)) if n != ref - 1]
    H = np.zeros(A.shape)
    H[:, rest] = by_angle[:, rest] @ np.linalg.inv(B[np.ix_(rest, rest)])
    return H


def secure(net, rating, losses):
    """Least cost in $ per hour, and the outputs in MW.

    net holds the lines (A, x, limit), the plants (cost, capacity) and
    the loads (demand). The flows respect the limits with all lines in
    service, and `rating` times the limits after the loss of each line
    in `losses`. Line 0 is the first one.
    """
    P = cp.Variable(len(net["demand"]), nonneg=True)
    injection = P - net["demand"]
    rows = [cp.sum(injection) == 0, P <= net["capacity"]]
    # Add the limits with all lines in service. Then add, for each k in
    # losses, the emergency ratings of the network without line k.
    model = cp.Problem(cp.Minimize(net["cost"] @ P), rows)
    model.solve(solver=cp.HIGHS)
    return model.value, P.value


# The tests. You do not need to change anything below this line.
buses, grid = load("island_buses"), load("island_lines")
A = np.zeros((8, 6))
for row, ends in enumerate(zip(grid["from"], grid["to"])):
    A[row, [buses["bus"].index(bus) for bus in ends]] = 1, -1
island = {"A": A, "x": grid["x"], "limit": grid["limit"],
          "cost": buses["cost"], "capacity": buses["pmax"],
          "demand": buses["load"]}
# The triangle of sessions 9 and 10, here with the cheaper plant at bus 2
triangle = {"A": np.array([[1, -1, 0], [1, 0, -1], [0, 1, -1]]),
            "x": np.ones(3), "cost": np.array([30, 10, 0]),
            "capacity": np.array([400, 400, 0]),
            "demand": np.array([0, 0, 300])}
tests = [("the island, no losses", island, 1.2, [], 12675),
         ("a limit both ways",
          triangle | {"limit": np.array([60, 999, 999])}, 1, [], 4200),
         ("after any one loss",
          triangle | {"limit": np.array([160, 256, 256])}, 1.25,
          [0, 1, 2], 5000)]
for what, net, rating, losses, right in tests:
    cost, output = secure(net, rating, losses)
    if abs(cost - right) > 0.5:
        print(f"Not yet: {what}.")
        print(f"cost ${cost:,.0f}, should be ${right:,}")
        break
else:  # no break: all tests were passed
    print("All three tests are passed.")
