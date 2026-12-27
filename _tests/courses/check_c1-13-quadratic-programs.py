"""Numbers of session 13: each is computed here from the statement of the problem, then looked for on the page.
Two methods for every dispatch: the price found by bisection with the rule of the page, and the quadratic program given to a solver."""
import json
import re

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/13-quadratic-programs")
BIG = 1e5
TIGHT = dict(solver=cp.CLARABEL, tol_gap_abs=1e-10, tol_gap_rel=1e-10, tol_feas=1e-10)
usd = lambda v: f"{v:,.2f}".replace(".00", "")


def answers(price, c, q, top):
    """each unit alone: the output that earns most at this price, on a parabola"""
    return np.clip((price - np.array(c, float)) / np.array(q, float), 0, np.array(top, float))


def fleet(c, q, top, demand=None, buyers=()):
    """least cost for a fixed demand (MW), or largest welfare for buyers (a, b) with the inverse demand a - b D.
    Returns outputs, price, multipliers of the upper limits, of the lower limits, cost, loads; both methods must agree."""
    c, q, top = (np.array(v, float) for v in (c, q, top))
    x, d = cp.Variable(len(c)), cp.Variable(max(1, len(buyers)))
    a, b = (np.array([v[k] for v in buyers] or [0.0]) for k in (0, 1))
    need = cp.sum(d) if buyers else demand
    balance, up, low = cp.sum(x) >= need, x <= top, x >= 0
    worth = a @ d - b @ cp.square(d) / 2
    model = cp.Problem(cp.Minimize(c @ x + q @ cp.square(x) / 2 - (worth if buyers else 0)), [balance, up, low, d >= 0])
    model.solve(**TIGHT)
    lo, hi = 0.0, 1000.0                                                     # the lambda search
    for _ in range(100):
        price = (lo + hi) / 2
        wants = sum(max(0, (u - price) / v) for u, v in buyers) if buyers else demand
        lo, hi = (price, hi) if answers(price, c, q, top).sum() < wants else (lo, price)
    out = answers(price, c, q, top)
    marginal = c + q * out
    near(np.abs(out - x.value).max(), 0, 2e-2), near(price, balance.dual_value, 1e-3)
    mu, nu = np.maximum(0, price - marginal), np.maximum(0, marginal - price)
    near(np.abs(mu - up.dual_value).max(), 0, 1e-3), near(np.abs(nu - low.dual_value).max(), 0, 1e-3)
    return dict(P=out, price=price, mu=mu, nu=nu, cost=c @ out + q @ out**2 / 2, D=[max(0, (u - price) / v) for u, v in buyers])


# the vote: two plants, 300 MW
C, Q = [10, 16], [0.1, 0.05]
C1, C2 = (lambda p: 10 * p + 0.05 * p * p), (lambda p: 16 * p + 0.025 * p * p)
near(C1(140) / 140, 17), near(C2(160) / 160, 20)
up, down, now = C1(150) + C2(150), C1(130) + C2(170), C1(140) + C2(160)
near(up - now, 7.5), near(down - now, 7.5)
P.says(f"by ${up - now:.2f} per hour", f"${{10 + 0.1 \\cdot 140 = {10 + 0.1 * 140:.0f}}}$", f"${{16 + 0.05 \\cdot 160 = {16 + 0.05 * 160:.0f}}}$",
       f"the hour would cost ${C1(300):,.0f} instead of ${now:,.0f}")
near((20 - 17) * 10, 30)                                                     # the tempting answer: the difference of the averages

# round 1: the table, the lab without JavaScript, the example
for price in (10, 16, 20, 24, 30):
    a, b = answers(price, C, Q, [400, 400])
    gap = 300 - a - b
    word = "served" if abs(gap) < 1e-9 else f"{gap:.0f} MW missing" if gap > 0 else f"{-gap:.0f} MW surplus"
    P.says(f"<tr><td>{price}</td><td>{a:.0f}</td><td>{b:.0f}</td><td>{a + b:.0f}</td><td>{word}</td></tr>")
    P.says(f"| {price} | {a:.0f} | {b:.0f} | {a + b:.0f} |" if price != 24 else f"At ${price}/MWh the plants produce {a:.0f} and {b:.0f} MW, which add up to the load of 300 MW")
