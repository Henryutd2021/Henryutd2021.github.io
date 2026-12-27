"""Large-Scale Optimization for Energy Systems, session 3: Proof that no plan exists

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/03-certificates.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Take a certificate from the solver and check it
import numpy as np
from meridia import lp

# each system reads A x >= b with x >= 0
systems = {
    "two plants, 150 MW": ([[1, 1], [-1, 0], [0, -1]], [150, -100, -30]),
    "100 MWh, cap 20 t": ([[1, 1], [-1, -0.4]], [100, -20])}

for name, (A, b) in systems.items():
    s = lp([0, 0], A, b)                  # no costs: any solution would do
    if s.ray is None:                     # no certificate came back
        print(f"{s.status}: {name}")
        continue
    y = s.ray                             # one number for each row
    left, right = y @ np.array(A), y @ np.array(b)
    print(f"{s.status}: {name}")
    print("  multipliers ", y)
    print("  coefficients", left.round(6) + 0.0)
    print(f"  constant     {right:.0f}")

# %% The least cost as a maximum over corners
from itertools import combinations

# prices of energy and CO2 at which no fuel earns more than it costs:
# G y <= g holds the signs y >= 0, then the rows of coal and gas
G = np.array([[-1, 0], [0, -1], [1, -1], [1, -0.4]])
cost = [20, 50]                         # $ per MWh: coal, gas
g = np.array([0, 0] + cost)
meet = [np.linalg.solve(G[[i, j]], g[[i, j]]) + 0.0     # two rows with "="
        for i, j in combinations(range(4), 2)]
corners = np.array([y for y in meet if (G @ y <= g + 1e-9).all()])
print(corners)

A = [[1, 1], [-1, -0.4]]
print("demand  cap  corners  solver")
for demand, cap in ((100, 40), (100, 60), (100, 120), (150, 80), (200, 90)):
    b = [demand, -cap]                                  # MWh and t
    s = lp(cost, A, b)
    least = np.inf if s.cost is None else s.cost
    print(f"{demand:6}{cap:5}{(corners @ b).max():9,.0f}{least:8,.0f}")

# %% A plan made from daily averages
import scipy.sparse as sp
from course_tools import chart
from meridia import mini, whole

# Meridia is fictional; its hourly shapes are EIA-930 data of 2025
size = dict(regions=3, weeks=1, shed=False)       # all load must be served
days, hours = mini(**size, step=24), mini(**size, step=3)
plan = lp(*whole(days)).x[:len(days.cx)]          # GW, from daily averages

week = hours.blocks[0]                            # the same week, 3 h each
need = week.h - week.T @ plan
n, m = len(hours.col_names), len(hours.row_names)
missing, proofs = np.zeros(hours.periods), []
for t in range(hours.periods):
    rows, cols = slice(t*m, t*m + m), slice(t*n, t*n + n)
    # least total violation of the rows; its duals are the multipliers
    s = lp([0]*n + [1]*m, sp.hstack([week.W[rows, cols], sp.identity(m)]),
           need[rows])
    missing[t] = s.cost
    proofs.append(s.dual)

worst = missing.argmax()
used = [r for r, y in zip(hours.row_names, proofs[worst]) if y > 0.5]
links = [r for r in used if "link" in r]
print(f"{(missing > 1e-6).sum()} of {len(missing)} periods: no dispatch")
if missing.max() > 1e-6:
    day, hour = divmod(worst*hours.step, 24)
    print(f"{missing.max():.1f} GW missing on day {day + 1}, {hour}:00")
    print(f"{len(used)} rows prove it, {len(links)} are links")
chart(range(0, 168, hours.step), {"missing": missing}, kind="step",
      xlabel="hour of the week", ylabel="GW")
