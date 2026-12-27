"""Numbers of session 9. The page works with distribution factors; here every flow and every dispatch comes from the angles: the balances
are solved for the angles, or a solver chooses outputs and angles together. The factors are then checked as differences of such flows."""
import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/09-power-flow")
P.text = P.text.replace("\u2011", "-")        # the names of the lines have a hyphen that does not break
LINES = [(0, 1), (0, 2), (1, 2)]
X = np.full(3, 0.001)


def flows(p, lines=LINES, x=X):
    """flows of balanced injections: angles from the balances (least squares, so no reference bus is chosen), then their differences"""
    p, n = np.asarray(p, float), len(p)
    near(p.sum(), 0, 1e-9)
    A = np.zeros((len(lines), n))
    for k, (i, j) in enumerate(lines):
        A[k, i], A[k, j] = 1, -1
    angle = np.linalg.lstsq(A.T @ (A / x[:, None]), p, rcond=None)[0]
    f = A @ angle / x
    np.testing.assert_allclose(A.T @ f, p, atol=1e-6)
    return f, angle


def dispatch(cost, cap, demand, limit, lines=LINES, x=X, two_sided=True):
    """least cost with outputs and angles as variables: outputs, flows, cost; None if there is no dispatch"""
    n, out, ang = len(demand), cp.Variable(len(demand), nonneg=True), cp.Variable(len(demand))
    f = [(ang[i] - ang[j]) / x[k] for k, (i, j) in enumerate(lines)]
    con = [out <= cap, ang[n - 1] == 0]
    for b in range(n):
        con.append(out[b] - demand[b] == sum([f[k] for k, l in enumerate(lines) if l[0] == b]) - sum([f[k] for k, l in enumerate(lines) if l[1] == b]))
    con += [f[k] <= limit[k] for k in range(len(lines))] + ([f[k] >= -limit[k] for k in range(len(lines))] if two_sided else [])
    m = cp.Problem(cp.Minimize(np.asarray(cost, float) @ out), con)
    m.solve(solver=cp.HIGHS)
    return None if out.value is None else (out.value, np.array([v.value for v in f]), m.value)


def text(v):
    return f"{v + 0.0:.0f}".replace("-", "−")


# the opening vote and the worked example
f, angle = flows([300, 0, -300])
np.testing.assert_allclose(f, [100, 200, 100], atol=1e-6)
P.says("200 MW. The other 100 MW reach bus 3 through bus 2.", "Line 1-3 carries 200 MW, and lines 1-2 and 2-3 carry 100 MW each.")
near(angle[0] - angle[2], 0.2, 1e-9)
near(angle[1] - angle[2], 0.1, 1e-9)
P.says(r"$\theta_1 = 0.001 \cdot 200 = 0.2$ rad and $\theta_2 = 0.001 \cdot 100 = 0.1$ rad")

# the reactance in ohms behind 0.001 rad per MW, and the error of the linear flow
near(230**2 / 52.9, 1000, 1e-9)
P.says("230 kV with 52.9 ohms", r"$V^2 / X_\ell = 1{,}000$ MW per radian")
P.says(f"{100 * (0.2 / np.sin(0.2) - 1):.1f}% too high at 0.2 rad and {100 * (np.pi / 6 / np.sin(np.pi / 6) - 1):.1f}% too high at 30 degrees")

# the factors: flows of one megawatt to the reference bus, times three
def factors(r):
    H = np.zeros((3, 3))
    for n in range(3):
        if n != r:
            one = np.zeros(3)
            one[n], one[r] = 1, -1
            H[:, n] = flows(one)[0]
    return H


third = {0: "0", 1: r"$\tfrac13$", -1: r"$-\tfrac13$", 2: r"$\tfrac23$"}
for name, row in zip(("1-2", "1-3", "2-3"), factors(2)):
    P.says(f"| Line {name} | " + " | ".join(third[round(3 * h)] for h in row) + " |")
np.testing.assert_allclose(factors(0)[1] * 3, [0, -1, -2], atol=1e-6)
np.testing.assert_allclose(factors(0) - factors(2), -factors(2)[:, [0]] @ np.ones((1, 3)), atol=1e-6)   # part (b) of the proposition
P.says("The second row of factors is the first minus $\\tfrac23$")
for r, row in ((2, r"| Bus 3 | $\tfrac23,\ \tfrac13,\ 0$ |"), (0, r"| Bus 1 | $0,\ -\tfrac13,\ -\tfrac23$ |")):
    a, b, c = (factors(r)[1] * [150, 150, -300]).round(6) + 0.0
    P.says(f"{row} ${a:.0f} {b:+.0f} {c:+.0f} = {a + b + c:.0f}$ |".replace("+", "+ ").replace(" -50", " - 50"))
for r in range(3):
    near(factors(r)[1] @ [150, 150, -300], 150, 1e-6)