near((10 - 16) / 0.05, -120)
P.says("${16 + 0.05P_2 = 10}$ gives $-120$ MW")
free, held = fleet(C, Q, [BIG, BIG], 300), fleet(C, Q, [BIG, 120], 300)
near(free["price"], 24, 1e-9), near(held["price"], 28, 1e-9), near(held["mu"][1], 6, 1e-9)
P.says(f"${{\\lambda = {free['price']:.0f}}}$ dollars per megawatt-hour", f"${{P_1 = {free['P'][0]:.0f}}}$ and ${{P_2 = {free['P'][1]:.0f}}}$ MW",
       f"${{{C1(140):,.0f} + {C2(160):,.0f} = {free['cost']:,.0f}}}$ dollars per hour", f"${{\\lambda = {held['price']:.0f}}}$ and ${{P_1 = {held['P'][0]:.0f}}}$ MW",
       f"${{16 + 0.05 \\cdot 120 = {16 + 0.05 * 120:.0f}}}$", f"${{28 - 22 = {held['mu'][1]:.0f}}}$",
       f"${{{C1(180):,.0f} + {C2(120):,.0f} = {held['cost']:,.0f}}}$ dollars per hour, ${held['cost'] - free['cost']:.0f} more")
P.says(f"<tr><td>28, with plant 2 limited to 120 MW</td><td>{held['P'][0]:.0f}</td><td>120</td><td>300</td><td>served</td></tr>")
near(fleet(C, Q, [BIG, 120], 300.001)["cost"] - held["cost"], 0.028, 1e-5), near(held["cost"] - fleet(C, Q, [BIG, 120.001], 300)["cost"], 0.006, 1e-5)
P.says("One more megawatt of load now costs $28, and all of it comes from plant 1. One more megawatt of the limit saves $6")

# round 2: six units, 575 MW, and the calls from the interval 0 to 64
UNITS = {"A": (10, 0.05, 200), "B": (14, 0.1, 150), "C": (18, 0.1, 100), "D": (20, 0.05, 240), "E": (24, 0.2, 100), "F": (40, 0.1, 80)}
for name, (c, q, top) in UNITS.items():
    P.says(f"| {name} | ${c} + {q}P$ | 0 | {top} |")
c6, q6, t6 = zip(*UNITS.values())
lo, hi, k = 0, 64, 0
while True:
    k, price = k + 1, (lo + hi) / 2
    out = answers(price, c6, q6, t6)
    P.says("| " + " | ".join(f"{v:.0f}" for v in (k, price, *out, out.sum())) + " |")
    if abs(out.sum() - 575) < 1e-9:
        break
    lo, hi = (price, hi) if out.sum() < 575 else (lo, price)
near(k, 6), near(price, 27)
six = fleet(c6, q6, t6, 575)
near(six["price"], 27, 1e-9), near(six["mu"][0], 7, 1e-9), near(six["nu"][5], 13, 1e-9), near(10 + 0.05 * 200, 20)
P.says("Six calls find the price", "Units B to E are between their limits and have a marginal cost of 27", "with a marginal cost of 20, and the multiplier of this limit is 7", "would cost 40, and the multiplier is 13")
near(answers(27, c6, q6, (BIG, *t6[1:]))[0], 340)
wrong = fleet(c6, q6, (BIG, *t6[1:]), 575)
P.says("it answers 340 MW at a price of 27", f"ends near {wrong['price']:.2f}, and {575 - answers(wrong['price'], c6, q6, t6).sum():.0f} MW of the load are not served")
assert 100 * 64 / 2**20 < 0.01 and round(3**20 / 1e9, 1) == 3.5              # cents after twenty calls; assumed active sets
P.says("Twenty calls narrow $64 to less than a hundredth of a cent", "one of ${3^{20}}$, about 3.5 billion")

