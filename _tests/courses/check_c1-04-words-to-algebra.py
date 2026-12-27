"""Numbers of session 4: each is computed here from the statement of the problem, then looked for on the page."""
import re
from itertools import product

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/04-words-to-algebra")
P.text = re.sub(r"\$\{([^$]*)\}\$", r"$\1$", P.text)                 # braces only keep a short formula on one line
HIGHS = {"solver": cp.HIGHS}

# ---------- the procedure: one ramp, two rows
for p2, allowed, first_row, second_row in ((54, True, True, True), (56, False, False, True), (24, False, True, False)):
    assert (abs(p2 - 40) <= 15, p2 - 40 <= 15, 40 - p2 <= 15) == (allowed, first_row, second_row)
P.says("because $16 > 15$", f"because $24 - 40 = {24 - 40} \\le 15$")

# ---------- round 1: the plans on which a wrong row and its sentence disagree (the table behind the lab)
wrong = [((60, 30), abs(30 - 60) <= 15, 30 - 60 <= 15, "it falls by 30 MW"),
         ((76, 24), 24 >= 0.3 * (76 + 24), 24 >= 0.3 * 76, f"solar has {100 * 24 / (76 + 24):.0f}%"),
         ((20, 0), 0 <= 20 + 2 * (20 - 0) <= 50, 20 + 20 - 0 <= 50, f"{20 + 2 * 20} MWh after two hours"),
         ((60, 60), 60 / 0.4 + 60 / 0.8 <= 100, 0.4 * 60 + 0.8 * 60 <= 100, f"needs {60 / 0.4 + 60 / 0.8:.0f} MWh of gas")]
for plan, sentence, row, text in wrong:
    assert not sentence and row, plan
    P.says(f"<td>{plan[0]}, {plan[1]} M", text)
assert max(0, 7) >= 7 and not 0 >= 7                                  # "at least 7": allowed, and x >= 7 rejects it
near(1 / 0.4, 2.5), near(1 / 0.8, 1.25)

# ---------- round 2: the campus
D, C = np.array([3.0, 5, 9, 4]), np.array([40.0, 50, 50, 40])


def campus(demand, price, power=2.0, energy=4.0, charge_for_peak=10_000.0, floor=True, extra=None):
    """bill, peak, draw, stored energy at the end of each hour; extra(draw, stored) replaces the objective at the least bill"""
    T = len(demand)
    g, up, down, p = cp.Variable(T, nonneg=True), cp.Variable(T, nonneg=True), cp.Variable(T, nonneg=True), cp.Variable()
    E = cp.cumsum(up - down)                                          # the balance, summed from an empty start
    con = [g + down >= demand + up, up <= power, down <= power, E <= energy, p >= g] + ([E >= 0] if floor else [])
    bill = price @ g + charge_for_peak * p
    q = cp.Problem(cp.Minimize(bill), con)
    q.solve(**HIGHS)
    if extra is not None:
        q = cp.Problem(cp.Minimize(extra(g, E)), con + [bill <= q.value + 1e-6])
        q.solve(**HIGHS)
    return bill.value, p.value, g.value, E.value


bill, peak, draw, stored = campus(D, C)
near(bill, 70_960, 1e-3), near(peak, 7, 1e-6), near(max(draw), peak, 1e-6)
for t in range(4):                                                    # draw and stored energy are the same in every optimal plan
    for part in (0, 1):
        lo, hi = [campus(D, C, extra=lambda g, E, s=s: s * (g, E)[part][t])[2 + part][t] for s in (1, -1)]
        near(lo, hi, 1e-4), near(lo, ([5, 5, 7, 4], [2, 2, 0, 0])[part][t], 1e-4)
# second method: all net flows of -2, ..., 2 MW, hour by hour
best = min((C @ (D + f) + 10_000 * max(D + f), f) for f in product(range(-2, 3), repeat=4)
           if min(np.cumsum(f)) >= 0 and max(np.cumsum(f)) <= 4)
