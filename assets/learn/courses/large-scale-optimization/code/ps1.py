"""Large-Scale Optimization for Energy Systems, Problem set 1: structure, duality, certificates and warm starts

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/ps1.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import numpy as np
from meridia import lp, mini, whole


def search(answer, cost, rate, cap, high, rounds=20):
    """Bounds on the least cost of a plan that emits at most cap.
    The right price lies between 0 and high."""
    low, lower, upper, plan = 0, -np.inf, np.inf, None
    for k in range(1, rounds + 1):
        price = (low + high)/2
        x = answer(price)       # minimizes (cost + price*rate) @ x
        # What does this answer prove? Update lower, upper and plan.
        # Which half of the interval can be dropped?
        # Print k, price, emissions, both bounds and the gap in % of upper.
    return lower, upper, plan


# The tests. You do not need to change anything below this line.
c1, r1 = np.array([18, 48]), np.array([0.9, 0.4])   # $, t per MWh
m = mini(regions=3, weeks=2, step=6)
c2, A, b, ub = whole(m)                             # M$, Mt a year
r2 = np.concatenate([0*m.cx] + [w.co2 for w in m.blocks])


def two_plants(price):
    return lp(c1 + price*r1, [[1, 1]], [80]).x      # 80 MWh


def meridia(price):
    return lp(c2 + price*r2, A, b, ub).x


tests = [("two plants", two_plants, c1, r1, 52, 200, 2640, 3840),
         ("Meridia", meridia, c2, r2, 9, 400, 10528.55, 10572.10)]
for what, answer, cost, rate, cap, high, least, found in tests:
    lower, upper, *plans = search(answer, cost, rate, cap, high)
    if abs(lower - least) > 0.01 or abs(upper - found) > 0.01:
        print(f"Not yet: {what}.")
        print(f"lower {lower:,.2f}, should be {least:,.2f}")
        print(f"upper {upper:,.2f}, should be {found:,.2f}")
        break
else:  # no break: both tests were passed
    print("Both tests are passed. Go on with (b).")