# the first cell: calls from the interval 0 to 60 until the sum is within 0.01 MW
for limit, ref in ((400, free), (120, held)):
    lo, hi, calls = 0, 60, []
    while True:
        calls.append((lo + hi) / 2)
        s = answers(calls[-1], C, Q, [400, limit]).sum()
        lo, hi = (calls[-1], hi) if s < 300 else (lo, calls[-1])
        if abs(s - 300) <= 0.01:
            break
    P.says(f"{ref['price']:.2f} $/MWh, outputs [{ref['P'][0]:.0f}. {ref['P'][1]:.0f}.] MW {len(calls)} calls: " + " ".join(str(np.round(v, 2)) for v in calls[:6]) + " ...")

# the island on 14 May 2025: the output and the chart of the second cell, from the rule alone
F, YEAR = load("island_units"), load("island_2025")["load"]
top, run = F["pmax"], F["cost"]
c10, q10, day = 0.9 * run, 0.2 * run / top, YEAR[24 * 133 : 24 * 134]
near(sum((31, 28, 31, 30)) + 14 - 1, 133), near(len(top), 10)
near(np.abs(c10 * top + q10 * top**2 / 2 - run * top).max(), 0, 1e-9)        # full output costs as much as with the constant cost


def search(need, high=200.0):
    lo, hi = 0.0, high
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if answers(mid, c10, q10, top).sum() < need(mid) else (lo, mid)
    return mid


price = np.array([search(lambda _: d) for d in day])
marginal = c10[:, None] + q10[:, None] * np.array([answers(v, c10, q10, top) for v in price]).T
P.says(f"{price.min():.1f} to {price.max():.1f} $/MWh: price over the day", "0.0 $/MWh: largest gap between the limits", "0.0 $/MWh: largest difference from the lambda search")
curves = json.loads(re.search(r'class="cx-chart">(.*?)</script>', P.raw, re.S)[1])["series"]
assert sorted(curves) == ["Base, unit B1", "Mid, unit M1", "Peaker, unit P1"]
assert [F["name"][i] for i in (0, 2, 6)] == ["B1", "M1", "P1"] if "name" in F else True
for name, i in (("Base, unit B1", 0), ("Mid, unit M1", 2), ("Peaker, unit P1", 6)):
    near(np.abs(np.array(curves[name], float) - (price - marginal[i])).max(), 0, 0.02)
near((price - marginal[0]).sum(), 1200, 10)
P.says("Over the day, one more megawatt of B1 would have saved about $1,200")

# round 3: three linear systems, against the solver and the hand method
buyers = fleet(C, Q, [BIG, BIG], buyers=[(60, 0.1)])
sharp = fleet(C, Q, [BIG, 120], buyers=[(60, 0.1)])
near(buyers["price"], 25.5, 1e-9), near(buyers["D"][0], 345, 1e-6), near(sharp["price"], 29, 1e-9), near(sharp["D"][0], 310, 1e-6)
K = lambda q, c, A, b: np.linalg.solve(np.block([[np.diag(q), -np.array(A).T], [np.array(A), np.zeros((len(b), len(b)))]]), [*(-v for v in c), *b])
A, B, D = K(Q, C, [[1, 1]], [300]), K(Q, C, [[1, 1], [0, 1]], [300, 120]), K([*Q, 0.1], [*C, -60], [[1, 1, -1]], [0])
near(np.abs(A - [*free["P"], free["price"]]).max(), 0, 1e-9), near(np.abs(B - [*held["P"], held["price"], -held["mu"][1]]).max(), 0, 1e-9)
near(np.abs(D - [*buyers["P"], buyers["D"][0], buyers["price"]]).max(), 0, 1e-6)
P.says(" ".join(["A", *(f"{v:.1f}" for v in A), "B", *(f"{v:.1f}" for v in B), "C", *(f"{v:.1f}" for v in D)]))
P.says("${P = (140, 160),}$ ${\\lambda = 24}$", "${P = (180, 120),}$ ${\\lambda = 28,}$ ${\\nu = -6}$", "${P = (155, 190),}$ ${D = 345,}$ ${\\lambda = 25.5}$", f"${{60 - 0.1 \\cdot 345 = {60 - 0.1 * 345:.1f}}}$")
P.says(f"gives ${{\\lambda = {buyers['price']:.1f}}}$. The load is {buyers['D'][0]:.0f} MW, and the plants produce {buyers['P'][0]:.0f} and {buyers['P'][1]:.0f} MW",
       f"gives ${{\\lambda = {sharp['price']:.0f}}}$. The load falls to {sharp['D'][0]:.0f} MW, and plant 1 produces {sharp['P'][0]:.0f} MW")
