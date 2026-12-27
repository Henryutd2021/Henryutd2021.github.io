"""Numbers of session 20: each is computed here from the statement of the problem, then looked for on the page.
Every dispatch is a linear program of its own; a price counts only if one more and one less megawatt cost the same, and is compared with this difference."""
import datetime
import json
import re

import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import linprog

P = Page("energy-optimization/20-reserves")
G = dict(c=[20, 50], K=[100, 100], Q=[50, 20])                                                  # the two plants of the example
ISLAND = dict(c=[10, 40, 100], K=[400, 300, 200], Q=[160, 60, 0])
usd = lambda v: f"{v:,.0f}"                                                                     # noqa: E731


def least(units, demand, need, ask=None, short=None):
    """least cost, P, R and the megawatts of reserve that are missing (only with a price for them); None when nothing is feasible"""
    c, K, Q = (np.array(units[k], float) for k in "cKQ")
    n, one = len(c), np.eye(len(c))
    r = np.zeros(n) if ask is None else np.array(ask, float)
    A = np.r_[[np.r_[-np.ones(n), np.zeros(n), 0], np.r_[np.zeros(n), -np.ones(n), -1]], np.c_[one, one, np.zeros(n)]]
    s = linprog(np.r_[c, r, short or 0], A_ub=A, b_ub=[-demand, -need, *K], bounds=[(0, None)] * n + [(0, q) for q in Q] + [(0, None if short else 0)], method="highs")
    return None if s.status else (s.fun, s.x[:n], s.x[n:2 * n], s.x[-1])


def prices(units, demand, need, step=1.0, **more):
    """energy price and reserve price as the cost of one more megawatt; the same for one less, so both are unique"""
    base, out = least(units, demand, need, **more)[0], []
    for d, r in ((step, 0), (0, step)):
        up, down = (least(units, demand + s * d, need + s * r, **more)[0] for s in (1, -1))
        near(up - base, base - down, 1e-6)
        out.append((up - base) / step)
    return out


def own(c, K, Q, lam, rho):
    """the most that one plant can earn at these prices: the corners of its own limits"""
    q = min(K, Q)
    return max(0, (lam - c) * K, rho * q, (lam - c) * (K - q) + rho * q)


# the opening vote and the first note
near(50 - 20, 30)
P.says("produces 100 MW at a running cost of $20/MWh, and the energy price is $50/MWh", "$30. A megawatt that stands ready gives up $50 of revenue but saves $20 of running cost", "Unit A ran at 30 MW and could have added 70 MW at once")

# as much reserve as the largest plant covers the loss of any one plant: random schedules, also poor ones
rng = np.random.default_rng(20)
for _ in range(300):
    n = int(rng.integers(3, 8))
    K, Q = rng.uniform(50, 300, n), rng.uniform(40, 200, n)
    need, demand = K.max(), 0.4 * K.sum()
    s = linprog(rng.uniform(-1, 1, 2 * n), A_ub=np.r_[[np.r_[-np.ones(n), np.zeros(n)], np.r_[np.zeros(n), -np.ones(n)]], np.c_[np.eye(n), np.eye(n)]], b_ub=[-demand, -need, *K],
                bounds=[(0, None)] * n + [(0, q) for q in Q], method="highs")
    if s.status == 0:
        out, held = s.x[:n], s.x[n:]
        assert all(held.sum() - held[k] >= out[k] - 1e-6 for k in range(n))

# two plants by hand
plain, ref = least(G, 150, 0), least(G, 150, 40)
near(plain[0], 4500), near(ref[0], 5100)
lam, rho = prices(G, 150, 40)
near(lam, 50), near(rho, 30)
P.says(f"= {plain[0]:,.0f}$ dollars".replace(",", "{,}"), f"G1 backs down to {ref[1][0]:.0f} MW, and G2 goes up to {ref[1][1]:.0f} MW", f"$80 \\cdot 20 + 70 \\cdot 50 = {usd(ref[0])}$ dollars",
       f"The cost is ${usd(least(G, 151, 40)[0])}, so $\\lambda = {lam:.0f}$", f"The cost is ${usd(least(G, 150, 41)[0])}, so $\\mu^{{\\mathrm R}} = 50 - 20 = {rho:.0f}$")
