"""Numbers of session 25: each is computed here from the statement of the problem, then looked for on the page.
Method: for a fixed offer the optimal outputs, prices and multipliers form a polyhedron (feasible for both problems, equal values).
The leader's profit is linear on it, so two linear programs give its best and its worst value, ties included. A merit order
stacked by hand and the mixed-integer program of the page have to agree with them."""
import contextlib
import io
import re

import highspy
import numpy as np
from scipy.optimize import linprog
from course_tools import load
from page_numbers import Page, near

P = Page("large-scale-optimization/25-bilevel")
rng = np.random.default_rng(25)


def code(anchor):
    """the Python block after this place of the page"""
    return re.search(r"```\{\.python\}\n(.*?)```", P.raw[P.raw.index(anchor):], re.S).group(1)


def face(offers, size, demand, goal, M=None):
    """max and min of goal @ (P, price, mu) over all optimal answers of the market; None if the bound M on mu leaves nothing"""
    n, offers, size = len(size), np.array(offers, float), np.array(size, float)
    G = np.hstack([np.zeros((n, n)), np.ones((n, 1)), -np.eye(n)])              # price - mu <= offer
    E = np.array([np.r_[np.ones(n), np.zeros(n + 1)], np.r_[offers, -demand, size]])
    box = [(0, s) for s in size] + [(None, None)] + [(0, M)] * n
    out = []
    for sign in (-1, 1):
        r = linprog(sign * np.array(goal, float), A_ub=G, b_ub=offers, A_eq=E, b_eq=[demand, 0], bounds=box, method="highs")
        if r.status == 2:
            return None
        assert r.status == 0, r.message
        out.append(sign * r.fun)
    return out


def profit(b, rivals, size, demand, cost, M=None):
    """best and worst profit of plant 0 with the offer b, by the linear form of its revenue"""
    size = np.array(size, float)
    goal = np.r_[-cost, -np.array(rivals, float), demand, 0, -size[1:]]
    return face(np.r_[b, rivals], size, demand, goal, M)


def stacked(offers, size, demand, last=()):
    """merit order: outputs and price, plants in `last` after others with the same offer"""
    out, left = np.zeros(len(size)), demand
    for i in sorted(range(len(size)), key=lambda i: (offers[i], i in last)):
        out[i] = min(size[i], left)
        left -= out[i]
        if out[i] > 0:
            price = offers[i]
    return out, price


def earns(i, offers, size, demand, cost, last=()):
    out, price = stacked(offers, size, demand, last)
    return (price - cost) * out[i]


# ---- round 1: the example, the table of the lab, the figure
SIZE, RIVALS = [100, 100, 100], [30, 60]
for b in (0, 10, 29.99, 30, 30.01, 45, 59, 59.99, 60, 60.01, 80):
    hi, lo = profit(b, RIVALS, SIZE, 150, 10)
    near(hi, earns(0, [b, 30, 60], SIZE, 150, 10), 1e-6)
    near(lo, earns(0, [b, 30, 60], SIZE, 150, 10, last=(0,)), 1e-6)
row = {}
for b in (10, 45, 59.99, 60):
    out, price = stacked([b, 30, 60], SIZE, 150)
    row[b] = price, out[0], (price - 10) * out[0], 150 * price, (price - 30) * out[1], out @ [10, 30, 60]


def money(v):
    return f"{v:,.2f}" if round(v, 2) % 1 else f"{v:,.0f}"


for b, name in ((10, "10, its cost"), (45, "45"), (59.99, "59.99"), (60, "60, leader first")):
    price, mw, own, pays, _, _ = row[b]
    P.says(f"<tr><td>{name}</td><td>${money(price)}/MWh</td><td>{mw:.0f} MW</td><td>${money(own)}</td><td>${money(pays)}</td></tr>")
