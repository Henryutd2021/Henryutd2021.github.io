"""Numbers of session 14: each is computed here from the statement of the problem, then looked for on the page.
Two methods for every market: the hand rule (sort, match, lowest price that clears) and the welfare linear program with the range of its multiplier."""
import json
import re

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/14-markets")
BIDS = [(10_000, 500), (60, 150), (30, 100)]                                # $/MWh, MW
BASE, MID, PEAK = ("Base", 10, 400, 10), ("Mid", 40, 300, 40), ("Peaker", 100, 200, 100)      # name, offer, MW, cost
usd = lambda v: f"{v:,.2f}".replace(".00", "")


def by_hand(offers, bids=BIDS):
    supply = lambda l: sum(q for _, b, q, _ in offers if b <= l)
    price = next(l for l in sorted({0, *(o[1] for o in offers), *(v for v, _ in bids)}) if supply(l) >= sum(d for v, d in bids if v > l))
    total = min(supply(price), sum(d for v, d in bids if v >= price))
    sold, left = {}, total
    for name, b, q, c in sorted(offers, key=lambda o: (o[1], o[3])):       # equal offers: Base, Mid, Peaker, the order of their costs
        sold[name] = min(q, left) if b <= price else 0
        left -= sold[name]
    return price, total, sold


def market(offers, bids=BIDS, unique=False):
    """price, MW, sold, load pays, production cost, producer surplus, consumer surplus, paid as bid; both methods must agree"""
    price, total, sold = by_hand(offers, bids)
    b, q, v, d = (np.array(x, float) for x in ([o[1] for o in offers], [o[2] for o in offers], [x[0] for x in bids], [x[1] for x in bids]))
    p, w = cp.Variable(len(b), nonneg=True), cp.Variable(len(v), nonneg=True)
    lp = cp.Problem(cp.Maximize(v @ w - b @ p), [cp.sum(p) >= cp.sum(w), p <= q, w <= d])
    lp.solve(solver=cp.HIGHS)
    ends = []
    for goal in (cp.Minimize, cp.Maximize):                                  # the clearing prices are the optimal multipliers
        lam, mu, nu = cp.Variable(nonneg=True), cp.Variable(len(b), nonneg=True), cp.Variable(len(v), nonneg=True)
        cp.Problem(goal(lam), [mu >= lam - b, nu >= v - lam, q @ mu + d @ nu <= lp.value + 1e-7]).solve(solver=cp.HIGHS)
        ends.append(float(lam.value))
    near(ends[0], price, 1e-4)
    if unique:
        near(ends[1], price, 1e-4)
    rest, value = total, 0
    for x, y in sorted(bids, reverse=True):
        value += x * min(y, rest)
        rest -= min(y, rest)
    asked, cost = sum(sold[o[0]] * o[1] for o in offers), sum(sold[o[0]] * o[3] for o in offers)
    near(lp.value, value - asked, 1e-3)
    return dict(price=price, total=total, sold=sold, pays=price * total, cost=cost, ps=price * total - cost, cs=value - price * total, asbid=asked, value=value, welfare=value - cost)


# the units of the board and those of the data file: the same plants, other sizes
fleet = load("island_units")["pmax"]
np.testing.assert_allclose([sum(fleet[:2]), sum(fleet[2:6]), sum(fleet[6:])], [8 * 50, 6 * 50, 4 * 50])
assert len(fleet) == 10 and len(set(fleet)) > 1
P.says("split into units of 50 MW", "The ten units of [session 13](13-quadratic-programs.html#cell-island) have different sizes")

# the board and the example, every owner at cost
P.says("| Base, 8 units | 400 | 10 |", "| Mid, 6 units | 300 | 40 |", "| Peaker, 4 units | 200 | 100 |", "| 500 | 10,000 |", "| 150 | 60 |", "| 100 | 30 |")
ref = market([BASE, MID, PEAK], unique=True)
near(ref["total"], 650), near(ref["sold"]["Mid"], 250), near(ref["price"], 40)
P.says(f"In total, {ref['total']} MW are accepted", f"{ref['sold']['Mid']} of 300 MW, so $\\lambda = {ref['price']}$ dollars per megawatt-hour",
       f"$650 \\cdot 40 = {ref['pays']:,}$ dollars. Production costs ${{400 \\cdot 10}} + {{250 \\cdot 40}} = {ref['cost']:,}$ dollars",
       f"keep the difference of ${ref['ps']:,}, the **producer surplus**: ${(ref['price'] - 10) * 50:,} for each unit of Base",
       f"= {ref['value']:,}$ dollars and keep ${ref['cs']:,}, the **consumer surplus**", f"${ref['ps']:,} + {ref['cs']:,} = {ref['welfare']:,}$ dollars")