more = least(G, 150, 41)
near(more[1][0], 79), near(more[1][1], 71), near(more[2][0], 21)
P.says("G1 holds 21 MW and produces 79 MW, and G2 produces 71 MW")
for need, want in ((5, 0), (19, 0), (21, 30), (35, 30), (49, 30)):                              # the table of requirements
    near(prices(G, 150, need)[1], want)
assert least(G, 150, 50.01) is None and least(G, 150, 50) is not None
near(least(G, 150, 21)[0] - least(G, 150, 20)[0], 30), near(least(G, 150, 20)[0] - least(G, 150, 19)[0], 0)
P.says("| below 20 MW | G2, which has room to spare | 0 |", "| 20 to 50 MW | G1, which backs down while G2 produces more | 30 |", "| above 50 MW | no plant: 150 and 50 MW use all the capacity | no schedule |",
       "At exactly 20 MW, one megawatt more costs $30 but one megawatt less saves nothing")

# the settlement
paid, held, cost = lam * ref[1], rho * ref[2], np.array(G["c"]) * ref[1]
gain = paid + held - cost
P.says(f"| Paid for energy, $ | {usd(paid[0])} | {usd(paid[1])} | {usd(paid.sum())} |", f"| Paid for reserve, $ | {usd(held[0])} | {usd(held[1])} | {usd(held.sum())} |",
       f"| Running cost, $ | {usd(cost[0])} | {usd(cost[1])} | {usd(cost.sum())} |", f"| Profit, $ | {usd(gain[0])} | {usd(gain[1])} | {usd(gain.sum())} |",
       "$20 \\cdot (50 - 20) = 600$ dollars of margin", f"Its profit is ${usd(gain[0])}, the same as without the requirement", f"It pays ${usd(paid.sum() + held.sum())} instead of ${usd(prices(G, 150, 5)[0] * 150)}, and production costs ${usd(ref[0] - plain[0])} more")
near(own(20, 100, 50, 50, 0), gain[0])
near(ref[0] - least(dict(G, Q=[50, 21]), 150, 40)[0], 30)                                       # one more megawatt that G2 could add
P.says("would save $30: its ramp limit has the price $\\overline\\nu_2 = 30$")

# the proposition on random systems: (a) room to spare, (b) the margin of the plant that does both, (c) every plant's own best answer
seen = [0, 0]
for _ in range(400):
    n = int(rng.integers(2, 6))
    u = dict(c=rng.uniform(5, 120, n), K=rng.uniform(50, 300, n), Q=rng.uniform(5, 120, n))
    demand, need = rng.uniform(0.2, 0.9) * u["K"].sum(), rng.uniform(0.05, 0.9) * u["Q"].sum()
    s = least(u, demand, need)
    if s is None or least(u, demand + 0.01, need + 0.01) is None:
        continue
    lam_, rho_ = prices(u, demand, need, step=0.01)
    for c, K, Q, x, y in zip(u["c"], u["K"], u["Q"], s[1], s[2]):
        near((lam_ - c) * x + rho_ * y, own(c, K, Q, lam_, rho_), 1e-3)
        if x + y < K - 0.1 and y < Q - 0.1:
            near(rho_, 0, 1e-4)
            seen[0] += 1
        if x > 0.1 and 0.1 < y < Q - 0.1:
            near(rho_, lam_ - c, 1e-4)
            seen[1] += 1
assert min(seen) > 60

# the figure: the corners of what G1 can do, and what they earn at three reserve prices
X, Y = (lambda mw: 46 + 3 * mw), (lambda mw: round(214 - 3.8 * mw))                             # noqa: E731
P.says(f"M{X(0)} {Y(0)}H{X(100)}L{X(50)} {Y(50)}H{X(0)}Z", f'cx="{X(80)}" cy="{Y(20)}"', f'cx="{X(100)}" cy="{Y(0)}"', f'cx="{X(50)}" cy="{Y(50)}"')
corners = {q: [30 * x + q * y for x, y in ((100, 0), (80, 20), (50, 50))] for q in (20, 30, 40)}
assert set(corners[30]) == {3000} and np.argmax(corners[20]) == 0 and np.argmax(corners[40]) == 2
near(30 * (3000 / 30 - 50 * 20 / 30) + 20 * 50, corners[20][0]), near(30 * (3500 / 30), corners[40][2])                    # the dashed lines: equal profit through the best corner
P.says(f"M{X(100)} {Y(0)}L{X(200 / 3):.0f} {Y(50)}M{X(50)} {Y(50)}L{X(350 / 3):.0f} {Y(0)}", "At a reserve price of 30, every point of the thick edge earns $3,000")