out, price = stacked([60, 30, 60], SIZE, 150, last=(0,))
P.says(f"<tr><td>60, rival first</td><td>${price:.0f}/MWh</td><td>{out[0]:.0f} MW</td><td>${(price - 10) * out[0]:.0f}</td><td>${150 * price:,.0f}</td></tr>")
at_cost, best = row[10], row[59.99]
P.says(rf"$(30 - 10) \cdot 100 = {at_cost[2]:,.0f}$ dollars", f"\\${earns(0, [30.0000001, 30, 60], SIZE, 150, 10):,.0f} just above 30, \\${earns(0, [59, 30, 60], SIZE, 150, 10):,.0f} at 59",
       f"In whole cents it is 59.99, with a profit of \\${money(best[2])}",
       rf"$150 \cdot 59.99 = {best[3]:,.2f}$ dollars instead of \${at_cost[3]:,.0f}",
       f"Of the additional \\${money(best[3] - at_cost[3])} the leader gets \\${money(best[2] - at_cost[2])} and rival 1 gets \\${money(best[4] - at_cost[4])}",
       f"The other \\${best[5] - at_cost[5]:,.0f} is lost, because 50 MW are produced at 30 instead of 10")
near(best[3] - at_cost[3], best[2] - at_cost[2] + best[4] - at_cost[4] + best[5] - at_cost[5], 1e-6)
near(best[5] - at_cost[5], 50 * (30 - 10), 1e-6)
offers = np.arange(0, 8001) / 100
search = {last: np.array([earns(0, [b, 30, 60], SIZE, 150, 10, last) for b in offers]) for last in ((), (0,))}
assert offers[search[()].argmax()] == 60 and offers[search[(0,)].argmax()] == 59.99
near(search[()].max(), 2500)
near(search[(0,)].max(), 2499.5, 1e-9)
# the price-taker's rule in the first vote: an offer accepted first earns no more than an offer at cost
near(earns(0, [29.99, 30, 60], SIZE, 150, 10), at_cost[2])
# the figure: profits at the jumps, and the coordinates that the drawing uses for them
for b, first, rival in ((30, 2000, 1000), (60, 2500, 0)):
    hi, lo = profit(b, RIVALS, SIZE, 150, 10)
    near(hi, first, 1e-6)
    near(lo, rival, 1e-6)
    x = 48 + 4.5 * b
    P.says(f'cx="{x:.0f}" cy="{246 - 0.08 * first:.0f}" r="6.5"', f'cx="{x:.0f}" cy="{246 - 0.08 * rival:.0f}" r="6"')
P.says("below 30: 2,000", "leader first: 2,000", "rival 1 first: 1,000", "leader first: 2,500", "rival 2 first: 0")

# ---- the tie at 60: every split has the same cost for the operator
for split in (0, 20, 50):
    near(30 * 100 + 60 * split + 60 * (50 - split), 6000)
P.says(rf"$30 \cdot 100 + 60 \cdot 50 = {30 * 100 + 60 * 50:,}$ dollars", "Anything from \\$0 to \\$2,500")
hi, lo = profit(60, RIVALS, SIZE, 150, 10)
near(hi, 2500, 1e-6)
near(lo, 0, 1e-6)
near((60 - 10) * 25, 1250)                                     # option B: equal shares
P.says("In whole cents the pessimistic solution is 59.99, with \\$2,499.50")

# ---- valid and invalid constants: the best value over all offers when no multiplier may exceed M
grid = np.r_[np.arange(0, 80.5, 0.5), 59.99]


def reported(M, rivals=RIVALS, size=SIZE, demand=150, cost=10, tries=grid):
    values = [(v[0], b) for b in tries if (v := profit(b, rivals, size, demand, cost, M))]
    return max(values)


for M, value in ((60, 2500), (30, 2500), (29, 2450), (25, 2250), (10, 2000)):
    near(reported(M)[0], value, 1e-6)
near(reported(25)[1], 55)
near(profit(30, RIVALS, SIZE, 150, 10, M=0)[0], 2000, 1e-6)    # the offer of 30 with every multiplier at zero
P.says(r"The best offer needs $\mu_2 = 60 - 30 = 30$", f"the model returns {reported(25)[1]:.0f} and \\${reported(25)[0]:,.0f}",
       f"the price in this case cannot exceed 40, at which the leader earns \\${50 * (40 - 10):,}", f"then reports \\${reported(10)[0]:,.0f}")
