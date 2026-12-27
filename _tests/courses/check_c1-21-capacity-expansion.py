"""Numbers of session 21, from the statement of each problem. Two methods: the linear program with HiGHS, and the year cut into
horizontal slices of load, where each slice goes to the cheapest way to serve it. The slices also give the smallest and the
largest capacity of a plant over all optimal plans, so that the page prints only what is the same in every optimal solution."""
import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/21-capacity-expansion")
F, C = np.array([339e3, 159e3, 99e3]), np.array([10.0, 40.0, 100.0])          # Base, Mid, Peaker: $/MW-yr and $/MWh
V, T = 1e4, 8760
toy = 1000 - 0.05 * np.arange(1, T + 1)
year = load("island_2025")["load"]


def solve(D, top=V, f=F, c=C, extra=None, old=None):
    """the planning problem as the page states it: cost, capacities, unserved load, prices; old = existing MW of plant 0"""
    K, G, S = cp.Variable(len(f), nonneg=True), cp.Variable((len(f), len(D)), nonneg=True), cp.Variable(len(D), nonneg=True)
    Q = cp.Variable(len(D), nonneg=True) if old else 0
    balance = cp.sum(G, axis=0) + Q + S >= D
    rows = [balance] + [G[i] <= K[i] for i in range(len(f))] + ([Q <= old] if old else []) + (extra(K) if extra else [])
    q = cp.Problem(cp.Minimize(f @ K + cp.sum(c @ G) + top * cp.sum(S) + (c[0] * cp.sum(Q) if old else 0)), rows)
    q.solve(solver=cp.HIGHS)
    return q.value, K.value, S.value, balance.dual_value, rows


def margins(price, c=C):
    return np.maximum(price[None, :] - np.asarray(c)[:, None], 0).sum(axis=1)


def slices(D, top=V, f=F, c=C):
    """cost of the year; for each plant and for load that is not served the least and the most MW over all optimal plans"""
    level = np.concatenate([[0], np.unique(D)])                                # a slice between two levels runs a fixed number of hours
    width, runs = np.diff(level), np.array([(D >= x).sum() for x in level[1:]])
    each = np.append(f, 0)[:, None] + np.append(c, top)[:, None] * runs        # $ per MW of the slice, by plant; the last row: not served
    best, wins = each.min(axis=0), np.isclose(each, each.min(axis=0), rtol=0, atol=1e-6)
    alone = wins & (wins.sum(axis=0) == 1)
    return best @ width, alone @ width, wins @ width, (runs * width) @ alone[-1], (runs * width) @ wins[-1]


def price_range(D, top=V, f=F, c=C):
    """the lowest and the highest price of each hour that agree, by complementary slackness, with both extreme optimal plans:
    a plant that runs below its limit sets the price; where the load equals the capacity of plants 1..i the price lies between
    the costs of plants i and i + 1. An optimal price satisfies this with every optimal plan, so equal bounds prove it unique."""
    step, s = np.append(c, top), np.sort(D)[::-1]
    h = (f - np.append(f[1:], 0)) / (step[1:] - c)                             # breakeven hours
    whole = np.abs(h - np.round(h)) < 1e-9
    low = s[np.floor(h + 1e-9).astype(int)]                                    # K_1 + ... + K_i is the load of rank h + 1 ...
    high = np.where(whole, s[np.round(h).astype(int) - 1], low)                # ... or, if h is whole, anything up to that of rank h
    _, least, most, _, _ = slices(D, top, f, c)
    near(np.abs(np.diff(np.append(0, high)) + np.append(0, high - low)[:-1] - most[:-1]).max(), 0, 1e-6)     # the slices agree
    lo, hi = np.zeros(len(D)), np.full(len(D), top)
    for edge in (low, high):
        for i in range(len(step)):
            a, b = (edge[i - 1] if i else 0), (edge[i] if i < len(f) else np.inf)
            inside, at = (D > a + 1e-9) & (D < b - 1e-9), np.abs(D - b) <= 1e-9
            lo[inside | at] = np.maximum(lo[inside | at], step[i])
            hi[inside] = np.minimum(hi[inside], step[i])
            if i < len(f):
                hi[at] = np.minimum(hi[at], step[i + 1])
    assert np.all(lo <= hi + 1e-9)
    return lo, hi