P.says("cost of Base, $4,000", "cost of Mid, $10,000", "producer surplus, $12,000", f"up to {ref['total']} MW, ${ref['pays']:,}.")
near(400 * 10, 4000), near(250 * 40, 10000), near(ref["ps"], 12000)
P.says(f"production cost ${ref['cost']:,}, the least possible for {ref['total']} MW")          # the board after the discussion; its second number stands below


# eight units of Base with separate owners
def fleet(asks):
    return [(f"B{k}", b, 50, 10) for k, b in enumerate(asks, 1)] + [MID, PEAK]


low, old, new = market(fleet([45] + [10] * 7)), market(fleet([10] * 8)), market(fleet([39.99] * 8))
P.says(f"<td>all at 10, their cost</td><td>${ref['pays']:,}</td><td>${ref['cost']:,}</td>", f"<td>seven at 10, one at 45</td><td>${low['pays']:,}</td><td>${low['cost']:,}</td>",
       f"<td>all at 10, their cost</td><td>${old['asbid']:,}</td><td>${old['cost']:,}</td>", f"<td>all at 39.99</td><td>${new['asbid']:,.0f}</td><td>${new['cost']:,}</td>")
near(new["asbid"], 25996), near(old["pays"], 26000), near(low["sold"]["Mid"], 300), near(low["total"], 650)
P.says(f"One offer of 45 breaks this order: a unit of Mid runs in place of a unit of Base, and production costs ${low['cost']:,}")
P.says(f"${{400 \\cdot 39.99}} + {{250 \\cdot 40}} = {new['asbid']:,.0f}$ dollars", f"offers of 39.99 it pays ${new['asbid']:,.0f} instead of ${ref['pays']:,}", f"The answer of ${old['asbid']:,} assumes")
profit = {}
for b in (0, 10, 25, 39, 39.99, 45):                                         # one unit, the others at cost
    m = market(fleet([b] + [10] * 7))
    near(m["price"], 40)
    profit[b] = ((m["price"] - 10) * m["sold"]["B1"], (b - 10) * m["sold"]["B1"])
assert {round(profit[b][0], 6) for b in (0, 10, 25, 39, 39.99)} == {1500} and profit[45] == (0, 0)
P.says(f"$(40 - 10) \\cdot 50 = {profit[10][0]:,}$ dollars", f"{profit[10][1]} at 10, {profit[25][1]} at 25, and {usd(profit[39.99][1])} at 39.99. An offer of 0 loses ${-profit[0][1]}",
       f"${{50 \\cdot (40 - 10) = {low['cost'] - ref['cost']:,}}}$ dollars more", "for offers of 10, 25 and 39: it is the same for all three", f"earns ${profit[25][0]:,} with any offer below 40")
P.says(f"the load would pay ${old['asbid']:,} and not ${ref['pays']:,}")
cents = np.arange(1, 13_001) / 100
paid = [(b - 10) * by_hand(fleet([b] + [10] * 7))[2]["B1"] for b in cents]                  # pay-as-bid, every offer in whole cents: 40 itself is accepted
assert cents[int(np.argmax(paid))] == 40
near(max(paid), 1500)
P.says("the best offer is 40, or just under it", "Under pay-as-bid it is 40, the highest offer that is accepted, or just under it")
units = [(f"u{i}", c, 50, c) for i, c in enumerate([10] * 8 + [40] * 6 + [100] * 4)]          # no single unit moves the price
for i, (name, _, q, c) in enumerate(units):
    rest = units[:i] + units[i + 1:]
    assert all(by_hand(rest + [(name, b, q, c)])[0] == 40 for b in [*np.arange(0, 130, 2.5), 39.99, 40.01, 5000])
    clears = [b for b in np.arange(0, 130, 0.5) if sum(o[2] for o in rest if o[1] <= b) >= sum(d for v, d in BIDS if v > b)
              and sum(o[2] for o in rest if o[1] < b) <= sum(d for v, d in BIDS if v >= b)]
    near(min(clears), 40), near(max(clears), 60 if c < 100 else 40)          # the clearing prices without this unit
    if c < 100:
        near(sum(o[2] for o in rest if o[1] <= 40), 650)
        assert sum(o[2] for o in rest if o[1] < 40) <= 400                   # nor can it lower the price: 400 + 50 is less than 650
P.says("The others offer at most 400 MW below 40, but at 40 they offer all of the 650 MW that buyers want, so 40 still clears the market. Without a unit of Base or Mid, prices up to 60 clear it too")

# one owner of all 400 MW
own = {}
for b, q in ((10, 400), (39, 400), (59.99, 400), (99.99, 400), (10, 300), (100.5, 400)):
    m = own[b, q] = market([("own", b, q, 10), MID, PEAK])
    m["profit"] = (m["price"] - 10) * m["sold"]["own"]
