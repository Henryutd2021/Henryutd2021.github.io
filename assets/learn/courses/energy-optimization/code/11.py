"""Optimization and Economics of Energy Systems, session 11: When is a valley the lowest valley?

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/11-convexity.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Eigenvalues decide
import numpy as np

for c in (1, 2, 3):                             # f = x^2 + c x y + y^2
    H = np.array([[2, c], [c, 2]])              # its Hessian, at every point
    values, vectors = np.linalg.eigh(H)         # eigh: for symmetric matrices
    kind = "convex" if values[0] > -1e-9 else "not convex"
    x, y = vectors[:, 0] / vectors[0, 0]        # of the smaller eigenvalue
    f = round(x**2 + c * x * y + y**2, 9) + 0.0
    print(f"eigenvalues {values.round(2) + 0.0} for c = {c}")
    print(f"  {kind}: f = {f:.0f} at ({x:.0f}, {y:.0f})")

# %% Newton's method with a domain test
from scipy.optimize import minimize_scalar

def newton(slope, curvature, x, inside, within=1e-4):
    """Newton's method for a minimum; returns all iterates."""
    path = [x]
    while abs(slope(x)) > within:
        if curvature(x) <= 0:
            raise ValueError(f"the parabola at {x} has no lowest point")
        step = -slope(x) / curvature(x)
        while not inside(x + step):
            step /= 2                           # stay in the domain
        x += step
        path.append(x)
    return path

for start in (1, 6, 100):
    path = newton(lambda A: 2 - 18 / A**2, lambda A: 36 / A**3,
                  start, inside=lambda A: A > 0)
    print(f"{path[-1]:.4f} from {start}: {len(path) - 1} steps")

best = minimize_scalar(lambda A: 5 + 2 * A + 18 / A,
                       bounds=(0.1, 100), method="bounded")
print(f"{best.x:.4f} from SciPy, cost {best.fun:.2f} k$ per year")

# %% The cable of a solar park
from course_tools import chart, load

sun = load("island_2025")["solar"]              # output per MW built, hourly
full = 125                                      # losses at full output

def cost(A, K):
    return 5 + 2 * A + K / A                    # k$ per year

def best_area(K):
    return np.sqrt(K / 2)                       # 2 = K / A^2, convex cost

real = full * np.mean(sun**2)                   # every hour by itself
flat = full * np.mean(sun) ** 2                 # the average hour all year
marks = []
for name, K in (("every hour", real), ("the average hour", flat)):
    A = best_area(K)
    print(f"area {A:.2f} from {name}")
    print(f"  losses {K:.2f} / A")
    print(f"  real cost {cost(A, real):.2f} k$ per year")
    marks.append((A, cost(A, K), f"{A:.2f}"))

A = np.linspace(1, 6, 51)
chart(A, {"Losses of every hour": cost(A, real),
          "Losses of the average hour": cost(A, flat)}, marks=marks,
      xlabel="Area, 100 mm²", ylabel="Cost, k$ per year")