# ---------------------------------------------------------------- the toy year
cost, K, S, price, _ = solve(toy)
near(slices(toy)[0], cost, 1)
hours = {p: int(np.isclose(price, p).sum()) for p in (10000, 100, 40, 10)}
lo, hi = price_range(toy)
near(np.abs(lo - hi).max(), 0)                                                 # every price of the toy year is unique
near(np.abs(np.sort(lo) - np.sort(price)).max(), 0, 1e-6)
m = margins(price)
for i in range(3):
    near(m[i], F[i], 1e-3)
P.says(f"gives $n = {hours[10000]}$ hours", f"gives {hours[100]} hours at a price of 100", f"gives {hours[40]:,} hours at a price of 40", f"The price is 10 in the other {hours[10]:,} hours")
P.says(r"$9{,}900\,n = 99{,}000$", r"$10 \cdot 9{,}960 + 60\,n = 159{,}000$", r"$10 \cdot 9{,}990 + 990 \cdot 90 + 30\,n = 339{,}000$")
near(9900 * hours[10000], F[2]); near(10 * 9960 + 60 * hours[100], F[1]); near(10 * 9990 + 990 * 90 + 30 * hours[40], F[0])
_, least, most, u0, u1 = slices(toy)
for i, mw in enumerate((700, 250, 49.5)):                                      # the page's plan is one of the optimal plans, all within 0.1 MW
    assert least[i] - 1e-6 <= mw <= most[i] + 1e-6
    near(most[i] - least[i], (0.05, 0.1, 0.1)[i], 1e-6)
near(np.abs((slices(year)[2] - slices(year)[1])[:3] - [0, 1, 1]).max(), 0, 1e-6)
P.says("the least-cost capacity of Base is unique only up to 0.05 MW, and those of Mid and Peaker up to 0.1 MW", "one slice of 1 MW can change between Mid and Peaker")
up = 1000 - 0.05 * np.array([10, 1000, 6000])
P.says(f"The load exceeds {up[0]:.1f} MW in 10 hours, {up[1]:.0f} MW in 1,000 hours and {up[2]:.0f} MW in 6,000 hours", f"The plan is {up[2]:.0f} MW of Base, {up[1]-up[2]:.0f} MW of Mid and {up[0]-up[1]:.1f} MW of Peaker")
near(price @ toy, cost, 1)                                                     # strong duality: the load pays the cost of the year
P.says(f"The average price and the average cost are both {price @ toy / toy.sum():.2f} dollars per megawatt-hour")
near(toy[-1], 562); P.says("It falls from 1,000 to 562 MW")
P.says("There are 35,043 variables and 35,040 constraints"); near(3 + 3 * T + T, 35043); near(T + 3 * T, 35040)
P.says("10 hours at $10,000/MWh", "990 hours at $100/MWh", "5,000 hours at $40/MWh", "2,760 hours at $10/MWh")

# the conditions of the proposition: whole and falling breakeven hours, and its prices are feasible and optimal for the dual
h = np.append((F[:2] - F[1:]) / (C[1:] - C[:2]), F[2] / (V - C[2]))
near(np.abs(h - [6000, 1000, 10]).max(), 0, 1e-9)
staircase = np.select([np.arange(T) < h[2], np.arange(T) < h[1], np.arange(T) < h[0]], [V, C[2], C[1]], C[0])
for D in (toy, year):
    near(np.abs(margins(staircase) - F).max(), 0, 1e-6)
    near(staircase @ np.sort(D)[::-1], slices(D)[0], 1)

# ---------------------------------------------------------------- the lab without JavaScript
def collected(n, top=V):
    return np.maximum(np.minimum(staircase, top)[None, :n] - C[:, None], 0).sum(axis=1)


for n, last in ((10, 10000), (1000, 100), (6000, 40), (8760, 10)):
    near(staircase[n - 1], last)
    P.says(f"<tr><td>{n:,}</td><td>${last:,}/MWh</td>" + "".join(f"<td>${x:,.0f}</td>" for x in collected(n)) + "</tr>")