fixed = fleet(C, Q, [BIG, 120], 345)["price"]
P.says(f"would raise the price to {fixed:.1f}, by {fixed - buyers['price']:.0f} dollars. Here the buyers use less, so the price rises by only {sharp['price'] - buyers['price']:.1f}")

# the exercises
no, m = fleet([12, 17, 24], [0.1, 0.05, 0.1], [BIG] * 3, 470), fleet([12, 17, 24], [0.1, 0.05, 0.1], [150, 300, 300], 470)
P.answers("p-three", [m["price"], m["P"][1], m["mu"][0]])
near(no["price"], 29.25, 1e-9), near(no["P"][0], 172.5, 1e-6), near(m["P"][2], 60, 1e-6), near(12 + 0.1 * 150, 27)
P.says("so ${\\lambda = 29.25}$, and unit 1 would produce 172.5 MW", "Units 2 and 3 produce 260 and 60 MW")
e, f = (fleet([12], [0.04], [t], buyers=[(50, 0.1), (80, 0.2)]) for t in (BIG, 300))
P.answers("p-buyers", [e["price"], f["price"], f["mu"][0]])
near(np.abs(np.array([*e["D"], *e["P"], *f["D"], *f["P"]]) - [200, 250, 450, 100, 200, 300]).max(), 0, 1e-6), near(12 + 0.04 * 300, 24)
P.says("The loads are 200 and 250 MW, and the plant produces 450 MW", "The loads are 100 and 200 MW", "The factories give up 100 MW and the households 50")
near(np.abs(K([0.04, 0.1, 0.2], [12, -50, -80], [[1, -1, -1]], [0]) - [450, 200, 250, 30]).max(), 0, 1e-9)
g1, g2 = (lambda p: 9 * p + 0.04 * p * p), (lambda p: 15 * p + 0.02 * p * p)
g = fleet([9, 15], [0.08, 0.04], [BIG] * 2, 360)
old = g1(220) + g2(140)
near(g1(220) / 220, 17.8), near(g2(140) / 140, 17.8), near(g["P"][1], 190, 1e-6)
P.answers("p-averages", [g["P"][0], old - g["cost"]])
P.says("cost $17.80/MWh on average", f"${{9 + 0.08 \\cdot 220 = {9 + 0.08 * 220:.1f}}}$ and ${{15 + 0.04 \\cdot 140 = {15 + 0.04 * 140:.1f}}}$", f"saves about ${26.6 - 20.6:.0f}",
       f"at ${{\\lambda = {g['price']:.1f}}}$. The cost falls from ${old:,.0f} to ${g['cost']:,.0f} per hour, by ${old - g['cost']:.0f}", f"The averages are now ${g1(170) / 170:.2f} and ${g2(190) / 190:.2f}")

elastic = np.array([search(lambda v, d=d: max(0, d - 2 * (v - 40))) for d in day])
served = day - 2 * (elastic - 40)
outs = np.array([answers(v, c10, q10, top) for v in elastic]).T
idle = ((outs > 0.01) & (outs < top[:, None] - 0.01)).sum(axis=0) == 0
peak = int(np.argmax(elastic))
P.answers("p-island", [elastic.max(), served[peak], idle.sum()])
P.says(f"falls from ${price.max():.2f} to ${elastic.max():.2f}/MWh, and the load in that hour from {day[peak]:.0f} to {served[peak]:.1f} MW",
       "In six hours Base and Mid are full and no peaker runs. The load is then 700 MW", f"between ${elastic[idle].min():.2f} and ${elastic[idle].max():.2f}")