near(best[0], bill, 1e-3)
assert best[1] == (2, 0, -2, 0)
none = C @ D + 10_000 * max(D)
near(campus(D, C, power=0)[0], none, 1e-3)
P.says(f"bill ${bill:,.0f}", f"without a battery ${none:,.0f}", "draw in MW: [5. 5. 7. 4.]", "stored in MWh: [2. 2. 0. 0.]", "p = 7.0 MW",
       f"= {bill:,.0f}$ dollars", f"{C @ D:.0f} + 10,000 \\cdot 9 = {none:,.0f}$ dollars")
near(40 * D.sum() + 10 * (14 - 2), 960), near(C @ np.array([5, 5, 7, 4]), 960), near(D.sum(), 21), near(D[1] + D[2], 14)
P.says("$40 \\cdot 21 + 10 \\cdot 12 = 960$", "$200 + 250 + 350 + 160 = 960$ dollars", f"has $4 \\cdot 4 + 1 = {4 * 4 + 1}$ variables")
low, _, _, e = campus(D, C, floor=False)
near(e[-1], -8, 1e-4)
P.says(f"from ${bill:,.0f} to ${low:,.0f}, by half a percent", "ends at $-8$ MWh")
near((bill - low) / bill, 0.005, 5e-4)
P.says(f"from 9 to 7 MW, which saves ${10_000 * (9 - 7):,}")
f = np.array([2, 0, -2, 0])                                           # the "yes" of the vote: the row of each hour, read with "and"
assert all(D + f <= 7) and any(D + f == 7)

# ---------- the week: from the solver, and from a recursion that uses no solver
start = 250 * 24
week = load("island_2025")["load"][start:start + 7 * 24]
W, price = 9 * week / week.max(), 30 + 20 * week / week.max()


def need(limit, power=2.0):
    """least energy capacity that keeps the draw at or below the limit: what has to be in the battery, hour by hour, going backward"""
    r, most = 0.0, 0.0
    for d in W[::-1]:
        if d - limit > power + 1e-9:
            return np.inf
        r = max(0.0, r + d - limit) if d > limit else max(0.0, r - min(power, limit - d))
        most = max(most, r)
    return most if r < 1e-9 else np.inf                               # the battery is empty at the start


def lowest_peak(energy):
    lo, hi = 0.0, 9.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if need(mid) <= energy else (mid, hi)
    return hi


for energy in (4, 8, 16, 24):
    top = campus(W, price, energy=float(energy))[1]
    near(top, lowest_peak(energy), 1e-4)
    P.says(f"battery of 2 MW and {energy:2d} MWh: peak {top:.2f} MW")
P.says(f"peak falls from 9 to {lowest_peak(4):.2f} MW, not to 7", f"hours above 7 MW on Friday: {(W[96:120] > 7).sum()}",
       f"stays above 7 MW for {(W[96:120] > 7).sum()} hours")


def least_energy(limit):
    T = len(W)
    g, up, down, cap = cp.Variable(T, nonneg=True), cp.Variable(T, nonneg=True), cp.Variable(T, nonneg=True), cp.Variable()
    E = cp.cumsum(up - down)
    q = cp.Problem(cp.Minimize(cap), [g + down >= W + up, up <= 2, down <= 2, E >= 0, E <= cap, g <= limit])
    q.solve(**HIGHS)
    return q.value


sizes = [least_energy(8), least_energy(7)]
near(sizes[0], need(8), 1e-4), near(sizes[1], need(7), 1e-4)
P.answers("p-size", sizes)
over = lambda day, limit: np.maximum(W[24 * day:24 * day + 24] - limit, 0).sum()
near(sizes[0], over(4, 8), 1e-4)                                      # the worst day decides
assert over(4, 8) == max(over(d, 8) for d in range(7))
excess = sum(over(d, 7) for d in (3, 4, 5))
span = slice(72 + 12, 120 + 12)                                       # Thursday noon to Saturday noon contains the two nights
room = np.minimum(np.maximum(7 - W[span], 0), 2).sum()
near(excess - room, sizes[1], 0.05)
P.says(f"exceeds 7 MW by {over(4, 7):.1f} MWh", f"exceeds the limit by {excess:.1f} MWh in total", f"to charge only {room:.1f} MWh",
       f"the difference, {excess - room:.1f} MWh", f"exceeds 8 MW by {over(4, 8):.2f} MWh", f"results are {sizes[0]:.2f} and {sizes[1]:.2f} MWh")