P.says("<tr><td>8,760, price capped at $1,000/MWh</td><td>$10/MWh</td>" + "".join(f"<td>${x:,.0f}</td>" for x in collected(T, 1000)) + "</tr>")
share = collected(10) / F
P.says(f"Ten such hours pay all of Peaker's fixed cost, {100*share[1]:.0f}% of Mid's and {100*share[0]:.0f}% of Base's"); near(share[2], 1)

# ---------------------------------------------------------------- the cap of 1,000
kept = margins(np.minimum(price, 1000))
P.says(f"Every plant loses $10 \\cdot 9{{,}}000 = {10*9000:,}$", f"Base keeps {kept[0]:,.0f}, Mid {kept[1]:,.0f} and Peaker {kept[2]:,.0f}")
near(np.abs(F - kept - np.maximum(price - 1000, 0).sum()).max(), 0, 1e-3)
n = F[2] / 900
P.says(f"$99{{,}}000 / 900 = {n:.0f}$ hours", f"The load exceeds {1000-0.05*n:.1f} MW in {n:.0f} hours, so {1000-0.05*n-950:.1f} MW of Peaker remain")
near(110 * 960 + 890 * 60, F[1]); near(110 * 990 + 890 * 90 + 5000 * 30, F[0])
P.says(r"$110 \cdot 960 + 890 \cdot 60 = 159{,}000$", r"$110 \cdot 990 + 890 \cdot 90 + 5{,}000 \cdot 30 = 339{,}000$")
out = lambda n: 0.05 * n * n / 2                                               # MWh above the load that is exceeded in n hours
extra = (out(110) - out(10)) * (V - C[2]) - 5 * F[2]                           # more load lost, less Peaker energy, 5 MW less of Peaker
P.says(f"Unserved energy rises from {out(10):.1f} to {out(110):.1f} MWh a year", f"the total cost rises by \\${extra/1e6:.3f} million a year")
c2, K2, S2, p2, _ = solve(toy, top=1000)                                       # the hourly model agrees to within its step of 0.05 MW:
near((c2 + 9000 * S2.sum() - cost) / 1e6, extra / 1e6, 0.0251)                 # investors are indifferent about it, and it is worth $0.05 million
near(np.abs(margins(p2) - F).max(), 0, 1e-2)
near(K2[:2].sum(), 950, 0.051); near(K2[2], 44.5, 0.11)

# the table of conditions: 750 MW of Base already exists; Peaker comes in one size
c3, K3, _, p3, _ = solve(toy, old=750)
near(K3[0], 0, 1e-6)
near(margins(p3)[0] / 1e3, 309, 0.05); near(np.abs(margins(p3)[1:] - F[1:]).max(), 0, 1e-2)
c4, K4, S4, p4, _ = solve(toy, extra=lambda K: [K[2] == 80])
c5, *_ = solve(toy, extra=lambda K: [K[2] == 0])
assert cost < c4 < c5                                                          # one unit is worth building, and still it is not the optimum
hs = (F[1] - 1600 * 60) / 9960                                                 # Mid breaks even: hs hours at 10,000 and 80/0.05 more hours at 100
near(margins(p4)[2], hs * 9900, 30); near(np.abs(margins(p4)[:2] - F[:2]).max(), 0, 1e-2)
assert 6 < hs < 7
P.says("| Nothing | 339 | 159 | 99 |", f"| The price is capped at $1,000 | {kept[0]/1e3:.0f} | {kept[1]/1e3:.0f} | {kept[2]/1e3:.0f} |",
       f"| 750 MW of Base already exists | {margins(p3)[0]/1e3:.0f} | 159 | 99 |", f"| Peaker comes only as a unit of 80 MW | 339 | 159 | {margins(p4)[2]/1e3:.1f} |")
near(np.isclose(p3, 10).sum() - hours[10], 1000, 1); P.says("The existing plants keep the price at 10 for 1,000 more hours", "between 6 and 7 hours")