# the market: eight units of Base with offers of their own, Mid and the Peaker at cost
def market(need, energy=None, reserve=None):
    e, r = [10.0] * 8 if energy is None else energy, [0.0] * 8 if reserve is None else reserve
    u, ask = dict(c=[*e, 40, 100], K=[50] * 8 + [300, 200], Q=[20] * 8 + [60, 0]), [*r, 0, 0]
    s, (lam, rho) = least(u, 525, need, ask=ask), prices(u, 525, need, step=0.01, ask=ask)
    true = np.array([10] * 8 + [40, 100])
    return dict(lam=lam, rho=rho, P=s[1], R=s[2], pays=525 * lam + need * rho, cost=float(true @ s[1]), profit=(lam - true) * s[1] + rho * s[2])


for need, ask in ((50, 30), (110, 30), (110, 0), (210, 0)):
    m = market(need, reserve=[ask] * 8)
    P.says(f"<td>{need} MW</td><td>${ask}</td><td>${m['lam']:.0f}/MWh</td><td>${m['rho']:.0f}</td><td>${usd(m['pays'])}</td>")
for ask, want in ((0, 2100), (29, 2100), (31, 1500)):
    near(market(110, reserve=[ask] + [30] * 7)["profit"][0], want, 1e-3)
P.says("$2,100 in all with an ask of 0 or 29, and $1,500 with an ask of 31", "gives up a margin of $40 - 10 = 30$ dollars on energy")
calm, windy = market(50), market(110)
near(calm["R"][:8].sum(), 0), near(windy["R"][:8].sum(), 50), near(windy["rho"], 30)
near(market(110, reserve=[30] * 8)["rho"], 30 + 30, 1e-6)
near(np.ptp(windy["profit"][:8]), 0, 1e-3), near(windy["profit"][0], 1500, 1e-3)                # with asks of 0 no unit gains by holding or by not holding
near(windy["R"][8], 60), near(windy["R"][9], 0), near(windy["P"][9], 0)                         # Mid is at its limit, so Base holds the last megawatt
P.says("Mid already holds its 60 MW", "$30 \\cdot 30 + 20 \\cdot 30 = 1{,}500$ dollars", "$50 \\cdot 30 = 1{,}500$", "| Peaker | 200 | 100 | 0: it needs more than ten minutes |")
P.says("the reserve price is $30 + 30 = 60$", "For reserve they first ask $30", "The operator requires 50 MW of reserve, the size of one unit", "60 MW below its forecast, so 110 MW is required")
near(windy["cost"] - calm["cost"], 50 * 30, 1e-3)

# the first cell
P.says(f"cost {usd(ref[0])} $ prices {lam:.0f} $/MWh and {rho:.0f} $/MW G1 makes {ref[1][0]:.0f} MW, holds {ref[2][0]:.0f} MW G2 makes {ref[1][1]:.0f} MW, holds {ref[2][1]:.0f} MW",
       f"one more MW of load: {lam:+.0f} $ one more MW of reserve: {rho:+.0f} $")

# the day, one linear program for each hour
assert datetime.date(2025, 1, 1) + datetime.timedelta(215) == datetime.date(2025, 8, 4)
year = load("island_2025")
wind = 400 * year["wind"][215 * 24:216 * 24]
load_, need = year["load"][215 * 24:216 * 24], 50 + 0.2 * wind
net = load_ - wind
hours = [(least(ISLAND, d, r), prices(ISLAND, d, r, step=0.001)) for d, r in zip(net, need)]
free = [(least(ISLAND, d, 0)[0], (least(ISLAND, d + 0.001, 0)[0] - least(ISLAND, d, 0)[0]) / 0.001) for d in net]
lams, rhos, before = np.array([h[1][0] for h in hours]), np.array([h[1][1] for h in hours]), np.array([f[1] for f in free])
rows = {}
for (_, x, y, _), (l, r) in hours:
    k = next(i for i in range(3) if 1e-6 < y[i] < ISLAND["Q"][i] - 1e-6)                         # holds some, not all: the last megawatt
    near(r, l - ISLAND["c"][k], 1e-5)
    rows.setdefault(round(r), set()).add(("Base", "Mid", "Peaker")[k])
