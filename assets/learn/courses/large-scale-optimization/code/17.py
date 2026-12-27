"""Large-Scale Optimization for Energy Systems, session 17: Why the sampled optimum looks too good

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/17-sampling.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Six demands with your number
import numpy as np

def cost(plan, demand):
    """Cost of a plan for each demand, in dollars."""
    return 20 * plan + 50 * np.maximum(demand - plan, 0)

def best_on(sample):
    """The best plan on a sample, and its value there."""
    value = [cost(x, sample).mean() for x in sample]    # kinks at demands
    return sample[np.argmin(value)], min(value)

def draw(number, size=6):
    """Demands in MW, uniform between 80 and 120, in order of size."""
    rng = np.random.default_rng(number)     # same number, same demands
    return np.sort(rng.uniform(80, 120, size).round(1))

example = best_on(np.array([84, 92, 100, 106, 112, 118]))
print("{} MW, ${:,.0f} in the example".format(*example))

number = 1                                  # your place on the class list
print(*draw(number)[:3])
print(*draw(number)[3:], "MW for you")
show = False                                # True: check your result
if show:
    print("{} MW, ${:,.0f} for you".format(*best_on(draw(number))))

# %% Lower bound of the class, upper bound of your plan
from scipy.stats import t

def lower(values):
    """L: at most the true optimum, with a confidence of 97.5%."""
    M = len(values)
    error = np.std(values, ddof=1) / M**0.5
    return np.mean(values) - t.ppf(0.975, M - 1) * error

def upper(costs):
    """U: at least the true cost of a plan, with 97.5%."""
    error = np.std(costs, ddof=1) / len(costs)**0.5
    return np.mean(costs) + 1.96 * error

values = [best_on(draw(k))[1] for k in range(1, 25)]
fresh = draw(0, 1000)                       # new demands for everyone
yours = best_on(draw(number))[0]            # your plan of round 1
L, U = lower(values), upper(cost(yours, fresh))
print(f"${np.mean(values):,.0f} is the mean of the 24 values")
print(f"${L:,.0f} is the lower bound L")
print(f"${U:,.0f} is the upper bound U for {yours} MW")
print(f"${U - L:,.0f} at most is the gap of this plan")

# %% A plan for Meridia from twelve sampled years
from types import SimpleNamespace
from meridia import lp, mini, whole

size = dict(regions=2, weeks=1, step=6)
m = mini(scenarios=240, seed=number, **size)           # random years
later = mini(scenarios=200, seed=100 + number, **size)      # new years
n = len(m.cx)
unserved = np.tile(["unserved" in s for s in m.col_names], m.periods)

def sampled(years):              # the best plan for some years of m
    part = SimpleNamespace(cx=m.cx, ux=m.ux, blocks=m.blocks[years])
    c, A, h, top = whole(part)
    c[n:] *= len(m.blocks) / len(part.blocks)          # weights 1/N
    s = lp(c, A, h, top)
    return s.x[:n], s.cost       # the plan, its value on these years

def operate(x):                  # cost and lost load in each new year
    runs = [lp(b.q / b.prob, b.W, b.h - b.T @ x) for b in later.blocks]
    return np.array([(m.cx @ x + r.cost, r.x @ unserved) for r in runs]).T

plans, values = zip(*[sampled(slice(k, k + 12)) for k in range(0, 240, 12)])
yearly, missing = operate(plans[0])
L, U = lower(values), upper(yearly)
print(f"{(U - L) / U:.1%} gap at most, L {L:,.0f}, U {U:,.0f} M$")
print(f"{np.mean(values):,.0f} and {yearly.mean():,.0f} M$, the two means")
print(f"{(missing > 1e-6).sum()} of 200 new years with lost load")

# %% The same 240 years in larger samples
from course_tools import chart

sizes, rows = (6, 12, 24, 48), []
for N in sizes:
    found = [sampled(slice(k, k + N)) for k in range(0, 240, N)]
    values = [value for _, value in found]
    yearly, missing = operate(found[0][0])
    L, U, p = lower(values), upper(yearly), np.mean(missing > 1e-6)
    error = ((1 - p) / (200 * p))**0.5 if p else np.inf
    rows.append((U, np.mean(values), L))
    print(f"{(U - L) / U:.1%} gap at most, {len(found)} samples of {N}")
print(f"{p:.1%} of new years with lost load, relative error {error:.0%}")
chart(sizes, dict(zip(("U", "mean value", "L"), zip(*rows))),
      kind="line", xlabel="Years in a sample", ylabel="M$ a year")
