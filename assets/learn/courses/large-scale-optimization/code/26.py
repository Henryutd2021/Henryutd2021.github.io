"""Large-Scale Optimization for Energy Systems, session 26: How flat is the optimum?

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/26-near-optimal.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Both ends of a range
import numpy as np
from scipy import sparse
from meridia import again, lp

def ranges(c, A, b, ub, slacks, groups, equal=None):
    """Least-cost plan, both ends of each sum; equal: list of row numbers."""
    first, ends = lp(c, A, b, ub, equal=equal), {}
    limits = first.cost + np.array(slacks) * abs(first.cost)
    A = sparse.vstack([A, sparse.csr_array([-c])])     # cost <= limit
    for name, picks in groups.items():
        d = np.isin(np.arange(len(c)), picks) * 1.0
        for sign in (1, -1):                           # smallest, largest
            s = lp(sign * d, A, np.r_[b, -limits[0]], ub, equal=equal)
            ends[name, sign] = [sign * s.cost + 0.0]
            for limit in limits[1:]:                   # only the limit moves
                s = again(s, b=np.r_[b, -limit])
                ends[name, sign].append(sign * s.cost + 0.0)
    return first, ends

mix = {"wind": [0], "solar": [1], "gas": [2]}
first, ends = ranges(np.array([40, 50, 60]), np.ones((1, 3)), [100],
                     [60, 60, np.inf], [0.05], mix, equal=[0])
print(f"least cost {first.cost:,.0f} $; within 5%:")
for name in mix:
    print(f"{ends[name, 1][0]:4.1f} to {ends[name, -1][0]:4.1f} {name}")

# %% What Meridia can build within a slack
from meridia import mini, whole

m = mini(regions=3, weeks=4)                     # one week of each season
names = ["gas", "wind", "solar", "link Plains", "link Capital"]
# the links are Plains-Capital and Capital-Coast; each can add at most 10 GW
groups = {s: [i for i, n in enumerate(m.x_names) if n.startswith(s)]
          for s in names}
slacks = [0.002, 0.005, 0.01, 0.02, 0.05, 0.10]
first, ends = ranges(*whole(m), slacks, groups)
built = {s: first.x[groups[s]].sum() for s in names}

print(f"least cost {first.cost:,.0f} M$ a year")
print("  GW built           within 1%     within 5%    within 10%")
for s in names:
    low, high = ends[s, 1], ends[s, -1]
    print(f"{built[s]:4.1f} {s:12}", "  ".join(
        f"{low[k]:4.1f} to {high[k]:4.1f}" for k in (2, 4, 5)))

# %% How flat is the optimum?
from course_tools import chart

grid, curves = np.arange(48), {}                 # GW
percent = 100 * np.r_[slacks[::-1], 0, slacks]
for s in names[:3]:                              # straight between the ends
    reach = ends[s, 1][::-1] + [built[s]] + ends[s, -1]
    curves[s.capitalize()] = np.interp(grid, reach, percent, np.nan, np.nan)
chart(grid, curves, xlabel="Capacity built, GW", ylabel="Extra cost, %")

# %% The same range on a finished Benders master
n, weeks = len(m.cx), len(m.blocks)
value = np.r_[m.cx, np.ones(weeks)]          # cost of a plan in the master
top, cuts = np.r_[m.ux, np.full(weeks, np.inf)], []

def operate(x):
    """True cost of plan x in M$ a year; each week adds its cut."""
    cost = m.cx @ x
    for k, b in enumerate(m.blocks):
        r = lp(b.q, b.W, b.h - b.T @ x)
        cost += r.cost
        cuts.append(np.r_[b.T.T @ r.dual, np.arange(weeks) == k,
                          b.h @ r.dual])
    return cost

def settle(aim, limit=np.inf):
    """Minimize aim over the master, with new cuts until the plan is as
    cheap as the master believes. Returns aim and cost of each round."""
    log = []
    while True:
        C = np.array(cuts + [np.r_[-value, -limit]])
        s = lp(aim, C[:, :-1], C[:, -1], top)
        log.append((s.cost, operate(s.x[:n])))
        allowed = limit if limit < np.inf else s.cost
        if log[-1][1] <= allowed * (1 + 1e-6):
            return log

operate(np.zeros(n))
log = settle(value)
least, known = log[-1][1], len(cuts)
print(f"{least:,.1f} M$ a year, {len(log)} rounds")
for s in names[:3]:
    del cuts[known:]                         # back to the finished master
    d = -1.0 * np.isin(np.arange(n + weeks), groups[s])
    log = settle(d, 1.05 * least)            # largest value within 5%
    print(f"{s}: at most {-log[-1][0]:.1f} GW")
    print(f"   master said {-log[0][0]:.1f},",   # before the new cuts
          f"cost {log[0][1] / least - 1:+.0%}")  # true cost of that plan