# the bound on the price: over random offers no optimal multiplier exceeds 60 and no reduced cost exceeds the cap of 80
for _ in range(40):
    b = rng.uniform(0, 80)
    unit = np.eye(7)
    assert face([b, 30, 60], SIZE, 150, unit[3])[0] <= 60 + 1e-9
    for i in range(3):
        assert face([b, 30, 60], SIZE, 150, unit[4 + i])[0] <= 60 + 1e-9
        assert np.array([b, 30, 60])[i] - face([b, 30, 60], SIZE, 150, unit[3] - unit[4 + i])[1] <= 80 + 1e-9

# ---- the two propositions on random markets
for _ in range(60):
    n = rng.integers(3, 8)
    size, offer = rng.uniform(20, 120, n), rng.uniform(5, 90, n)
    demand = rng.uniform(0.2, 0.9) * size.sum()
    lead = rng.permutation(n)[:rng.integers(1, n - 1)]
    out, price = stacked(offer, size, demand)
    mu = np.maximum(price - offer, 0)
    rest = [i for i in range(n) if i not in lead]
    near(price * out[lead].sum(), price * demand - sum(offer[i] * out[i] + size[i] * mu[i] for i in rest), 1e-6)
    near(offer @ out, price * demand - size @ mu, 1e-6)        # equal values: the outputs and the multipliers are optimal
near(9000 - (3000 + 3000), 60 * 50)
P.says(r"$9{,}000 - (3{,}000 + 3{,}000) = 3{,}000 = 60 \cdot 50$ dollars")
# KKT conditions and optimality are the same thing for random linear programs min q y, W y >= h, y >= 0
for _ in range(20):
    W, y0, w0 = rng.uniform(0, 1, (4, 6)), rng.uniform(0, 3, 6) * (rng.random(6) < 0.5), rng.uniform(0, 2, 4) * (rng.random(4) < 0.5)
    h = W @ y0 - (w0 == 0) * rng.uniform(0, 1, 4)              # built so that (y0, w0) satisfies the conditions
    q = W.T @ w0 + (y0 == 0) * rng.uniform(0, 1, 6)
    r = linprog(q, A_ub=-W, b_ub=-h, bounds=[(0, None)] * 6, method="highs")
    near(r.fun, q @ y0, 1e-7)

# ---- the cells of the page, against the numbers above
space = {}
printed = io.StringIO()
with contextlib.redirect_stdout(printed):
    exec(code("#cell-kkt"), space)
    exec(code("#cell-search"), space)
lines = printed.getvalue().splitlines()
for line, (M, value, price, mw) in zip(lines, ((60, 2500, 60, 50), (25, 2250, 55, 50), (10, 2000, 30, 100))):
    assert line == f"M = {M}: profit {value:,} $, price {price} $/MWh, {mw} MW sold", line
    near(reported(M)[0], value, 1e-6)
assert lines[3:] == ["offer 60.00: profit 2,500.00 $ if ties go to the leader", "offer 59.99: profit 2,499.50 $ if ties go to the rivals"]
P.says(*lines)

# the day: one offer for 24 hours
rivals, size = [20, 30, 45, 60, 75], [100] + [60] * 5
day = np.round(0.35 * load("island_2025")["load"][360:384])


def whole(b, last):
    return sum(earns(0, [b] + rivals, size, d, 10, last) for d in day)


