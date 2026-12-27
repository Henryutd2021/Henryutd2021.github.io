"""Numbers of session 1: each is computed here from the statement of the problem, by a solver and by the merit order, then looked for on the page."""
import datetime

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/01-one-hour")
NAMES = ["Base", "Mid", "Peaker"]
CAP, COST = np.array([400.0, 300.0, 200.0]), np.array([10.0, 40.0, 100.0])


def solve(demand, cap=CAP, cost=COST, low=None, hours=1.0):
    """outputs and cost of one step from the solver; None when no dispatch exists"""
    p = cp.Variable(len(cap))
    con = [cp.sum(p) >= demand, p >= (0 if low is None else np.array(low, float)), p <= cap]
    q = cp.Problem(cp.Minimize(cost @ p * hours), con)
    q.solve(solver=cp.HIGHS)
    return None if q.status != "optimal" else (np.round(p.value, 9) + 0.0, q.value)      # + 0.0: no negative zero


def fill(demand, cap=CAP, cost=COST):
    """the same by the merit order, without a solver"""
    out, left = np.zeros(len(cap)), demand
    for i in np.argsort(cost, kind="stable"):
        out[i] = min(cap[i], left)
        left -= out[i]
    return out, float(cost @ out)


def one_more(demand, **kw):
    return solve(demand + 1, **kw)[1] - solve(demand, **kw)[1]


# the two methods agree at every load, the optimum is the only one (the outputs agree too), and nothing serves more than 900 MW
for d in list(range(0, 901, 25)) + [350, 351, 380, 381, 600, 601, 701, 751, 899]:
    (a, ca), (b, cb) = solve(d), fill(d)
    near(ca, cb, 1e-6)
    near(np.abs(a - b).max(), 0, 1e-6)
assert solve(900) is not None and solve(901) is None and solve(950) is None
near(CAP.sum(), 900)
P.says("which is 900 MW in Meridian", "the plants can produce 900 MW", "What does the model say about a load of 950 MW?")

# the opening board, the vote and the worked example
for name, c, v in zip(NAMES, CAP, COST):
    P.says(f"| {name} | {c:.0f} MW | \\${v:.0f}/MWh |")
(b, m, k), c600 = solve(600)
c601, avg = solve(601)[1], c600 / 600
P.says(f"{b:.0f} MW from Base and {m:.0f} MW from Mid. The hour costs \\${c600:,.0f}, an average of \\${avg:.0f}/MWh",
       f"\\${c601 - c600:.0f}. Base is full at {b:.0f} MW", f"Mid runs at {m:.0f} of its {CAP[1]:.0f} MW")
P.says(f"{b:.0f}, {m:.0f} and {k:.0f} MW. $C(600) = 400 \\cdot 10 + 200 \\cdot 40 = {c600:,.0f}$ dollars per hour",
       f"${c600:,.0f} / 600 = {avg:.0f}$ dollars per megawatt-hour", f"$C(601) = {c601:,.0f}$ dollars per hour",
       f"${c601:,.0f} - {c600:,.0f} = {c601 - c600:.0f}$ dollars per megawatt-hour")
gain, loss = (30 - avg) * 10, solve(610)[1] - c600 - 30 * 10
P.says(f"$(30 - 20) \\cdot 10 = {gain:.0f}$ dollars", f"$(40 - 30) \\cdot 10 = {loss:.0f}$ dollars")
P.says(f"At 601 MW the average is \\${c601 / 601:.2f}/MWh", "raises the average by three cents")
near(round(100 * (c601 / 601 - avg)), 3)

# the exchange argument on the numbers: two moves, each from the last plant that runs to the first that is not full
p, moves = np.array([200.0, 300.0, 100.0]), []
P.says(f"for \\${COST @ p:,.0f}", f"200, 300 and 100 MW, which costs \\${COST @ p:,.0f} per hour")
while True:
    i, j = int(np.argmax(p < CAP)), int(np.max(np.nonzero(p)))
    if i >= j:
        break
    step = min(CAP[i] - p[i], p[j])
    moves.append((CAP[i] - p[i], p[j], step, COST[i], COST[j], (COST[i] - COST[j]) * step))
    p[i] += step
    p[j] -= step
    moves[-1] += (float(COST @ p),)