# the loop flow of the figure: actual minus scheduled
np.testing.assert_allclose(f - np.array([0, 300, 0]), [100, -100, 100], atol=1e-6)
P.says("The loop flow of 100 MW takes a third of the sale off the direct line")

# the second sale
g = flows([0, 150, -150])[0]
both = flows([300, 150, -450])[0]
for label, row in (("300 MW from bus 1 to bus 3", f), ("150 MW from bus 2 to bus 3", g), ("Both sales", both)):
    P.says(f"| {label} | " + " | ".join(text(v) for v in row) + " |")
P.says("50 MW. One third of the second sale runs from bus 2 to bus 1", "$100 - 50 = 50$ MW", "they add 50 MW to it")

# the dispatch with a limit of 150 MW on line 1-3
C, CAP, D, WIDE = [10, 30, 0], [400, 400, 0], [0, 0, 300], 1e4
out, fl, cost = dispatch(C, CAP, D, [WIDE, 150, WIDE])
np.testing.assert_allclose(out, [150, 150, 0], atol=1e-5)
np.testing.assert_allclose(fl, [0, 150, 150], atol=1e-5)
P.says(f"$P_1 = {out[0]:.0f}$ and $P_2 = {out[1]:.0f}$ MW", f"= {cost:,.0f}$ dollars per hour, twice the cost without the limit")
free = dispatch(C, CAP, D, [WIDE] * 3)
near(free[2], 3000, 1e-5)
near(cost / free[2], 2, 1e-6)
P.says("Plant 1 alone would cost \\$3,000 per hour", "50 MW too much", "plant 1 has 250 MW to spare")
# a megawatt from plant 1 to plant 2 takes a third of a megawatt off the line
near((flows([200, 100, -300])[0] - flows([100, 200, -300])[0])[1] / 100, 1 / 3, 1e-6)
P.says("To take off 50 MW, 150 MW must move")

# the table behind the lab
for a, b in ((300, 0), (225, 75), (150, 150), (75, 225)):
    v = flows([a, b, -300])[0]
    state = "infeasible" if v[1] > 150 + 1e-6 else "optimal" if a == 150 else "feasible"
    P.says(f"<td>{a} and {b} MW</td><td>{', '.join(text(q) for q in v)} MW</td><td>${10 * a + 30 * b:,} per hour</td><td>{state}</td>")

# the printed output of the cells
for ref in (1, 2, 3):
    row = " ".join(f"{h:6.3f}" for h in factors(ref - 1)[1].round(9) + 0.0)
    P.says(f"{ref} {both[0]:.0f} {both[1]:.0f} {both[2]:.0f} {row}")
for limit in (250, 150, 120):
    o, v, c = dispatch(C, CAP, D, [WIDE, limit, WIDE])
    P.says(f"{limit} {c:,.0f} {o[0]:.0f} {o[1]:.0f} " + " ".join(f"{q + 0.0:.0f}" for q in v.round(6) + 0.0))

# the assistant's answer
near(flows([225, 0, -225])[0][1], 150, 1e-6)
near(flows([225, 75, -300])[0][1], 175, 1e-6)
P.says("bus 1 alone can send at most 225 MW", "The other 75 MW come from the plant at bus 2", "= 150 + 25 = 175$ MW")
P.says("The limit raises the cost of the hour from \\$3,000 to \\$6,000")

# line 1-2 with twice the reactance
X2 = np.array([0.002, 0.001, 0.001])
v = flows([300, 0, -300], x=X2)[0]
o, w, c = dispatch(C, CAP, D, [WIDE, 150, WIDE], x=X2)
P.answers("p-double", [v[1], v[0], o[0]])
np.testing.assert_allclose(o[:2], [150, 150], atol=1e-5)
near(w[0], 0, 1e-5)
near(flows([0, 1, -1], x=X2)[0][1], 1 / 4, 1e-9)
P.says(r"$\tfrac34 P_1 + \tfrac14 P_2 \le 150$", r"$75 + \tfrac12 P_1 \le 150$")

# the angles of the optimal dispatch
angle = flows([150, 150, -300])[1]
P.answers("p-angles", [angle[0] - angle[2], angle[1] - angle[2]])