near(idle.sum(), 6), near(np.abs(served[idle] - 700).max(), 0, 1e-6), near(int(np.argmax(price)), peak), near(np.abs(outs[6:, idle]).max(), 0)
assert 1.1 * run[2:6].max() < elastic[idle].min() and elastic[idle].max() < 0.9 * run[6:].min()        # no unit has this marginal cost
x, d = cp.Variable((10, 24), nonneg=True), cp.Variable(24, nonneg=True)      # the program of the solution, with a solver
balance = cp.sum(x, axis=0) >= d
cp.Problem(cp.Minimize(c10 @ cp.sum(x, axis=1) + q10 @ cp.sum(cp.square(x), axis=1) / 2 - (40 + day / 2) @ d + cp.sum_squares(d) / 4), [balance, x <= top[:, None]]).solve(**TIGHT)
near(np.abs(balance.dual_value - elastic).max(), 0, 0.02), near(np.abs(d.value - served).max(), 0, 0.05)

y = cp.Variable(2, nonneg=True)                                              # losses on the way from unit 2
arrives = 290 + 0.001 * cp.square(y[1]) - y[0] - y[1] <= 0
lossy = lambda a, b: 22 * a + 0.02 * a * a + 8 * b + 0.08 * b * b
cp.Problem(cp.Minimize(22 * y[0] + 0.02 * cp.square(y[0]) + 8 * y[1] + 0.08 * cp.square(y[1])), [arrives]).solve(solver=cp.CLARABEL)
near(y.value[0], 200, 0.02), near(y.value[1], 100, 0.02), near(200 + 100 - 0.001 * 100**2, 290)
P.answers("p-losses", [float(arrives.dual_value), 8 + 0.16 * 100])
b = np.linspace(0, 200, 2_000_001)                                           # every split that covers the load and the loss
a = 290 + 0.001 * b * b - b
near(b[np.argmin(lossy(a, b))], 100, 1e-3)
i = np.argmin(np.abs(22 + 0.04 * a - 8 - 0.16 * b))                          # the split with equal marginal costs
P.says(f"the hour would cost ${lossy(a[i], b[i]):,.0f} instead of ${lossy(200, 100):,.0f}", "${24 = 30 \\cdot 0.8}$", "The line loses 10 MW")

# the questions
near(1.1 * run[2:6].max(), 41.8), near(0.9 * run[6:].min(), 82.8), near(top[:6].sum(), 700)
P.says("the last unit of Mid is full at 41.80, and the first peaker starts at 82.80")
w = lambda p: 30 * p - 0.05 * p * p
near(30 - 0.1 * 100, 20), near(min(w(p) + w(200 - p) for p in range(201)), w(200))
P.says(f"the hour costs ${2 * w(100):,.0f}. One unit alone costs ${w(200):,.0f}")
P.says(f"plant 1 is paid ${24 * 140:,} per hour and costs ${C1(140):,.0f}. The difference of ${24 * 140 - C1(140):,.0f}")

# the theorem on random fleets: outputs that satisfy its table are the solver's, with limits at both ends
rng = np.random.default_rng(13)
for _ in range(20):
    n = int(rng.integers(2, 8))
    c, q, low = rng.uniform(5, 60, n), rng.uniform(0.005, 0.2, n), rng.uniform(0, 80, n)
    high = low + rng.uniform(20, 300, n)
    demand = low.sum() + rng.uniform(0.05, 0.95) * (high - low).sum()
    lo, hi = 0.0, 500.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if np.clip((mid - c) / q, low, high).sum() < demand else (lo, mid)
    x = cp.Variable(n)
    balance = cp.sum(x) >= demand
    cp.Problem(cp.Minimize(c @ x + q @ cp.square(x) / 2), [balance, x >= low, x <= high]).solve(**TIGHT)
    near(np.abs(np.clip((mid - c) / q, low, high) - x.value).max(), 0, 0.02)
P.done()