assert len(moves) == 2 <= len(CAP) - 1
for room, run, step, ci, cj, change, now in moves:
    P.says(f"\\min\\{{{room:.0f}, {run:.0f}\\}} = {step:.0f}$ MW", f"$({ci:.0f} - {cj:.0f}) \\cdot {step:.0f} = {change:,.0f}$, to {now:,.0f} dollars per hour")
near(np.abs(p - solve(600)[0]).max(), 0, 1e-6)
P.says("The dispatch is now 300, 300 and 0 MW", "The dispatch is 400, 200 and 0 MW. Mid is both")

# the argument on random fleets: from any dispatch at most N - 1 moves lead to the optimum, and no move raises the cost
rng = np.random.default_rng(1)
for _ in range(300):
    n = int(rng.integers(2, 7))
    cap, cost = rng.integers(1, 50, n).astype(float), np.sort(rng.integers(0, 60, n).astype(float))
    q = np.floor(cap * rng.random(n))
    d, count = q.sum(), 0
    while (q < cap).any() and (q > 0).any() and np.argmax(q < cap) < np.max(np.nonzero(q)):
        i, j = int(np.argmax(q < cap)), int(np.max(np.nonzero(q)))
        s = min(cap[i] - q[i], q[j])
        assert (cost[i] - cost[j]) * s <= 0
        q[i], q[j], count = q[i] + s, q[j] - s, count + 1
    assert count <= n - 1
    near(cost @ q, fill(d, cap, cost)[1], 1e-9)

# the drawing of the cost curve: 0 to 900 MW lie between x = 64 and 620, 0 to 36,000 $ between y = 308 and 14
x, y = lambda d: 64 + (620 - 64) / 900 * d, lambda c: 308 - (308 - 14) / 36000 * c
for d in (0, 400, 600, 700, 900):
    P.says(f'"{x(d):.1f}"'.replace(".0", ""), f'"{y(solve(d)[1] if d else 0):.1f}"'.replace(".0", ""))
P.says("At 600 MW the two slopes are 40 and 20 dollars")

# the table behind the lab
for d in (300, 400, 600, 700, 800, 900):
    out, cost = solve(d)
    more = "cannot be served" if d == 900 else f"${one_more(d):.0f}"
    P.says(f"<td>{d} MW</td><td>{out[0]:.0f}, {out[1]:.0f}, {out[2]:.0f} MW</td><td>${cost:,.0f}</td><td>${cost / d:.2f}/MWh</td><td>{more}</td>")
P.says(f"At exactly 400 MW, one more megawatt costs \\${one_more(400):.0f} and one less saves \\${solve(400)[1] - solve(399)[1]:.0f}")

# the year behind the discussion: shares, the lowest load, no hour in which one more megawatt costs 10
year = load("island_2025")["load"]
served = year[year + 1 <= CAP.sum()]
out = np.array([fill(d)[0] for d in np.unique(served)])
weight = np.array([(served == d).sum() for d in np.unique(served)])
share = (out * weight[:, None]).sum(0) / served.sum()
more = np.array([one_more(d) for d in np.unique(served)])
assert 0.62 < share[0] < 2 / 3 and not np.isclose(more, 10).any()
P.says("Base produces almost two thirds of the energy", f"produces 400 of {served.mean():.0f} MW on average", f"never below {year.min():.0f} MW", "in none of them does one more megawatt cost \\$10")
day = datetime.date(2025, 1, 1) + datetime.timedelta(days=159)
assert (day.month, day.day, day.weekday()) == (6, 9, 0)
P.says("start = 159 * 24 # Monday, 9 June, is 159 days after 1 January")

# the error analysis, the ledger and the summary
near(one_more(600), 40)
near(one_more(350), 10)
P.says(f"with {CAP[0] - solve(350)[0][0]:.0f} MW to spare", f"{solve(351)[1]:,.0f} − {solve(350)[1]:,.0f} = {one_more(350):.0f}",
       f"12,000 / 600 = \\${avg:.0f}/MWh", f"found as $C(601) - C(600)$; here {one_more(600):.0f}")