# ---------- the figure: draws over s, the power moved from hour 3 to hour 1 (50 units per MW across, 26 per MW up)
top = lambda s: max(3 + s, 5, 9 - s)
near(top(2), 7), near(min(top(s) for s in np.linspace(0, 2, 201)), 7)
at = lambda x, y: ((x - 44) / 50, 3 + (222 - y) / 26)
a, b, m = at(69, 92), at(284, 113), at(176.5, 102.5)
assert a[1] <= top(a[0]) and b[1] <= top(b[0]) and m[1] > top(m[0])
near((a[0] + b[0]) / 2, m[0]), near((a[1] + b[1]) / 2, m[1])

# ---------- the discount
x = cp.Variable(3, nonneg=True)
q = cp.Problem(cp.Minimize(np.array([50, 30, 40]) @ x), [x[0] <= 40, cp.sum(x) >= 60])
q.solve(**HIGHS)
near(x.value[1], 60, 1e-6)
real = lambda e: 50 * min(e, 40) + 30 * max(e - 40, 0) + 40 * (60 - e)
P.says(f"= {q.value:,.0f}$ dollars. The status is optimal", f"$2,000 + 600 = {real(60):,.0f}$ dollars", f"The lowest cost is ${min(real(e) for e in np.linspace(0, 60, 601)):,.0f}")
for e in (0, 15, 40):
    near(real(e), 2400 + 10 * e)
for e in (40, 50, 60):
    near(real(e), 3200 - 10 * e)

# ---------- the hub
def hub(unit=10, pump=2, boiler=1e3, forgotten=False):
    g, u, b, h = cp.Variable(nonneg=True), cp.Variable(nonneg=True), cp.Variable(nonneg=True), cp.Variable(nonneg=True)
    q = cp.Problem(cp.Minimize(60 * g + 20 * (u + b)), [g + 0.4 * u >= 10 + (0 if forgotten else h), 0.5 * u + 0.8 * b + 3 * h >= 12, u <= unit, h <= pump, b <= boiler])
    q.solve(**HIGHS)
    return q.status, q.value, None if g.value is None else [float(v.value) for v in (g, u, b, h)]


plan = [8, 10, 1.25, 2]
near(60 * 8 + 20 * 11.25, hub()[1], 1e-6), near(8 + 4, 10 + 2), near(0.5 * 10 + 0.8 * 1.25 + 3 * 2, 12)
P.answers("p-hub", [hub()[1]])
# second method: a cheapest plan is found among the plans in which four of the rows hold with equality
rows = np.array([[1, 0.4, 0, -1], [0, 0.5, 0.8, 3], [0, -1, 0, 0], [0, 0, 0, -1], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])
rhs, cost = np.array([10, 12, -10, -2, 0, 0, 0, 0.0]), np.array([60, 20, 20, 0.0])
found = []
for pick in product(range(8), repeat=4):
    if len(set(pick)) == 4 and list(pick) == sorted(pick) and abs(np.linalg.det(rows[list(pick)])) > 1e-9:
        v = np.linalg.solve(rows[list(pick)], rhs[list(pick)])
        if (rows @ v >= rhs - 1e-9).all():
            found.append((cost @ v, *v))
near(min(found)[0], hub()[1], 1e-6)
P.says(f"no cogeneration unit: ${hub(unit=0)[1]:.0f}", f"no heat pump: ${hub(pump=0)[1]:.0f}", f"no boiler: {hub(boiler=0)[0]}", f"all devices: ${hub()[1]:.0f}",
       f"= {hub(unit=0, pump=0)[1]:.0f}$ dollars", f"$480 + 225 = {hub()[1]:.0f}$ dollars", f"= {0.5 * 10 + 3 * 2:.0f}$ MW of heat")
status, value, (g, u, b, h) = hub(forgotten=True)
near(g + 0.4 * u - h, 8, 1e-6), near(60 * 2, hub()[1] - value, 1e-6)
P.says(f"reports ${value:.0f} for the hour", f"{g:.0f} MW from the grid, {0.4 * u:.0f} MW from the unit, {h:.0f} MW into the heat pump", "left with 8 MW of power but needs 10", "worth $120 per hour")