for b, q in ((10, 400), (59.99, 400), (99.99, 400), (10, 300)):
    m = own[b, q]
    P.says(f"<td>{q} MW at {b}</td><td>${m['price']}/MWh</td><td>{m['sold']['own']} MW</td><td>${usd(m['profit'])}</td><td>${usd(m['pays'])}</td>")
others = lambda l: sum(q for _, b, q, _ in (MID, PEAK) if b <= l)
wanted = lambda l: sum(d for v, d in BIDS if v > l)
for l, want in ((39, 650), (50, 350), (80, 200), (101, 0)):                  # residual demand between the steps
    near(wanted(l) - others(l), want)
P.says("650 MW just below 40, $650 - 300 = 350$ MW between 40 and 60, $500 - 300 = 200$ MW between 60 and 100, and nothing above 100")
a, b, c = own[39, 400], own[59.99, 400], own[99.99, 400]
near(own[100.5, 400]["profit"], 0)
P.says(f"$30 \\cdot 400 = {a['profit']:,}$ dollars", f"$49.99 \\cdot 350 = {usd(b['profit'])}$", f"$89.99 \\cdot 200 = {usd(c['profit'])}$", f"$500 \\cdot 99.99 = {usd(c['pays'])}$ dollars, for {c['total']} MW instead of {ref['total']}",
       f"falls from ${ref['welfare']:,} to ${c['welfare']:,}", f"$650 - 350 = {wanted(39) - 350}$ MW just below 40", f"the profit is ${own[10, 300]['profit']:,}")
near(wanted(50) - 350 - others(50), 0), near(c["sold"]["own"], 200), near(c["sold"]["Mid"], 300), near(own[10, 300]["price"], 60)
gain = [(l - 10) * s["own"] for l, _, s in (by_hand([("own", x, 400, 10), MID, PEAK]) for x in cents)]
assert cents[int(np.argmax(gain))] == 100                                    # a tie with the Peaker: Base comes first in the list
near(max(gain), 18000), near(max(g for g, x in zip(gain, cents) if x < 100), 17998)
P.says("It is 100, or just under it. At 99.99 the load pays")

# the cells: the table of the last one and the three curves of the chart, both by the hand rule
rows, rest = [(name, ref["price"] - b, q, ref["sold"][name]) for name, b, q, _ in (BASE, MID, PEAK)], ref["total"]
for name, (v, d) in zip(("Firm load", "Flexible 1", "Flexible 2"), BIDS):
    rows.append((name, v - ref["price"], d, min(d, rest)))
    rest -= min(d, rest)
for name, margin, limit, q in rows:
    best = max(margin * x for x in range(limit + 1))                         # every quantity in whole megawatts
    near(margin * q, best)
    P.says(f"{name} {q} {margin * q / 1000:,.0f} {best / 1000:,.0f}")
P.says(f"clearing price {ref['price']} $/MWh, the cost of one more MW of load the load pays {ref['pays']:,} $ production costs {ref['cost']:,} $ producer surplus {ref['ps']:,} $ consumer surplus {ref['cs']:,} $")
near(market([BASE, MID, PEAK], [(10_000, 501), *BIDS[1:]])["cost"] - ref["cost"], ref["price"])      # one more megawatt of firm load
curves = json.loads(re.search(r'class="cx-chart">(.*?)</script>', P.raw, re.S)[1])
assert sorted(curves["series"]) == ["1 of 8 units", "4 of 8 units", "8 of 8 units"]
for name, y in curves["series"].items():
    n = int(name[0])
    for x, v in zip(curves["x"], y, strict=True):
        l, _, sold = by_hand([("own", x, 50 * n, 10), ("rest", 10, 400 - 50 * n, 10), MID, PEAK])
        near(v, (l - 10) * sold["own"] / 1000)

# exercises
m = market([("A", 15, 100, 15), ("B", 25, 80, 25), ("C", 45, 60, 45), ("D", 70, 50, 70)], [(100, 120), (35, 90), (20, 60)], unique=True)
P.answers("p-clear", [m["price"], m["total"], m["ps"], m["cs"]])
P.says(f"$180 \\cdot 35 = {m['pays']:,}$ dollars", f"${{100 \\cdot 15}} + {{80 \\cdot 25}} = {m['cost']:,}$, so the producer surplus is ${m['ps']:,}", f"= {m['cs']:,}$ dollars, all of it on the first bid")
firm = {}
for price in (25, 32, 13):                                                   # C(P) = 18 P + 0.025 P^2 up to 160 MW, by a solver
    x = cp.Variable()
    top, bottom = x <= 160, x >= 0
    s = cp.Problem(cp.Maximize(price * x - 18 * x - 0.025 * cp.square(x)), [top, bottom])
    s.solve(solver=cp.CLARABEL, tol_gap_abs=1e-11, tol_gap_rel=1e-11, tol_feas=1e-11)
    firm[price] = float(x.value), float(top.dual_value), float(bottom.dual_value), s.value