# exercise 1
(e1, e2, e3), c750 = solve(750)
P.answers("p-two-loads", [one_more(380), c750 / 750, one_more(750)])
P.says(f"{solve(380)[0][0]:.0f}, 0 and 0 MW, \\${solve(380)[1]:,.0f} per hour", f"Base has {400 - 380} MW of room", f"{e1:.0f}, {e2:.0f} and {e3:.0f} MW",
       f"$4,000 + 12,000 + 5,000 = {c750:,.0f}$", f"${c750:,.0f}/750 = {c750 / 750:.0f}$")
near(400 * 10, 4000)
near(300 * 40, 12000)
near(50 * 100, 5000)

# exercise 2: Base between 250 and 400 MW
low = [250, 0, 0]
(u1, u2, u3), c200 = solve(200, low=low)
P.answers("p-minimum", [c200, one_more(200, low=low)])
P.says(f"{u1:.0f}, {u2:.0f} and {u3:.0f} MW, at \\${c200:,.0f} per hour", f"It produces {u1 + u2 + u3 - 200:.0f} MW more than the load")
near(solve(600, low=low)[1], c600, 1e-6)

# exercise 3: steps of a quarter of an hour, with and without the length of the step
right, wrong = solve(600, hours=0.25), solve(600)
P.answers("p-quarter", [wrong[1], right[1]])
near(np.abs(right[0] - wrong[0]).max(), 0, 1e-6)
P.says(f"which is {right[1]:,.0f} dollars", "four times too high", f"The program reports \\${wrong[1]:,.0f} for each step")
near(96 * wrong[1] / (24 * c600), 4)

# exercise 4: a wind farm of 150 MW at no running cost; the page's own function
code = P.raw[P.raw.index("def merit_order"):]
space = {"np": np}
exec(code[:code.index("```")], space)
for d in range(0, 901, 50):
    near(COST @ space["merit_order"](d, CAP, COST), solve(d)[1], 1e-6)
assert len(range(0, 901, 50)) == 19
wcap, wcost = np.append(CAP, 150), np.append(COST, 0)
w = space["merit_order"](600, wcap, wcost)
P.answers("p-loop", [solve(600, cap=wcap, cost=wcost)[1], one_more(600, cap=wcap, cost=wcost)])
near(wcost @ w, solve(600, cap=wcap, cost=wcost)[1], 1e-6)
P.says(f"{w[3]:.0f} MW of wind, {w[0]:.0f} MW of Base and {w[1]:.0f} MW of Mid", "$4,000 + 2,000 = 6,000$ dollars per hour, half as much as before")
near(2 * (wcost @ w), c600)

# exercise 5: the average against the marginal cost, without and with a fixed cost of 5,000 $ per hour for Base
def average(d, fixed=0.0):
    return (fill(d)[1] + fixed) / d


def slope(d):
    return (fill(d + 1e-3)[1] - fill(d)[1]) / 1e-3


grid = np.arange(1, 900)
assert all(average(d) <= slope(d) + 1e-6 for d in grid) and all(np.diff([slope(d) for d in grid]) >= -1e-6)
above = [d for d in grid if average(d, 5000) > slope(d) + 1e-6]
assert above == list(range(1, 400))
P.answers("p-average", [max(above) + 1])
for d, value in ((200, 10 + 5000 / 200), (650, 40 - 7000 / 650), (820, 100 - 49000 / 820)):
    near(average(d, 5000), value, 1e-9)
P.says("$10 + 5{,}000/D$", "$(9{,}000 + 40(D - 400))/D = 40 - 7{,}000/D$", "$100 - 49{,}000/D$")
assert 400 * slope(400) >= fill(400)[1] + 5000 and 399 * slope(399) < fill(399)[1] + 5000       # an hour paid at its marginal cost

# the questions: Mid at 100 MW or more at a load of 450 MW
(q1, q2, q3), c450 = solve(450, low=[0, 100, 0])
P.says(f"{q1:.0f} MW of Base and {q2:.0f} MW of Mid, for \\${c450:,.0f}")
assert q1 < 400 and c450 > solve(450)[1]
P.done()