# ---------- exercises
P.answers("p-sentences", [8 * 4])
P.says(f"Eighteen quarter hours at 7 kW give {18 * 7 * 0.25} kWh", f"Seventeen give {17 * 7 * 0.25} kWh")
assert 18 * 7 * 0.25 >= 30 > 17 * 7 * 0.25 and 5 * 7 >= 30 > 4 * 7
assert all(f <= 0.4 * 100 for f in (39, 31, 30)) and 41 > 0.4 * (41 + 30 + 29) and sum((39, 31, 30)) == 100 == sum((41, 30, 29))
rule = lambda p: p[1] == 0 or p[0] >= 50
assert rule((50, 40)) and rule((0, 0)) and not rule((25, 20))


def segments(load_mw, slope1, slope2):
    s = cp.Variable(3, nonneg=True)
    q = cp.Problem(cp.Minimize(np.array([slope1, slope2, 28]) @ s), [cp.sum(s) >= load_mw, s <= np.array([100, 50, 120])])
    q.solve(**HIGHS)
    return q.value, s.value


true = lambda a, load_mw, s1, s2: s1 * min(a, 100) + s2 * max(a - 100, 0) + 28 * (load_mw - a)
outputs = lambda load_mw: np.arange(max(0, load_mw - 120), 150.01, 0.5)
v1, s1 = segments(240, 20, 35)
near(v1, min(true(a, 240, 20, 35) for a in outputs(240)), 1e-6)       # rising slopes: the model is exact
v2, s2 = segments(180, 35, 20)
real2 = true(s2[0] + s2[1], 180, 35, 20)
P.answers("p-segments", [v1, v2, real2])
P.says("$A_1 = 100$, $B = 120$ and $A_2 = 20$", "$A_2 = 50$, $B = 120$ and $A_1 = 10$")
near(s1[1], 20, 1e-6), near(s2[0], 10, 1e-6)
least, at_a = min((true(a, 180, 35, 20), a) for a in outputs(180))
near(at_a, 150)
P.says(f"$4,500 + 840 = {least:,.0f}$ dollars", f"$2,100 + 3,360 = {real2:,.0f}$ dollars")

z, w = cp.Variable(), cp.Variable(2, nonneg=True)
flow, box = 0.6 * w[0] - 0.4 * w[1], [w[0] <= 100, w[1] <= 120]
q = cp.Problem(cp.Maximize(z), [z >= flow, z >= -flow] + box)
q.solve(**HIGHS)
assert "unbounded" in q.status, q.status
turned = cp.Problem(cp.Maximize(z), [z <= flow, z <= -flow] + box).solve(**HIGHS)
ends = [cp.Problem(cp.Maximize(s * flow), box).solve(**HIGHS) for s in (1, -1)]
near(max(ends), max(abs(0.6 * i - 0.4 * j) for i in range(101) for j in range(121)), 1e-6)
P.answers("p-absolute", [turned, max(ends)])
P.says(f"$0.6 \\cdot 100 = {ends[0]:.0f}$ MW", f"$0.4 \\cdot 120 = {ends[1]:.0f}$ MW")

# the lines of the last exercise: C is the largest of its lines when the slopes rise, and not otherwise
for slopes in ([10, 20, 35], [5, 5, 40], [30, 20, 25]):
    width, knots = np.array([40.0, 30, 50]), np.array([0, 40.0, 70, 120])
    value = np.concatenate([[0], np.cumsum(width * slopes)])
    grid = np.linspace(0, 120, 481)
    curve = np.interp(grid, knots, value)
    lines = np.array([value[i] + slopes[i] * (grid - knots[i]) for i in range(3)]).max(axis=0)
    assert np.allclose(curve, lines) == (sorted(slopes) == slopes)

# what the page says about cvxpy: Minimize(max) is accepted, Maximize(max) is an error
v = cp.Variable(2, nonneg=True)
near(cp.Problem(cp.Minimize(cp.max(v)), [cp.sum(v) >= 4]).solve(**HIGHS), 2, 1e-6)
try:
    cp.Problem(cp.Maximize(cp.max(v)), [cp.sum(v) <= 4]).solve(**HIGHS)
except cp.error.DCPError:
    near.count += 1
else:
    raise AssertionError("cvxpy accepted Maximize(max)")
P.done()
