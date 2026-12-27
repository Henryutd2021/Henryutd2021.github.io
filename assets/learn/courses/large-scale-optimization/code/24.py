"""Large-Scale Optimization for Energy Systems, session 24: A relaxation that returns the exact answer

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/24-conic-relaxation.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Both examples as cone programs
import cvxpy as cp
import numpy as np

r, x = 0.02, 0.04                              # the line, per unit
P, Q, ell, v, export = (cp.Variable() for _ in range(5))

def line(name, net, react, goal, *more):
    """The relaxed line; its far bus takes net and react."""
    cp.Problem(goal, [
        P - r * ell == net,                    # active power arrives
        Q - x * ell == react,                  # reactive power arrives
        v == 1 - 2 * (r * P + x * Q) + (r**2 + x**2) * ell,
        cp.norm(cp.hstack([2 * P, 2 * Q, ell - 1])) <= ell + 1,
        v <= 1.05**2, ell <= 20, *more,
    ]).solve(solver=cp.CLARABEL)
    needed = P.value**2 + Q.value**2           # the substation has v = 1
    print(f"{name}: ell {ell.value:.5g}, needed {needed:.5g},",
          f"voltage {v.value**0.5:.4f}")

line("load", 1, 0.5, cp.Minimize(r * ell))
line("export", -export, 0, cp.Maximize(export))
print(f"the relaxation exports {export.value:.4f}")

# %% The feeder on an evening without sun
start = np.array([0, 1, 2, 3, 4, 5, 2, 7, 4, 9, 10])   # where lines 1-11 start
R = np.array([4, 4, 5, 5, 6, 6, 8, 8, 6, 8, 8]) / 1000
X = 2 * R
onward = start == np.arange(1, 12)[:, None]    # lines that leave each bus

def feeder(demand, sun, charge=0):
    """Losses minus solar power used, plus a charge on every ell."""
    P, Q, ell, used, q = (cp.Variable(11) for _ in range(5))
    v = cp.Variable(12)                        # bus 0 is the substation
    u = v[start]                               # at the sending ends
    cp.Problem(cp.Minimize((R + charge) @ ell - cp.sum(used)), [
        P - cp.multiply(R, ell) + used == demand + onward @ P,
        Q - cp.multiply(X, ell) + q == 0.3 * demand + onward @ Q,
        v[1:] == u - 2 * cp.multiply(R, P) - 2 * cp.multiply(X, Q)
                 + cp.multiply(R**2 + X**2, ell),
        cp.SOC(ell + u, cp.vstack([2 * P, 2 * Q, ell - u]), axis=0),
        v[0] == 1, v >= 0.95**2, v <= 1.05**2, ell <= 40,
        used >= 0, used <= sun, cp.abs(q) <= 0.05,     # q: the inverters
    ]).solve(solver=cp.CLARABEL)
    residual = ell.value - (P.value**2 + Q.value**2) / u.value
    return used.value, q.value, R @ ell.value, v.value**0.5, residual

demand = 0.2 * np.ones(11)
used, q, losses, volt, residual = feeder(demand, sun=0)
print(f"{losses:.4f} lost, {volt.min():.4f} lowest voltage")
print("residuals below 0.0001:", residual.max() < 1e-4)

# %% The voltages and their linear approximation
from course_tools import chart

# without the terms in ell: the flows first, then the squared voltages
flow = np.linalg.solve(np.eye(11) - onward, np.c_[demand, 0.3 * demand - q])
near = np.ones(12)
for k in range(11):
    near[k + 1] = near[start[k]] - 2 * flow[k] @ [R[k], X[k]]
print(f"linear: up to {max(near**0.5 - volt):.4f} too high")
path = [0, 1, 2, 3, 4, 9, 10, 11]              # to the end of the feeder
chart(range(8), {"Cone program": volt[path], "Linear": near[path]**0.5,
                 "Lower limit": [0.95] * 8},
      xlabel="Lines from the substation", ylabel="Voltage")

# %% The feeder at noon
def ac_voltages(net, react):
    """Voltages from the AC equations for given net loads, by sweeps."""
    ell, v = np.zeros(11), np.ones(12)
    for _ in range(100):
        P = np.linalg.solve(np.eye(11) - onward, net + R * ell)
        Q = np.linalg.solve(np.eye(11) - onward, react + X * ell)
        for k in range(11):
            v[k + 1] = (v[start[k]] - 2 * (R[k] * P[k] + X[k] * Q[k])
                        + (R[k]**2 + X[k]**2) * ell[k])
        ell = (P**2 + Q**2) / v[start]
    return v**0.5

demand, sun, profile = 0.07 * np.ones(11), 0.6 * np.ones(11), {}
for charge in (0, 0.015):
    used, q, losses, volt, residual = feeder(demand, sun, charge)
    true = ac_voltages(demand - used, 0.3 * demand - q)
    print(f"charge {charge}: {sum(used) - losses:.3f} delivered")
    print(f"   largest residual {abs(residual.max()):.3f}")
    print(f"   highest voltage {volt.max():.4f}")
    print(f"   by the AC equations {true.max():.4f}")
    if charge == 0:
        profile = {"Relaxation": volt[path], "AC equations": true[path],
                   "Upper limit": [1.05] * 8}
chart(range(8), profile, ylabel="Voltage",
      xlabel="Lines from the substation, plan without a charge")