tries = sorted({c for r in rivals + [10, 80] for c in (r - 0.01, r)} | set(np.arange(0, 80.01, 0.25)))
top = max(tries, key=lambda b: whole(b, ()))
sure = max(tries, key=lambda b: whole(b, (0,)))
near(top, 45)
near(sure, 44.99)
low = day < 220
assert low.sum() == 13 and (day != 220).all() and (day > 200).all() and day.max() < 280
P.says(f"{whole(45, ()):,.0f} $ a day, offer 45.00, by the solver; upper bound {whole(45, ()):,.0f} $", f"{whole(44.99, (0,)):,.0f} $ a day, offer 44.99, sure at every tie",
       f"{whole(10, (0,)):,.0f} $ a day, offer 10.00, at cost", f"In {low.sum()} hours the load is below 220 MW. An offer at cost is then paid 30",
       f"an offer of 45 sells {min(day[low]) - 120:.0f} to {max(day[low]) - 120:.0f} MW at 45")
for r in rivals[2:]:                                           # the curve with ties against the leader peaks one cent below each offer
    near(max(whole(b, (0,)) for b in np.arange(100 * (r - 10), 100 * (r + 5) + 1) / 100), whole(r - 0.01, (0,)), 1e-6)
assert all(stacked([10] + rivals, size, d)[1] == 30 for d in day[low])
assert all(stacked([45] + rivals, size, d)[1] == 45 for d in day[low]) and max(d - 120 for d in day[low]) <= 100
# 16 January: hour 360 of the year
near((16 - 1) * 24, 360)
# a constant of 1e9: the program reports more than any offer earns, because the solver's tolerance on a binary is 1e-6
h = highspy.Highs()
near(h.getOptionValue("mip_feasibility_tolerance")[1], 1e-6, 1e-12)
near(1e9 * 1e-6, 1000, 1e-9)
P.says("With $M = 10^9$ such a binary lets a multiplier of 1,000 pass")
again = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(code("#cell-kkt"), again)
    exec(code("#cell-search"), again)
    exec(code("#cell-day").replace("M=80", "M=1e9").split("def earned")[0], again)
assert -again["r"].cost > whole(45, ()) + 1000, again["r"].cost

# ---- round 2: two owners
def pair(a, b, last=()):
    out, price = stacked([a, b, 60], SIZE, 150, last)
    return (price - 10) * out[0], (price - 30) * out[1], price


for a, b in ((10, 30), (59.99, 30), (10, 59.99)):
    A, B, price = pair(a, b)
    P.says(f"<tr><td>{a}</td><td>{b}</td><td>${money(price)}/MWh</td><td>${money(A)}</td><td>${money(B)}</td></tr>")
A = {(a, b): pair(a, b) for a in (10, 59.99) for b in (30, 59.99)}
P.says(f"| A offers 10 | {money(A[10, 30][0])} and {money(A[10, 30][1])} | {money(A[10, 59.99][0])} and {money(A[10, 59.99][1])} |",
       f"| A offers 59.99 | {money(A[59.99, 30][0])} and {money(A[59.99, 30][1])} | a tie |",
       f"In round 1 the best offer was 59.99, and it earned \\${money(A[59.99, 30][0])}", f"When the leader offered 59.99, you earned \\${money(A[59.99, 30][1])}")
near(A[10, 59.99][0] / A[59.99, 30][0], 2, 1e-9)               # twice as much


def answer(i, other):
    """largest profit of owner i over all offers in whole cents, when it goes last among equal offers"""
    pay = [pair(b, other, (0,))[0] if i == 0 else pair(other, b, (1,))[1] for b in offers]
    return max(pay), offers[int(np.argmax(pay))]


for a, b in ((10, 59.99), (59.99, 30)):
    near(answer(0, b)[0], pair(a, b)[0], 1e-9)
    near(answer(1, a)[0], pair(a, b)[1], 1e-9)

# ---- error analysis, ledger
P.says(r"$150 \cdot 60 = 9{,}000$ dollars, against \$4,500", "The offer 59.99 has one optimal dispatch and earns \\$2,499.50", "here \\$2,500", "The pessimistic value, also \\$2,500, is not attained; in whole cents the best is \\$2,499.50 at 59.99")
near(*[v for v in profit(59.99, RIVALS, SIZE, 150, 10)], 1e-6)