# the limit that looks one way
c2 = [30, 10, 0]
wrong, right = (dispatch(c2, CAP, D, [60, WIDE, WIDE], two_sided=t) for t in (False, True))
P.answers("p-one-way", [wrong[2], right[2]])
near(wrong[1][0], -100, 1e-5)
np.testing.assert_allclose(right[0][:2], [60, 240], atol=1e-5)
P.says("40 MW above the limit", f"$1{{,}}800 + 2{{,}}400 = {right[2]:,.0f}$ dollars per hour")
P.says(rf"$\lvert f_{{12}} \rvert = {abs(wrong[1][0]):.0f} > 60$")
# the test of the solution, in random networks: a reported dispatch that keeps all limits costs as little as the complete program allows
rng, seen = np.random.default_rng(3), [0, 0]
for _ in range(40):
    n = int(rng.integers(3, 6))
    ls = [(int(rng.integers(0, b)), b) for b in range(1, n)] + [tuple(sorted(rng.choice(n, 2, replace=False).tolist())) for _ in range(2)]
    xs, lim, need = rng.uniform(0.5e-3, 2e-3, len(ls)), rng.uniform(15, 90, len(ls)), rng.uniform(0, 80, n)
    price, cap = rng.uniform(5, 60, n), rng.uniform(80, 300, n)
    one, all_ = (dispatch(price, cap, need, lim, ls, xs, two_sided=t) for t in (False, True))
    if one is None:
        assert all_ is None
    elif (np.abs(one[1]) <= lim + 1e-5).all():
        seen[0] += 1
        near(one[2], all_[2], 1e-3)
    else:
        seen[1] += 1
        assert all_ is None or all_[2] >= one[2] - 1e-3
assert min(seen) >= 5, seen

# 400 MW at bus 3, with and without line 1-2
near(dispatch(C, CAP, [0, 0, 400], [WIDE, 150, WIDE])[2], 11000, 1e-4)
near(dispatch(C, CAP, [0, 0, 400], [150, WIDE], lines=LINES[1:], x=X[1:])[2], 9000, 1e-4)
near(dispatch(C, CAP, D, [150, WIDE], lines=LINES[1:], x=X[1:])[2], 6000, 1e-4)      # at 300 MW the line makes no difference
P.says("With the line, the least cost is \\$11,000 per hour", "the cost falls to \\$9,000")

# the island
bus, grid = load("island_buses"), load("island_lines")
names = list(bus["bus"])
IL, IX, LIM = [(names.index(a), names.index(b)) for a, b in zip(grid["from"], grid["to"])], grid["x"] / 100, grid["limit"].astype(float)
v = flows(np.array([400, 200, 0, 0, 0, 0]) - bus["load"], IL, IX)[0]
for (i, j), q, most in zip(IL, v, LIM):
    P.says(f"{q:.0f} of {most:.0f} MW {names[i]} - {names[j]}" + (", above the limit" if abs(q) > most else ""))
near(sum(np.abs(v) > LIM), 1)
near(bus["load"].sum(), 600)
P.says("with a load of 600 MW in this hour")
o, _, c = dispatch(bus["cost"], bus["pmax"], bus["load"], LIM, IL, IX)
P.says(f"${c:,.0f} per hour: Base {o[0]:.1f} MW, Mid {o[1]:.1f} MW", f"${dispatch(bus['cost'], bus['pmax'], bus['load'], LIM * 100, IL, IX)[2]:,.0f} per hour without line limits")


def island(width):
    lim = LIM.copy()
    lim[1] = width
    return dispatch(bus["cost"], bus["pmax"], bus["load"], lim, IL, IX)


series = [round(island(w)[2], 1) for w in range(55, 141, 5)]
P.says('"series":{"Least cost":[' + ",".join(f"{q:g}" for q in series) + "]}")
steps = np.diff(series)
assert (np.diff(steps) >= -0.2).all() and (steps <= 0.05).all()         # convex, falling
assert island(54) is None and island(55) is not None
P.says("Below about 55 MW no dispatch serves the island")

# the largest sale from North Point to Airport
one = np.zeros(6)
one[0], one[4] = 1, -1
share = flows(one, IL, IX)[0]
k = int(np.argmin(LIM / np.abs(share)))
P.answers("p-largest", [LIM[k] / abs(share[k])])
assert [names[i] for i in IL[k]] == ["Old Town", "Airport"]
near(abs(share[k]), 1 / 3, 1e-9)
at = {tuple(names[i] for i in l): 300 * abs(q) for l, q in zip(IL, share)}
P.says(f"carry {at['Harbor', 'Airport']:.0f} of 150 MW and {at['Airport', 'Lake']:.0f} of 100 MW", "have limits of 150, 100 and 100 MW")
near(at["Harbor", "Airport"] + at["Airport", "Lake"] + at["Old Town", "Airport"], 300, 1e-6)

# no factor is larger than one, in random connected networks (the harder exercise)
rng = np.random.default_rng(9)
for _ in range(60):
    n = int(rng.integers(3, 8))
    ls = [(int(rng.integers(0, b)), b) for b in range(1, n)] + [tuple(sorted(rng.choice(n, 2, replace=False).tolist())) for _ in range(int(rng.integers(0, 6)))]
    xs = rng.uniform(0.1, 3, len(ls))
    a, b = rng.choice(n, 2, replace=False)
    one = np.zeros(n)
    one[a], one[b] = 1, -1
    v = flows(one, ls, xs)[0]
    assert (np.abs(v) <= 1 + 1e-7).all()
    if len(ls) == n - 1:                                                   # radial: 0, 1 or -1
        assert np.allclose(np.abs(v), np.abs(v).round(), atol=1e-6)
P.done()