# ---------------------------------------------------------------- the island's year
cost, K, S, price, _ = solve(year)
total, least, most, u0, u1 = slices(year)
near(total, cost, 1); near(least[0], most[0]); near(least[0], 566)
near(u0, u1); near(u0, 41); near(least[1], 194); near(most[1], 195); near(least[2], 228); near(most[2], 229)
near((year >= 761).sum(), 1000); near((year >= 760).sum(), 1007)               # one megawatt is needed in exactly 1,000 hours
near(K[1] + K[2], 423, 1e-6); near(year.max() - most[-1] - least[0], 423)      # the sum of the two is the same in every plan
P.says("Base 566 MW, Mid and Peaker together 423 MW, 41 MWh not served", f"average price ${cost/year.sum():.2f}/MWh, average cost ${cost/year.sum():.2f}/MWh")
near(price @ year, cost, 1)
near(np.abs(margins(price) - F).max(), 0, 1e-2)
P.says("One megawatt of this load is needed in exactly 1,000 hours", "On the island one slice of 1 MW can change between Mid and Peaker")
# prices: unique in all hours but those with a load of 566 or 989 MW, whose sums follow from the zero profit of Base and Peaker
lo, hi = price_range(year)
free = hi - lo > 1e-9
assert set(np.unique(year[free])) == {566.0, 989.0} and free.sum() == 43
assert np.all(price >= lo - 1e-6) and np.all(price <= hi + 1e-6)
fair = price.copy()
for level in np.unique(year):
    fair[year == level] = price[year == level].mean()