# ---- exercise: three rivals
R3, S3 = [25, 45, 60], [120, 100, 80, 100]
near(profit(20, R3, S3, 200, 15)[0], 1200, 1e-6)
near(profit(35, R3, S3, 200, 15)[0], 100 * (35 - 15), 1e-6)
near(profit(50, R3, S3, 200, 15)[0], 20 * (50 - 15), 1e-6)
assert 20 * (60 - 15) == 900
pay = np.array([earns(0, [b] + R3, S3, 200, 15, (0,)) for b in np.arange(0, 6501) / 100])
hi, lo = profit(45, R3, S3, 200, 15)
near(hi, 3000, 1e-6)
P.answers("p-stack", [pay.argmax() / 100, pay.max(), lo])
P.says(r"$10 \cdot 120 = 1{,}200$ dollars", rf"$100 \cdot 29.99 = {pay.max():,.0f}$ dollars", f"59.99, earns only \\${pay[5999]:.2f}", rf"the leader earns $20 \cdot 30 = {lo:.0f}$ dollars")

# ---- exercise: an investor and a line; best and worst answer of the lower level for every capacity
def line(x):
    """max and min of the investor's profit over all optimal (y1, y2, price, mu)"""
    E = [[10, 40, -80, x]]                                     # equal values of both problems
    G = [[-1, -1, 0, 0], [0, 0, 1, -1], [0, 0, 1, 0]]          # balance, and the two rows of the dual problem
    out = []
    for sign in (-1, 1):
        r = linprog(sign * np.array([-10, -40, 80, 0]), A_ub=G, b_ub=[-80, 10, 40], A_eq=E, b_eq=[0], bounds=[(0, x), (0, None), (0, None), (0, None)], method="highs")
        assert r.status == 0
        out.append(sign * r.fun - 12 * x)
    return out


for x in np.arange(0, 100.5, 0.5):
    hi, lo = line(x)
    near(hi, 18 * x if x <= 80 else -12 * x, 1e-6)
    near(lo, 18 * x if x < 80 else -12 * x, 1e-6)
P.answers("p-investor", list(line(80)))
P.says(r"$(30 - 12)\, x = 18x$", "the profit is $-12x$", "reports \\$1,440", "At a price of 10 the investor loses \\$960")

# ---- exercise: a constant from another hour
wide = np.r_[np.arange(0, 200.5, 1), 59.99, 60.01]
near(reported(None, demand=250, tries=wide)[0], 9500, 1e-6)
near(reported(None, demand=250, tries=wide)[1], 200)
near(reported(60, demand=250, tries=wide)[0], 5000, 1e-6)
near(profit(90, RIVALS, SIZE, 250, 10, 60)[0], 4000, 1e-6)
assert profit(90.5, RIVALS, SIZE, 250, 10, 60) is None         # above 90 the bound on mu_2 leaves no answer
near(reported(170, demand=250, tries=wide)[0], 9500, 1e-6)
assert reported(169.9, demand=250, tries=wide)[0] < 9500 - 1
P.answers("p-pivotal", [9500, 170])
P.says("earns \\$5,000", f"which is \\${50 * (200 - 10):,} at the limit of 200", r"$\mu_2 = 200 - 30 = 170$", "can reach 90 at most, at which the leader earns \\$4,000")
A, h, gain, high = space["hour"](250, RIVALS, SIZE, 60, cap=200)
near(-space["lp"](-gain, A, h, high, equal=[0], integer=range(8, 14)).cost, 5000, 1e-4)
A, h, gain, high = space["hour"](250, RIVALS, SIZE, 170, cap=200)
near(-space["lp"](-gain, A, h, high, equal=[0], integer=range(8, 14)).cost, 9500, 1e-4)

