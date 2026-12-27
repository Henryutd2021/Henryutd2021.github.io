"""Large-Scale Optimization for Energy Systems, Problem set 4: splitting methods, experiments, sampling and SDDP

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/ps4.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Complete the function, then run the tests
import numpy as np
from course_tools import load


def in_turns(a, b):
    """The record of two programs that take turns on one computer. A
    record has three rows with one entry for every report: the seconds
    since the start, the lower bound and the upper bound."""
    seconds, lower, upper = a              # not yet: b gets no turn
    # 1. Each program gets every second turn, and the turns are very
    #    short. How many seconds have passed at each of its reports?
    # 2. Put the reports of both programs in the order of these times.
    return seconds, lower, upper


def seconds_to(record, gap):
    """The first time at which the best bounds so far are this close."""
    seconds, lower, upper = record
    low, high = np.maximum.accumulate(lower), np.minimum.accumulate(upper)
    done = np.isfinite(high) & (high - low <= gap * high)
    return seconds[done][0] if done.any() else np.inf


runs = load("race_runs")                   # the recorded race of session 16


def recorded(case, method):
    """The record of one run. Methods: 0 Benders, 1 column generation,
    2 ADMM, 3 first order, 4 simplex on the whole model."""
    run = (runs["case"] == case) & (runs["method"] == method)
    return runs["seconds"][run], runs["lower"][run], runs["upper"][run]


# The tests. You do not need to change anything below this line.
one = np.array([[1, 4, 10], [60, 90, 99], [140, 130, 100]])
two = np.array([[2, 3, 6], [20, 40, 70], [120, 101, 101]])
tests = [("two short records", one, two, 0.12, 8.000),
         ("columns and ADMM", recorded(10, 1), recorded(10, 2), 0.01, 17.322)]
for what, a, b, gap, right in tests:
    found = seconds_to(in_turns(a, b), gap)
    if abs(found - right) > 0.001:
        print(f"Not yet: {what}.")
        print(f"right: {right:.3f} s to a gap of {gap:.0%}")
        print(f"yours: {found:.3f} s")
        break
else:  # no break: both tests were passed
    print("Both tests are passed. Go on with (c).")

# %% Complete two functions, then run the tests
import numpy as np
from meridia import lp, mini, whole

P = 0.02                                   # probability of a cold year
size = dict(regions=1, weeks=1, step=12)   # Meridia at its smallest


def draw(rng, n, cold):
    """n years as rows: load factor, gas price in $/MWh, wind factor."""
    low, high = (0.85, 25, 0.85), (1.25, 65, 1.15)
    if cold:
        low, high = (1.4, 65, 0.5), (1.6, 105, 0.7)
    return rng.uniform(low, high, (n, 3))


def solve(years, weights):
    """The best plan for some years whose weights add up to 1, and its
    expected cost in M$ a year."""
    m = mini(**size, scenarios=np.c_[years, weights])
    s = lp(*whole(m))
    return s.x[:len(m.cx)], s.cost


def costs(plan, years):
    """What a fixed plan costs in every one of these years, in M$."""
    m = mini(**size, scenarios=np.c_[years, np.ones(len(years)) / len(years)])
    runs = [lp(b.q / b.prob, b.W, b.h - b.T @ plan) for b in m.blocks]
    return m.cx @ plan + np.array([r.cost for r in runs])


def estimate(normal, cold):
    """The mean cost of a year and its standard error, from the costs of
    a plan in some normal years and in some cold years."""
    every = np.r_[normal, cold]            # not yet: all years count alike
    return every.mean(), every.std(ddof=1) / len(every) ** 0.5


def bounds(seed, M=10, n=(30, 10), fresh=(100, 100)):
    """L and U of Proposition 17.3 in M$, and the plan that U judges."""
    rng, values, plan = np.random.default_rng(seed), [], None
    for k in range(M):
        years = np.r_[draw(rng, n[0], False), draw(rng, n[1], True)]
        # 1. Solve this sample. Which weight does every year get?
        # 2. Keep its value. The plan of the first sample is judged.
    normal, cold = draw(rng, fresh[0], False), draw(rng, fresh[1], True)
    # 3. Compute L from the ten values. The quantile t is 2.262.
    # 4. Compute U from the costs of the plan in the fresh years.
    return -np.inf, np.inf, plan


# The tests. You do not need to change anything below this line.
mean, error = estimate([2, 2, 3, 5], [40, 60])
L, U, plan = bounds(1)
if max(abs(mean - 3.94), abs(error - 0.7212)) > 0.001:
    print("Not yet: the estimate.\nright: 3.940, error 0.721")
    print(f"yours: {mean:.3f}, error {error:.3f}")
elif max(abs(L - 6511.92), abs(U - 6657.25)) > 1:
    print("Not yet: the bounds.\nright: 6,511.92 and 6,657.25 M$")
    print(f"yours: {L:,.2f} and {U:,.2f} M$")
else:
    print("Both tests are passed. Go on with (d).")
