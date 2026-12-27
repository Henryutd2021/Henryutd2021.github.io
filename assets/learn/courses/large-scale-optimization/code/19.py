"""Large-Scale Optimization for Energy Systems, session 19: Free water is not free

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/19-sddp.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% One stage of the reservoir
import numpy as np
from meridia import lp

def reservoir(t, kept, season, cuts):
    """Cost with theta, cost now, water kept, worth of a MWh received."""
    # columns: release, kept, plant at 20 $, plant at 100 $, theta
    A = [[1, 0, 1, 1, 0],                          # demand
         [-1, -1, 0, 0, 0],                        # water at hand
         [-1, -1, 0, 0, 0]]                        # size of the reservoir
    A += [[0, worth, 0, 0, 1] for worth, _ in cuts]
    b = [10, -kept - season, -9] + [height for _, height in cuts]
    s = lp([0, 0, 20, 100, 1], A, b, ub=[8, 9, 5, np.inf, np.inf])
    left = min(9, kept + season) - s.x[0]          # not released: it stays
    return s.cost, s.cost - s.x[4], left, s.dual[1]

for season, name in ((0, "dry"), (9, "wet")):
    cost, _, _, worth = reservoir(3, 4, season, cuts=[])
    print(f"{cost:.0f} $ if {name}, worth {abs(worth):.0f} $/MWh")

# %% Two sweeps over the four paths
from collections import defaultdict

def forward(stage, start, path, cuts):
    """Lower bound, cost of this path, water kept after every stage."""
    kept, runs = [start], []
    for t, season in enumerate(path, 1):
        runs.append(stage(t, kept[-1], season, cuts[t + 1]))
        kept.append(runs[-1][2])
    return runs[0][0], sum(run[1] for run in runs), kept

def backward(stage, kept, seasons, cuts):
    """One new cut for every stage after the first, the last stage first."""
    for t in range(len(kept) - 1, 1, -1):
        runs = [stage(t, kept[t - 1], s, cuts[t + 1]) for s in seasons]
        cost = np.mean([run[0] for run in runs])
        worth = np.mean([run[3] for run in runs], axis=0)
        cuts[t].append((worth, cost + np.dot(worth, kept[t - 1])))

cuts = defaultdict(list)                           # cuts[t]: on theta_t
paths = [(0, a, b) for a in (0, 9) for b in (0, 9)]
for sweep in (1, 2):
    runs = [forward(reservoir, 9, path, cuts) for path in paths]
    mean = np.mean([cost for _, cost, _ in runs])
    print(f"{runs[0][0]:.0f} $ bound, {mean:.0f} $ mean cost")
    backward(reservoir, runs[-1][2], (0, 9), cuts)

# %% Twelve months, two reservoirs, 50 passes
river = [25, 20, 14, 10, 10, 20, 48, 80, 66, 34, 22, 21]   # hm3, October first

def valley(t, kept, season, cuts):
    """The same for two reservoirs in a row; GWh, hm3, million dollars."""
    # columns: release (2), kept (2), plants at 20, 60, 150 $/MWh, theta
    A = [[0.6, 0.4, 0, 0, 1, 1, 1, 0],                      # demand
         [-1, 0, -1, 0, 0, 0, 0, 0],                        # upper water
         [1, -1, 0, -1, 0, 0, 0, 0]]                        # lower water
    A += [[0, 0, *worth, 0, 0, 0, 1] for worth, _ in cuts]
    water = kept + river[t - 1] * season * np.array([1, 0.3])
    s = lp([0, 0, 0, 0, 0.02, 0.06, 0.15, 1], A,
           [80, *-water] + [height for _, height in cuts],
           ub=[60, 90, 150, 60, 25, 35, np.inf, np.inf])
    left = np.minimum([150, 60], water - s.x[:2] + [0, s.x[0]])
    return s.cost, s.cost - s.x[-1], left, s.dual[1:3]

flows, start, rng = (0.4, 1, 1.6), np.array([75, 30]), np.random.default_rng(7)
cuts, none, cost = defaultdict(list), defaultdict(list), {}
for sweep in range(50):
    bound, _, kept = forward(valley, start, [1, *rng.choice(flows, 11)], cuts)
    backward(valley, kept, flows, cuts)
years = [[1, *rng.choice(flows, 11)] for _ in range(100)]
print(f"{bound:.1f} M$ lower bound")
for rule, name in ((cuts, "with the cuts"), (none, "water first")):
    c = cost[name] = [forward(valley, start, year, rule)[1] for year in years]
    print(f"{np.mean(c):.1f} +- {2 * np.std(c) / 10:.1f} M$ {name}")

# %% What the water is worth, and what a year costs
from course_tools import chart

worth = valley(1, start, 1, cuts[2])[3]            # million $ per hm3
print("{:,.0f} $ for one more hm3 above".format(1e6 * worth[0]))
print("{:,.0f} $ for one more hm3 below".format(1e6 * worth[1]))
chart(range(1, 101), {name: sorted(cost[name], reverse=True)
                      for name in cost},
      xlabel="Years, costliest first", ylabel="Cost of a year, M$", ymin=0)
