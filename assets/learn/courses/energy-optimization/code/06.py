"""Optimization and Economics of Energy Systems, session 6: Walk from corner to corner

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/06-simplex.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One pivot, and the two of the class
import numpy as np

def dictionary(c, A, b):
    """The first dictionary: row 0 is z, column 0 holds the constants."""
    return np.vstack([np.append(0.0, c), np.column_stack([b, -A])])

def pivot(D, r, k):
    """Calls 3 to 5: solve row r for the variable of column k, substitute it."""
    row = -D[r] / D[r, k]
    row[k] = 1 / D[r, k]
    new = D + np.outer(D[:, k], row)
    new[:, k] = D[:, k] * row[k]
    new[r] = row
    return new

c, b = np.array([30, 40]), np.array([100, 70, 160])
A = np.array([[1, 1], [1, 0], [1, 2]])     # turbine, export line, cooling
D = pivot(dictionary(c, A, b), 3, 2)       # x2 enters, cooling leaves
print(f"z = {D[0, 0]:,.0f} {D[0, 1]:+.0f} x1 {D[0, 2]:+.0f} s3")
D = pivot(D, 1, 1)                         # x1 enters, the turbine leaves
print(f"z = {D[0, 0]:,.0f} {D[0, 1]:+.0f} s1 {D[0, 2]:+.0f} s3")

# %% The whole method
def simplex(c, A, b, most=1000):
    """Maximize c x subject to A x <= b, x >= 0, where b >= 0."""
    m, n = A.shape
    D, z = dictionary(c, A, b), [0.0]          # z: the value after each pivot
    nonbasic, basic = list(range(n)), list(range(n, n + m))
    while len(z) <= most:
        if D[0, 1:].max() < 1e-9:              # none positive, up to rounding
            x = np.zeros(n + m)
            x[basic] = D[1:, 0]
            return "optimal", x[:n], z
        k = 1 + np.argmax(D[0, 1:])                             # call 1
        rows = [r for r in range(1, m + 1) if D[r, k] < -1e-9]  # call 2
        if not rows:
            return "unbounded", None, z
        r = min(rows, key=lambda r: D[r, 0] / -D[r, k])         # call 3
        D = pivot(D, r, k)                                      # calls 3 to 5
        nonbasic[k-1], basic[r-1] = basic[r-1], nonbasic[k-1]
        z.append(float(D[0, 0]))                                # call 6
    return "stopped", None, z

status, x, z = simplex(c, A, b)
print(f"{status}: x1 = {x[0]:.0f} MW, x2 = {x[1]:.0f} MW")
print(z, "$/h after each pivot")
# Predict these values for a grid price of $50. Then change c above and run.

# %% Three programs, checked against HiGHS
import cvxpy as cp
from math import comb
from course_tools import chart

def result(status, value):
    return f"{value:,.2f}" if status == "optimal" else status

rng = np.random.default_rng(6)
programs = {
    "the plant": (c, A, b),
    "export limit only": (c, A[1:2], b[1:2]),
    "random, 50 limits": (rng.uniform(20, 60, 100),
                          rng.uniform(0, 1, (50, 100)), np.full(50, 100)),
}
print("pivots  this code      HiGHS   program")
for name, (gain, use, limit) in programs.items():
    status, x, z = simplex(gain, use, limit)
    y = cp.Variable(len(gain), nonneg=True)
    check = cp.Problem(cp.Maximize(gain @ y), [use @ y <= limit])
    check.solve(solver=cp.HIGHS)
    print(f"{len(z)-1:6d}  {result(status, z[-1]):>9s}  "
          f"{result(check.status, check.value):>9s}   {name}")
print(f"{comb(150, 50):.0e} choices of basic variables in the last program")
chart(range(len(z)), {"z": z}, xlabel="Pivots", ylabel="Dollars per hour")