# ---- exercise: only the rivals' offers matter; the claim on random markets, then the three hours
for _ in range(40):
    n = rng.integers(2, 6)
    a, size, cost = np.sort(rng.choice(np.arange(5, 95), n, replace=False)).astype(float), rng.integers(20, 120, n + 1).astype(float), rng.uniform(0, 60)
    demand, cap = 0.5 + np.floor(rng.uniform(0.2, 0.95) * size.sum()), 100.0
    pay = np.array([earns(0, np.r_[b, a], size, demand, cost) for b in np.arange(0, 100.25, 0.25)])
    near(pay.max(), max(earns(0, np.r_[b, a], size, demand, cost) for b in [*a, cap]), 1e-9)
    inner = np.array([earns(0, np.r_[b, a], size, demand, cost) for b in np.linspace(a[0] + 0.01, a[1] - 0.01, 9)])
    assert (np.diff(inner) >= -1e-9).all()
three = {b: [abs(round(profit(b, RIVALS, SIZE, d, 10)[0], 6)) for d in (80, 150, 250)] for b in (30, 60, 80)}
P.answers("p-candidates", [max(three, key=lambda b: sum(three[b])), max(sum(v) for v in three.values())])
P.says("$" + " + ".join(f"{v:,.0f}" for v in three[30]) + f" = {sum(three[30]):,.0f}$ dollars", "$" + " + ".join(f"{v:,.0f}" for v in three[60]) + f" = {sum(three[60]):,.0f}$",
       f"at 80 only \\${three[80][2]:,.0f} in the last hour")
near(sum(three[80]), three[80][2], 1e-6)

# ---- exercise: best answers, first the program of the solution, then every offer in whole cents
printed = io.StringIO()
with contextlib.redirect_stdout(printed):
    exec(code("{#p-answers}"), space)
assert printed.getvalue().splitlines() == ["owner A offers low from 35 $/MWh on", "owner B offers low from 45 $/MWh on"], printed.getvalue()
P.answers("p-answers", [35, 45])
for i, edge in ((0, 35), (1, 45)):
    assert answer(i, edge)[1] < edge and answer(i, edge - 0.01)[1] == 59.99
near(100 * (35 - 10), 2500)
near(100 * (45 - 30), 1500)
for a, b, calm in ((59.99, 34.99, True), (59.99, 35, False), (44.99, 59.99, True), (45, 59.99, False), (59.99, 0, True), (0, 59.99, True), (40, 50, False), (59.99, 59.99, False)):
    worst = pair(a, b, (0,)), pair(a, b, (1,))
    still = all(answer(0, b)[0] <= w[0] + 1e-9 and answer(1, a)[0] <= w[1] + 1e-9 for w in worst)
    assert still == calm, (a, b)
P.says("Either A offers 59.99 and B at most 34.99, or B offers 59.99 and A at most 44.99")

# ---- questions: withholding, and the revenue in a network
out, price = stacked([10, 30, 60], [49.99, 100, 100], 150)
near(price, 60)
P.says(rf"$49.99 \cdot 50 = {(price - 10) * out[0]:,.2f}$ dollars")
near(out[2], 0.01, 1e-9)
for _ in range(30):                                            # three buses in a ring, equal reactances; plants 0 to 5 at buses 0, 1, 2, 0, 1, 2
    offer, size, need = rng.uniform(5, 90, 6), rng.uniform(40, 120, 6), rng.uniform(20, 90, 3)
    H, limit = np.array([[1, -1, 0], [2, 1, 0], [1, 2, 0]]) / 3, rng.uniform(10, 60, 3)
    at = np.tile(np.eye(3), 2)
    r = linprog(offer, A_ub=np.vstack([H @ at, -H @ at]), b_ub=np.r_[limit + H @ need, limit - H @ need], A_eq=[np.ones(6)], b_eq=[need.sum()], bounds=[(0, s) for s in size], method="highs")
    if r.status == 2:
        continue
    up, down = -r.ineqlin.marginals[:3], -r.ineqlin.marginals[3:]
    node = r.eqlin.marginals[0] - H.T @ (up - down)            # the price at every bus
    mu = -r.upper.marginals
    lead = [0, 4]
    rest = [1, 2, 3, 5]
    near(sum(node[i % 3] * r.x[i] for i in lead), node @ need - sum(offer[i] * r.x[i] + size[i] * mu[i] for i in rest) - limit @ (up + down), 1e-5)
P.done()