assert all(len(v) == 1 for v in rows.values())
P.says(" ".join(f"{q:.0f} $/MW, {(rhos.round() == q).sum()} h: {next(iter(rows[q]))} gives up {q:.0f}" for q in sorted(rows)))
total, was = sum(h[0][0] for h in hours), sum(f[0] for f in free)
extra, ready = float((lams - before) @ load_), float(rhos @ need)                                  # the load pays the price on all it uses, the wind is paid too
P.says(f"cost of the day {total - was:+,.0f} $ payment for energy {extra:+,.0f} $ payment for reserve {ready:+,.0f} $")
lifted = [int(t) for t in np.flatnonzero(lams > before + 1)]
assert lifted == [9, 19, 20] and extra + ready > 4 * (total - was)
near(lams[lifted].min(), 100, 1e-5), near(before[lifted].max(), 40, 1e-5)
P.says("In hours 9, 19 and 20 the requirement alone makes Peaker run and raises the energy price from 40 to 100")
charts = [json.loads(x) for x in re.findall(r'class="cx-chart">(.*?)</script>', P.raw, re.S)]
for name, y in (("Reserve price", rhos), ("Energy price", lams), ("Energy price without reserve", before)):
    near(np.abs(np.array(charts[0]["series"][name]) - y).max(), 0, 1e-4)

# a price of 200 for missing reserve
for x, e, r in zip(charts[1]["x"], charts[1]["series"]["Energy price"], charts[1]["series"]["Reserve price"], strict=True):
    x += 1                                                                                      # each step of the chart begins 1 MW before its load
    l, q = prices(G, x, 40, step=0.5, short=200)
    near(l, e, 1e-5), near(q, r, 1e-5)
    if x in (159, 161, 181):
        P.says(f"{x} MW: energy {l:.0f}, reserve {q:.0f}")
near(least(G, 161, 40, short=200)[3], 1), near(least(G, 160, 40, short=200)[3], 0)
near(prices(G, 170, 40, short=200)[0], 220, 1e-6), near(prices(G, 190, 40, short=200)[0], 250, 1e-6)
near(least(G, 180, 40, short=200)[2][0], 0), near(least(G, 180, 40, short=200)[2][1], 20)       # at 180 MW the reserve of G1 is used up
P.says("From 160 to 180 MW of load, one more megawatt-hour comes out of G1's reserve and costs $20 + 200 = 220$ dollars", "Above 180 MW it comes out of G2's reserve and costs $50 + 200 = 250$ dollars")

# error analysis, ledger, summary
P.says("The additional $600 is recovered through the energy price", "At this price G1 is paid $20 \\cdot 30 = 600$ dollars", "$\\mu^{\\mathrm R} = 50 - 20 = 30$, the energy price minus", "It is zero while the requirement is below 20 MW")

# exercises
a, b = least(G, 90, 15), least(G, 90, 35)
(la, ra), (lb, rb) = prices(G, 90, 15), prices(G, 90, 35)
pay = 90 * la + 15 * ra, 90 * lb + 35 * rb
near(la, 20), near(ra, 0), near(rb, 30), near(b[1][0], 85), near(b[1][1], 5)
P.answers("p-low", [lb, b[0] - a[0], pay[1] - pay[0]])
P.says(f"G1 produces 90 MW for ${usd(a[0])}", f"$85 \\cdot 20 + 5 \\cdot 50 = {usd(b[0])}$ dollars, ${b[0] - a[0]:.0f} more", f"$90 \\cdot 50 + 35 \\cdot 30 = {usd(pay[1])}$ dollars, ${usd(pay[1] - pay[0])} more", f"The load pays ${usd(pay[0])}")
near((lb - 20) * b[1][0] + rb * b[2][0], 3000)                                                  # G1 receives most of the difference
assert 3000 > (pay[1] - pay[0]) / 2


def two_products(fast, both):
    """P1 P2 F1 F2 S1 S2: fast reserve in ten minutes, fast and slow together in thirty"""
    A = [[-1, -1, 0, 0, 0, 0], [0, 0, -1, -1, 0, 0], [0, 0, -1, -1, -1, -1], [1, 0, 1, 0, 1, 0], [0, 1, 0, 1, 0, 1], [0, 0, 1, 0, 1, 0], [0, 0, 0, 1, 0, 1]]
    return linprog([20, 50, 0, 0, 0, 0], A_ub=A, b_ub=[-130, -fast, -both, 100, 100, 80, 50], bounds=[(0, None)] * 2 + [(0, 50), (0, 20)] + [(0, None)] * 2, method="highs")