near(fair[year == 989][0], 100 + (F[2] - 9900 * (year > 989).sum()) / 4, 1e-6); near((year > 989).sum(), 8)
near(np.abs(margins(fair) - F).max(), 0, 1e-2); near(fair @ year, cost, 1)
days = np.datetime64("2025-01-01") + np.unique(np.nonzero(fair > 101)[0] // 24)
P.says("['" + "' '".join(str(d) for d in days) + "']"); near(len(days), 5); assert str(days[0]) == "2025-07-28" and str(days[-1]) == "2025-08-18"
P.says("Peaker collects all of it on five days in July and August", "On 27 July its owner has still collected nothing")

# a lower price and a longer shortage: hours, energy, average price and true cost for each cap
rows = []
for top in (10000, 5000, 2000, 500):
    q, least, most, u0, u1 = slices(year, top=top)
    near(u0, u1)
    capacity = year.max() - most[-1]
    rows.append(((year > capacity + 1e-9).sum(), u0, q / year.sum(), (q + (V - top) * u0) / 1e6))
    P.says(f"{top:7,} {rows[-1][0]:9} {u0:10,.0f} {rows[-1][2]:8.2f} {rows[-1][3]:11.1f}")
P.says(f"the average price is {100*(1-rows[-1][2]/rows[0][2]):.0f}% lower and the total cost {100*(rows[-1][3]/rows[0][3]-1):.0f}% higher", "more than 10,000 MWh go unserved")
assert rows[-1][1] > 1e4

# ---------------------------------------------------------------- the error analysis
P.says(r"$10 \cdot (10{,}000 - 100) = 99{,}000$", r"$10 \cdot 9{,}960 + 990 \cdot 60 = 159{,}000$", r"$10 \cdot 900 = 9{,}000$ and is 90,000 dollars", f"Mid earns {kept[1]:,.0f} of 159,000 and Base {kept[0]:,.0f} of 339,000", "in the other 8,750 hours")
near(T - 10, 8750); near(10 * (V - 1000), 90000)

# ---------------------------------------------------------------- exercises
f2, k2 = np.array([199800.0, 99300.0]), np.array([20.0, 70.0])
n1, n2 = f2[1] / (V - 70), (f2[0] - f2[1]) / 50                                # breakeven hours: with lost load, and between the plants
left = np.minimum(np.select([np.arange(T) < n1, np.arange(T) < n2], [V, 70.0], 20.0), 500)
q = margins(left, k2)
P.answers("p-two", [n2 - n1, q[0], f2[1] / 430])
P.says(f"The price is 20 in the other {T-n2:,.0f} hours", f"= {q[0]:,.0f}$ dollars per megawatt and plant B $10 \\cdot 430 = {q[1]:,.0f}$", f"Both are $10 \\cdot 9{{,}}500 = {10*9500:,}$ dollars short", f"gives {f2[1]/430:.1f} hours of shortage, {f2[1]/430/n1:.0f} times as many")
near(n1, 10); near(f2[0] - q[0], 95000); near(f2[1] - q[1], 95000)
c6, K6, _, p6, _ = solve(toy, f=f2, c=k2)                                      # the hours are those of the least-cost system for the toy load
near(np.isclose(p6, 70).sum(), 2000); near(np.isclose(p6, V).sum(), 10); assert K6.min() > 1

_, K7, _, p7, _ = solve(toy, old=600)
P.answers("p-existing", [margins(p3)[0] / 1e3, margins(p7)[0] / 1e3])
near(K7[0], 100, 0.051)
P.says("in the 3,760 hours in which the load is below 750 MW, and 40 in 4,000 hours instead of 5,000", r"$10 \cdot 9{,}990 + 990 \cdot 90 + 4{,}000 \cdot 30 = 309{,}000$", "the island adds 100 MW of new Base")
near(T - (1000 - 750) / 0.05, 3760); near(10 * 9990 + 990 * 90 + 4000 * 30, 309000)

b1, b2, b3 = 180000 / 30000, 60000 / 60000, 99000 / (1e7 - 1e5)                # breakeven hours with the fixed costs as entered
P.answers("p-units", [b1])
gw = solve(toy / 1000, top=1e7, c=C * 1000)
near(b2, 1); near(b3, 0.01)
near(gw[1][0], 0.9997, 6e-5); assert abs(gw[1][1] * 1000 - 0.25) < 0.06 and gw[1][2] * 1000 <= 0.051
near(np.abs(margins(gw[3], C * 1000) - F).max(), 0, 1e-2)                      # and yet every plant breaks even
P.says("0.9997 GW of Base, 0.25 MW of Mid and less than 0.05 MW of Peaker", f"= {b1:.0f}$ hours between Base and Mid, {b2:.0f} hour between Mid and Peaker, and {b3:.2f} hours")

y24, one_more = load("island_2024")["load"], lambda D: np.select([D < 566, D < 760, D < 989], [10.0, 40.0, 100.0], V)
m24, m25 = margins(one_more(y24)), margins(one_more(year))
P.answers("p-weather", [m24[2] / 1e3, m24[0] / 1e3])
P.says(f"In 2024 there are only {(y24 >= 989).sum()} hours of the first kind", f"One megawatt earns {m24[0]:,.0f} dollars as Base, {m24[1]:,.0f} as Mid and {m24[2]:,.0f} as Peaker",
       f"Peaker fails to recover half of its fixed cost, Mid {100*(1-m24[1]/F[1]):.0f}% and Base {100*(1-m24[0]/F[0]):.0f}%", f"the same rule gives Peaker {m25[2]:,.0f} dollars", "In four hours of that year the load equals the total capacity")
near(m24[2] / F[2], 0.5); near((year == 989).sum(), 4)

c8, K8, _, p8, rows8 = solve(toy, extra=lambda K: [K[0] <= 500])
nu = float(rows8[-1].dual_value)
P.answers("p-limit", [nu])
near(margins(p8)[0], F[0] + nu, 1e-2); near(np.abs(margins(p8)[1:] - F[1:]).max(), 0, 1e-2); near(np.isclose(p8, 40).sum(), 7760)
P.says(f"= {margins(p8)[0]:,.0f}$ dollars, so $\\nu = {nu:,.0f}$ dollars", "The price is 40 in the other 7,760 hours", f"one megawatt of Base earns ${margins(p8)[0]:,.0f} against a fixed cost of $339,000")
near(solve(toy, extra=lambda K: [K[0] <= 501])[0] - c8, -nu, 60)               # what one more megawatt of the permit saves

# ---------------------------------------------------------------- the ledger and the opening table
P.says("here 339,000, 159,000 and 99,000", "| Base | $339,000 | $10/MWh |", "| Mid | $159,000 | $40/MWh |", "| Peaker | $99,000 | $100/MWh |")
P.done()
