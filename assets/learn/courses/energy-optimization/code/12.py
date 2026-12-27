"""Optimization and Economics of Energy Systems, session 12: How do you know you are done? The KKT conditions

The Python cells of https://henryutd2021.github.io/learn/courses/energy-optimization/12-kkt.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Solve the dispatch and read the multipliers
import cvxpy as cp

D = 300
P = cp.Variable(2, nonneg=True)
cost = 10*P[0] + 0.05*cp.square(P[0]) + 12*P[1] + 0.1*cp.square(P[1])
balance = P[0] + P[1] >= D
limit = P[0] <= 200
problem = cp.Problem(cp.Minimize(cost), [balance, limit, P[1] <= 150])
problem.solve(solver=cp.CLARABEL)
assert problem.status == "optimal", "the units cannot serve this load"

lam, mu = float(balance.dual_value), float(limit.dual_value)
p1, p2 = P.value
print(f"outputs {p1:.1f} and {p2:.1f} MW, cost {problem.value:,.0f} $/h")
print(f"price {lam:.2f} $/MWh, value of unit 1's limit {mu:.2f} $/MWh")

# %% Check the four conditions
# For loads from 20 to 349 MW. There unit 2 runs between its limits,
# so their multipliers are zero and do not appear.
mc = [10 + 0.1*p1, 12 + 0.2*p2]
tests = {
    "stationarity, unit 1": abs(mc[0] - lam + mu) < 1e-3,
    "stationarity, unit 2": abs(mc[1] - lam) < 1e-3,
    "primal feasibility": p1 + p2 >= D - 1e-3 and p1 <= 200 + 1e-3,
    "dual feasibility": lam >= 0 and mu >= 0,
    "complementary slackness": abs(mu*(p1 - 200)) < 1e-2
                               and abs(lam*(D - p1 - p2)) < 1e-2,
}
for name, ok in tests.items():
    print(f"{name:24s} {'holds' if ok else 'FAILS'}")