s = two_products(40, 65)
steps = [(two_products(*x).fun - s.fun, s.fun - two_products(*y).fun) for x, y in (((41, 65), (39, 65)), ((40, 66), (40, 64)))]
for x, y in steps:
    near(x, y, 1e-6)
P.answers("p-slow", [s.fun, steps[0][0] + steps[1][0], steps[1][0]])                            # a fast megawatt counts in both requirements
near(s.x[0], 80), near(s.x[1], 50), near(s.x[3], 20), near(s.x[2], 20)
P.says(f"$80 \\cdot 20 + 50 \\cdot 50 = {usd(s.fun)}$ dollars", "$20 + 25 = 45$ is below its limit of 50", "G2 produces 50 MW and has 30 MW of room left")

apart = linprog([20, 50, 0, 0], A_ub=[[-1, -1, 0, 0], [0, 0, -1, -1]], b_ub=[-150, -40], bounds=[(0, 100), (0, 100), (0, 50), (0, 20)], method="highs")
promised = [linprog([0, 0, sign, 0], A_ub=[[-1, -1, 0, 0], [0, 0, -1, -1], [20, 50, 0, 0]], b_ub=[-150, -40, apart.fun + 1e-9], bounds=[(0, 100), (0, 100), (0, 50), (0, 20)], method="highs") for sign in (1, -1)]
r1 = [x.x[2] for x in promised]
near(r1[0], 20), near(r1[1], 50)                                                                # the split is not unique: G1 holds anything from 20 MW on
arrives = max(min(40 - x, 20, 100 - 50) + min(x, 100 - 100) for x in np.linspace(20, 40, 21))
P.answers("p-twice", [apart.fun, 100 + r1[0], arrives])
P.says("G1 produces 100 MW and G2 50 MW, for $4,500, and the reserve price is zero", "120 MW from a plant of 100 MW", "G2 adds at most its 20 MW and G1 adds nothing")

after = [(least(ISLAND, d, r - 50), prices(ISLAND, d, r - 50, step=0.001)) for d, r in zip(net, need)]
saves, new = total - sum(x[0][0] for x in after), np.array([x[1][1] for x in after])
P.answers("p-battery", [saves, 50 * rhos.sum(), 50 * new.sum()])
assert 50 * new.sum() < saves < 50 * rhos.sum()
P.says(f"The battery saves ${usd(saves)}", f"promise ${usd(50 * rhos.sum())}", f"give ${usd(50 * new.sum())}", f"the reserve price is zero in {(new.round(3) == 0).sum()} hours with the battery and in {(rhos.round(3) == 0).sum()} without it")

for _ in range(200):                                                                             # offers that differ from the costs never earn more
    c, K, Q, l, q, b, r = *rng.uniform((5, 50, 10), (80, 200, 100)), *rng.uniform(0, 120, 2), *rng.uniform(0, 120, 2)
    pick = linprog([b - l, r - q], A_ub=[[1, 1]], b_ub=[K], bounds=[(0, None), (0, Q)], method="highs").x
    assert (l - c) * pick[0] + q * pick[1] <= own(c, K, Q, l, q) + 1e-6
lost = np.mean([max(0, x - 20) for x in (50, 10)])
P.answers("p-ask", [lost])
P.says(f"The average is ${lost:.0f}", f"The average price of {np.mean((50, 10)):.0f} minus the running cost gives only {np.mean((50, 10)) - 20:.0f}", "it counts a loss of $10")

# questions
P.says("G1 produces 80 MW, and G2 holds 20 MW ready, so 60 MW of load would be lost", "Only the 20 MW of G2 is left for reserve", "so G1 could produce at most 20 MW, and G2 cannot produce the other 130")
assert 150 - 20 == 130 > 100                                                          # G2 has a capacity of 100 MW
near(ref[1][0] - ref[2][1], 60)
assert ref[1][0] > 150 / 2 and min(20, 100 - plain[1][1]) == 20 and 100 - plain[1][0] < 1e-9
P.done()
