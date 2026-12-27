"""Optimization and Economics of Energy Systems, session 3: Which plant is cheapest? It depends on the hours

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/03-screening-curves.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The toy year, then the island in 2025
import numpy as np
from course_tools import load

name = ["Base", "Mid", "Peaker", "Not served"]     # by running cost
fixed = np.array([339_000, 159_000, 99_000, 0])    # $ per MW per year
running = np.array([10, 40, 100, 10_000])          # $ per MWh
# Hours per year in which two neighbors cost the same. They have to fall.
breakeven = (fixed[:-1] - fixed[1:]) / (running[1:] - running[:-1])
assert (np.diff(breakeven) < 0).all(), "one is never the cheapest: remove it"
print(breakeven, "hours")

def least_cost_mix(demand):
    """The four blocks of the load in MW, from the bottom to the peak."""
    duration = np.sort(demand)[::-1]           # the highest load first
    hours = np.append(breakeven, 0).astype(int)
    return np.diff(duration[hours], prepend=0)

toy = 1000 - 0.05 * np.arange(8760)            # D(h) for h = 0, 1, 2, ...
year = load("island_2025")["load"]             # MW in each hour of 2025
toy_mix, year_mix = least_cost_mix(toy), least_cost_mix(year)
print("MW          toy year    2025")
for i in range(4):
    print(f"{name[i]:11s}{toy_mix[i]:9.1f}{year_mix[i]:8.1f}")

# %% What a year costs with any mix
def year_cost(mix, demand):
    """Cost of a year in million $: plants, running cost, lost load."""
    cost = fixed[:3] @ mix[:3]                 # $ for the plants
    left = demand                              # MW still to be served
    for i in range(3):                         # merit order, every hour
        output = np.minimum(left, mix[i])
        cost = cost + running[i] * output.sum()
        left = left - output
    return (cost + running[3] * left.sum()) / 1e6

plans = {"screening mix of 2025": year_mix,
         "mix of the toy year": toy_mix,
         "Base only": [1000, 0, 0],
         "plants of session 1": [400, 300, 200]}
for label, mix in plans.items():
    print(f"{year_cost(mix, year):.1f} million $, {label}")

# Move 1 MW from one technology to another, in all 12 ways
moves = []
for i in range(4):
    for j in range(4):
        if i != j:
            other = year_mix.copy()
            other[i], other[j] = other[i] - 1, other[j] + 1
            more = year_cost(other, year) - year_cost(year_mix, year)
            moves.append((round(more * 1e6), f"{name[i]} to {name[j]}"))
print("\nThe three cheapest moves of 1 MW")
for more, move in sorted(moves)[:3]:
    print(f"${more} more a year: {move}")

# %% Mid becomes more expensive
from course_tools import chart

def mix_of_three(mid_cost, duration):
    """Base, Mid and Peaker in MW if Mid runs at mid_cost $ per MWh."""
    base_mid = (fixed[0] - fixed[1]) / (mid_cost - running[0])
    mid_peaker = (fixed[1] - fixed[2]) / (running[2] - mid_cost)
    if not 0 < mid_peaker < base_mid:          # Mid is never the cheapest,
        base_mid = (fixed[0] - fixed[2]) / (running[2] - running[0])
        mid_peaker = base_mid                  # so Base meets Peaker
    base, both = duration[int(base_mid)], duration[int(mid_peaker)]
    return base, both - base, duration[10] - both

duration = np.sort(year)[::-1]
mid_costs = np.arange(40, 91, 2.5)             # $ per MWh
mixes = np.array([mix_of_three(c, duration) for c in mid_costs])
print("Mid costs   Base  Mid  Peaker")
for c, (base, mid, peaker) in zip(mid_costs[::4], mixes[::4]):
    print(f"${c:.0f}/MWh {base:9.0f}{mid:5.0f}{peaker:8.0f}")

blocks = {"Base": mixes[:, 0], "Mid": mixes[:, 1], "Peaker": mixes[:, 2]}
chart(mid_costs, blocks, kind="stack",
      xlabel="Running cost of Mid, $ per MWh", ylabel="Capacity, MW")
