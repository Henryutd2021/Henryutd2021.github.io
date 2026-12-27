"""Numbers of session 12: each is computed here from the statement of the problem, then looked for on the page."""
import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/12-kkt")
A, B = np.array([10.0, 12.0]), np.array([0.05, 0.1])     # cost a P + b P^2, $ per hour
CAP2 = 150


def dispatch(load, cap1=200, extra=(0, 0)):
    """outputs, price, multipliers of the two limits, cost: from a solver, not from the hand method of the page"""
    a, p = A + np.array(extra), cp.Variable(2, nonneg=True)
    bal, l1, l2 = p[0] + p[1] >= load, p[0] <= cap1, p[1] <= CAP2
    q = cp.Problem(cp.Minimize(a @ p + B @ cp.square(p)), [bal, l1, l2])
    q.solve(solver=cp.CLARABEL, tol_gap_abs=1e-11, tol_gap_rel=1e-11, tol_feas=1e-11)
    return p.value, float(bal.dual_value), float(l1.dual_value), float(l2.dual_value), q.value


# the worked example: load 300, unit 1 limited to 200
(p1, p2), lam, m1, m2, cost = dispatch(300)
near(m2, 0, 1e-4)
P.says(f"$P_1 = {p1:.0f}$, so $P_2 = {p2:.0f}$", f"= {lam:.0f}$ dollars per megawatt-hour", f"= {lam:.0f} - {A[0] + 2*B[0]*p1:.0f} = {m1:.0f}$ dollars", f"= {cost:,.0f}$ dollars per hour")
(f1, f2), fl, *_ = dispatch(300, cap1=1e3)
P.says(f"$P_1 = {f1:.1f}$, $P_2 = {f2:.1f}$, $\\lambda = {fl:.2f}$")

# the table behind the lab
for load in (240, 290, 300):
    (x, y), l, m, _, _ = dispatch(load)
    out = f"{x:.1f} and {y:.1f} MW" if load == 240 else f"{x:.0f} and {y:.0f} MW"
    P.says(f"<td>{load} MW, 200 MW</td><td>{out}</td><td>${l:.2f}/MWh</td>")
    near(m, {240: 0, 290: 0, 300: 2}[load], 2e-3)

# the cable of session 11 with an upper limit of 2.5: the multiplier, and why the theorem needs the set A > 0
area = cp.Variable()
rule = area <= 2.5
cp.Problem(cp.Minimize(5 + 2 * area + 18 * cp.inv_pos(area)), [rule]).solve(solver=cp.CLARABEL)
near(area.value, 2.5, 1e-5)
near(rule.dual_value, -(2 - 18 / 2.5**2), 1e-4)
P.says(f"At 2.5 its slope is ${2 - 18 / 2.5**2:.2f}$, and the rule's multiplier of {rule.dual_value:.2f} cancels it")
cable = lambda A: 5 + 2 * A + 18 / A
near(2 - 18 / (-3)**2, 0)                                 # A = -3 satisfies the four conditions too, with the multiplier 0, and the formula
assert cable(-3) < cable(2.5) < cable(2.4) < cable(1)     # gives less there: only the set A > 0 excludes it

# without convexity: -x^2 on [-1, 2]; stationarity -2x - mu1 + mu2 = 0
for x, mu in ((-1, (2, 0)), (2, (0, 4)), (0, (0, 0))):
    near(-2 * x - mu[0] + mu[1], 0)
P.says(r"$x = -1$ gives $\mu_1 = 2 \ge 0$", r"$x = 2$ gives $\mu_2 = 4 \ge 0$", "$f = -4$")

# practice and the audit
(x, y), l, m, _, _ = dispatch(240)
P.answers("p-240", [x, l])
P.says(f"optimum is $P_1 = {x:.1f}$, $P_2 = {y:.1f}$, at \\${l:.2f} per megawatt-hour")
P.says(f"= {12 + 0.2*40:.0f}$", f"= {20 - 30}$")                     # the assistant's lines 2 and 3
lo = max(d for d in np.arange(280, 300, 0.5) if dispatch(d)[2] < 1e-3)
P.answers("p-slope", [lo])
slope = [(dispatch(b)[1] - dispatch(a)[1]) / (b - a) for a, b in ((250, 280), (300, 340))]
P.says(f"= {slope[0]:.3f}$ dollars per megawatt-hour for each megawatt", f"rises by ${slope[1]:.1f}$", "three times as fast")
near(slope[1] / slope[0], 3, 1e-3)
P.says("up to 350 MW", "From 20 to 290 MW both units respond", "# For loads from 20 to 349 MW")
near(200 + CAP2, 350)
near(dispatch(20)[0][1], 0, 1e-3)
assert dispatch(21)[0][1] > 0.1 and dispatch(349)[0][1] < CAP2 - 0.5
(x, y), c, m, _, _ = dispatch(300, extra=(20 * 0.9, 20 * 0.4))
P.answers("p-carbon", [x, c])
near(m, 0, 1e-4)
P.says(f"$P_1 = {x:.1f}$ and $P_2 = {y:.1f}$ MW", f"rose by \\${c - lam:.2f}")
P.says(f"= {cost/300:.2f}$ dollars per megawatt-hour")            # the average cost, in the questions

# the feeder: discomfort (x1 - 4)^2 + (x2 - 3)^2, x1 + x2 <= 5, then also x1 <= 2.5
def feeder(limit):
    x = cp.Variable(2)
    con = [x[0] + x[1] <= 5, x[0] <= limit]
    cp.Problem(cp.Minimize(cp.square(x[0] - 4) + cp.square(x[1] - 3)), con).solve(solver=cp.CLARABEL, tol_gap_abs=1e-11, tol_gap_rel=1e-11, tol_feas=1e-11)
    return x.value, float(con[0].dual_value), float(con[1].dual_value)


(a, b), m_feeder, _ = feeder(100)
(c, d), m_second, m_limit = feeder(2.5)
P.answers("p-feeder", [m_feeder, m_second, m_limit])
P.says(f"$x = ({a:.0f}, {b:.0f})$", f"$x = ({c:.1f}, {d:.1f})$")

# the multiplier of unit 1's limit as a sensitivity: a lower bound for every change of the limit, exact in the limit
base = dispatch(300)[4]
for change in (-40, -10, -1, 1, 5, 20):
    assert dispatch(300, cap1=200 + change)[4] >= base - m1 * change - 1e-3
near((base - dispatch(300, cap1=200.01)[4]) / 0.01, m1, 5e-2)
P.done()
