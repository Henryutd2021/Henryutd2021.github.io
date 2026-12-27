"""Large-Scale Optimization for Energy Systems, session 9: The same integers, a different model

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/09-tight-formulations.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One hour, four models
import numpy as np
from meridia import lp

def store(price, M=None, whole=False, fee=0.0):
    """Best schedule of a store of 1 MW and 2 MWh, empty at both ends."""
    price, T = np.asarray(price, float), len(price)
    I, none = np.eye(T), np.zeros((T, T))
    energy = np.hstack([0.9 * np.tri(T), -np.tri(T) / 0.9, none])   # MWh
    A, b = [-energy, energy], [np.full(T, -2), np.zeros(T)]
    if M is not None:               # charge <= M z, discharge <= M (1 - z)
        A += [np.hstack([-I, none, M * I]), np.hstack([none, -I, -M * I])]
        b += [np.zeros(T), np.full(T, -M)]
    s = lp(np.r_[price + fee, fee - price, np.zeros(T)],
           np.vstack(A), np.hstack(b), ub=1, equal=[2 * T - 1],
           integer=range(2 * T, 3 * T) if whole else None)
    return s.x[:T], s.x[T:2 * T]    # charge, discharge

for name, M, whole in (("no rule", None, False),
                       ("relaxed, M = 10", 10, False),
                       ("relaxed, M = 1", 1, False),
                       ("integer, M = 1", 1, True)):
    (charge,), (discharge,) = store([-20], M, whole)
    print(f"{20 * (charge - discharge):.2f} $  {name:15}",
          f"{charge:.2f} MW in, {discharge:.2f} MW out")

# %% Twenty-four hours, eight of them with a negative price
day = np.array([24, 22, 21, 20, 23, 27, 32, 25, 8, -4, -12, -19, -24, -26,
                -21, -15, -6, 14, 38, 55, 48, 39, 31, 28])    # $/MWh

print("  profit  both at once")
for name, options in (("no rule", {}), ("relaxed, M = 10", {"M": 10}),
                      ("relaxed, M = 1", {"M": 1}),
                      ("integer, M = 10", {"M": 10, "whole": True}),
                      ("integer, M = 1", {"M": 1, "whole": True}),
                      ("fee of 1 $/MWh", {"fee": 1}),
                      ("fee of 3 $/MWh", {"fee": 3})):
    charge, discharge = store(day, **options)
    both = np.sum((charge > 1e-6) & (discharge > 1e-6))
    print(f"{day @ (discharge - charge):6.2f} $  {both} hours  {name}")

# %% What a larger or smaller M does to the bound
from course_tools import chart

def profit(M, whole):
    charge, discharge = store(day, M, whole)
    return day @ (discharge - charge)

sizes = np.arange(5, 26) / 10                                 # MW
relaxed = [profit(M, False) for M in sizes]
integer = [profit(M, True) for M in sizes]
for i in (3, 5, -1):
    print(f"M = {sizes[i]:.1f} MW: relaxed {relaxed[i]:.2f} $,",
          f"integer {integer[i]:.2f} $")
chart(sizes, {"Relaxation": relaxed, "Integer optimum": integer},
      xlabel="M, MW", ylabel="Profit of the day, $",
      marks=[(1, integer[5], "power limit")])