P.answers("p-firm", [firm[25][0], firm[32][1], firm[32][3], firm[13][2]])
near(firm[25][1], 0, 1e-5), near(firm[25][2], 0, 1e-5), near(firm[25][3], 490, 1e-4), near(firm[32][0], 160, 1e-4), near(firm[13][0], 0, 1e-4), near((32 - 18) / 0.05, 280)
P.says("$3{,}500 - 3{,}010 = 490$ dollars per hour", "gives 280 MW", "$5{,}120 - 3{,}520 = 1{,}600$")
near(18 * 160 + 0.025 * 160**2, 3520), near(18 * 140 + 0.025 * 140**2, 3010)
near((32 * 161 - 18 * 161 - 0.025 * 161**2) - 1600, 6, 0.05)                 # one more megawatt of capacity
peak = [(10_000, 800)]
s, t = market([BASE, MID, PEAK], peak, unique=True), market([("Base", 99.99, 400, 10), ("Mid", 99.99, 300, 40), PEAK], peak)
near(s["price"], 100), near(s["sold"]["Peaker"], 100)
P.answers("p-savings", [t["asbid"], s["pays"] - t["asbid"]])
P.says(f"would have paid ${s['asbid']:,} instead of ${s['pays']:,}. The rule would have saved ${s['pays'] - s['asbid']:,}", f"${{700 \\cdot 99.99}} + {{100 \\cdot 100}} = {t['asbid']:,.0f}$ dollars, $7 less")
offers = np.arange(1.99, 106, 2)
best = {}
for n in range(1, 9):                                                        # n units of Base in one hand
    y = []
    for x in offers:
        l, _, sold = by_hand([("own", x, 50 * n, 10), ("rest", 10, 400 - 50 * n, 10), MID, PEAK])
        y.append((l - 10) * sold["own"])
    best[n] = max(y), offers[int(np.argmax(np.round(y, 6)))]
first = min(n for n in best if best[n][1] > 40)
P.answers("p-size", [first, best[3][0]])
near(market([("own", 59.99, 150, 10), ("rest", 10, 250, 10), MID, PEAK])["sold"]["own"], 100)
assert [round(best[n][1], 2) for n in range(first, 9)] == [59.99] * 5 + [99.99]
P.says(f"earn ${best[1][0]:,.0f} and ${best[2][0]:,.0f}", "From three to seven units the best offer is 59.99, and for eight it is 99.99", "150 of 900 MW, one sixth")
for n in range(1, 8):
    near(wanted(50) - others(50) - (400 - 50 * n), 50 * n - 50)
    assert (2500 * n - 2500 > 1500 * n) == (n >= 3)
near(150 / 900, 1 / 6)
levels = np.linspace(0, 200, 201)                                            # 1,000 + 20 P when running, 200 MW: no price makes 100 MW best
for price in np.arange(0, 400, 0.5):
    y = np.where(levels > 0, (price - 20) * levels - 1000, 0)
    assert y[100] < y.max()

# the questions
as_bid = (99.99 - 10) * own[99.99, 400]["sold"]["own"]
near(as_bid, own[99.99, 400]["profit"], 1e-6)
P.says(f"earns ${usd(as_bid)} under both", "sells 200 MW under both", "each megawatt of Base earns $30 above its running cost")
night = market([BASE, ("M1", 5, 50, 40), ("Mid", 40, 250, 40), PEAK], [(10_000, 300)], unique=True)
near(night["price"], 10), near(night["sold"]["M1"], 50)
P.says(f"$(40 - 10) \\cdot 50 = {(40 - night['price']) * night['sold']['M1']:,}$ dollars")

# the theorem, on random markets with quadratic costs: at the multiplier of the balance, every output is its firm's best answer
rng = np.random.default_rng(14)
for _ in range(20):
    n = int(rng.integers(2, 7))
    a, q, cap = rng.uniform(5, 60, n), rng.uniform(0.005, 0.2, n), rng.uniform(50, 400, n)
    x, load = cp.Variable(n), 0.8 * cap.sum() * rng.uniform(0.2, 1)
    balance = cp.sum(x) >= load
    cp.Problem(cp.Minimize(a @ x + q @ cp.square(x)), [balance, x >= 0, x <= cap]).solve(solver=cp.CLARABEL, tol_gap_abs=1e-10, tol_gap_rel=1e-10, tol_feas=1e-10)
    lam = float(balance.dual_value)
    answer = np.clip((lam - a) / (2 * q), 0, cap)                            # the best output of each firm at this price
    near(np.abs(answer - x.value).max(), 0, 0.02), near(answer.sum(), load, 0.05)
P.done()
