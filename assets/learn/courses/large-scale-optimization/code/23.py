"""Large-Scale Optimization for Energy Systems, session 23: Reserve needs do not add up

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/23-chance-constraints.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The dispatch as a second-order cone program
import cvxpy as cp
import numpy as np

cost, limit = np.array([20, 50]), 200     # $/MWh; MW, both units
sigma = np.array([30, 40])                # MW, error of farm 1 and farm 2

def dispatch(z, line=None):               # line: MW it can take from unit 1
    g = cp.Variable(2, nonneg=True)       # schedule, MW
    a = cp.Variable(2, nonneg=True)       # participation factors
    rows = [cp.sum(g) == 250, cp.sum(a) == 1]
    for i in range(2):
        margin = z * cp.norm(a[i] * sigma)
        rows += [g[i] + margin <= limit, g[i] - margin >= 0]
    if line:
        change = cp.multiply(a[0] - np.array([1, 0]), sigma)
        rows.append(g[0] + z * cp.norm(change) <= line)
    problem = cp.Problem(cp.Minimize(cost @ g), rows)
    return problem.solve(solver=cp.CLARABEL), g.value, a.value

for line in (None, 200):
    total, g, a = dispatch(2, line)
    print(f"${total:,.0f}: {g.round(1)} MW, shares {a.round(2)}, line {line}")
for z in (0, 6.55):
    print(f"${dispatch(z)[0]:,.0f} at z = {z}")

# %% A million errors against three rules
rng = np.random.default_rng(6)
error = rng.normal(0, sigma, (1_000_000, 2)).sum(axis=1)       # MW, the pair
rules = {"Gaussian, 2.275%": 2, "Gaussian, 12.5%": 1.1503,
         "any distribution, 12.5%": 7**0.5}

print("unit 1 high  unit 2 low  either    cost  rule")
for rule, z in rules.items():
    total, g, a = dispatch(z)
    output = g + np.outer(error, a)       # MW, one row for every error
    high, low = output > limit, output < 0
    either = (high | low).any(axis=1).mean()
    print(f"{high[:, 0].mean():11.2%}  {low[:, 1].mean():10.2%}  {either:6.2%}",
          f" ${total:,.0f}  {rule}")

# %% Two standard deviations, three standard deviations and real weather
from scipy.stats import norm
from course_tools import chart, load

def errors(year, faulty=()):
    """MW missing against the forecast of one hour before, wind and sun."""
    data = load(f"island_{year}")
    wind, sun = 4000 * data["wind"], 3000 * data["solar"]      # MW
    sun.reshape(365, 24)[[*range(151), *faulty]] = np.nan      # from 1 June
    ahead = sun[24:-1] + sun[1:-24] - sun[:-25]    # change of the day before
    missing = np.array([wind[24:-1] - wind[25:], ahead - sun[25:]])
    return missing[:, ~np.isnan(missing[1])]

# the record of the sun is faulty on 12 September and 13 October 2025
known, new = errors(2024), errors(2025, faulty=[254, 285])
alone = known.std(axis=1)                          # MW, wind and sun
both = known.sum(axis=0).std()                     # MW, contains correlation
print(f"{2 * both:.0f} MW for both, not {2 * alone.sum():.0f}: "
      f"{2 * alone[0]:.0f} for the wind and {2 * alone[1]:.0f} for the sun")

factors = [1.5, 2, 2.5, 3, 3.5]
promised = [norm.sf(z) * new.shape[1] for z in factors]
found = [(new.sum(axis=0) > z * both).sum() for z in factors]
for z, p, f in zip(factors, promised, found):
    print(f"{f} hours beyond {z} standard deviations, {p:.0f} promised")
chart([str(z) for z in factors], {"Gaussian promise": promised,
      "Found in 2025": found}, kind="bar", ylabel="Hours",
      xlabel="Reserve in standard deviations")
