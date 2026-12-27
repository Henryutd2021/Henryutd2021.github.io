"""Numbers of session 22, from the statement of each problem. Toy system: a linear program, and values as slopes of its least cost on
both sides of a capacity. Island without a store: ranks of the residual load, with the lowest and the highest value that equal hours
allow. Plans with a store: the planning problem as sparse matrices for HiGHS, with the least and the most of a capacity or of the
unserved energy over all optimal solutions, so that the page prints only what every optimal solution has in common."""
import re

import cvxpy as cp
import highspy
import numpy as np
import scipy.sparse as sp
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/22-wind-solar-storage")
T, V = 8760, 1e4
F, C = np.array([339, 159, 99, 138, 71, 124.0]), np.array([10.0, 40, 100, 0, 0])      # k$/MW-yr with the battery; $/MWh
isl = load("island_2025")
D, W, Z = isl["load"], isl["wind"], isl["solar"]


# ---------------------------------------------------------------- the toy system: kinds of hours, two plants, one source, one store
def toy(K, hours=(2000, 6760), out=(0.8, 0.0), store=0, eta=0.85):
    """least running cost and prices with K MW of the source; the store charges at most `store` MW in the first kind of hours"""
    h, n = np.array(hours, float), len(hours)
    p, used, ch, back = cp.Variable((2, n), nonneg=True), cp.Variable(n, nonneg=True), cp.Variable(nonneg=True), cp.Variable(nonneg=True)
    first, last = np.eye(n)[0], np.eye(n)[-1]
    balance = p[0] + p[1] + used + back * last - ch * first >= 1000
    q = cp.Problem(cp.Minimize(h @ (10 * p[0] + 40 * p[1])), [balance, p[0] <= 700, p[1] <= 400, used <= np.array(out) * K, ch <= store, eta * h[0] * ch == h[-1] * back])
    q.solve(solver=cp.HIGHS)
    return q.value, balance.dual_value / h, used.value, p.value, float(ch.value)


def steps(limit, **k):
    """the staircase from slopes of the least cost: where the value of the next megawatt jumps, and its levels"""
    worth = lambda x: (toy(x, **k)[0] - toy(x + 0.5, **k)[0]) / 0.5
    jumps, levels, last = [], [worth(0)], 0.0
    for x in np.arange(25, limit, 25.0):
        v = worth(x)
        if abs(v - levels[-1]) > 1e-3:
            a, b = last, x                                                     # the jump lies between a and b
            while b - a > 1e-3:
                m = (a + b) / 2
                a, b = (m, b) if abs((toy(m, **k)[0] - toy(m + 1e-3, **k)[0]) / 1e-3 - levels[-1]) < 1 else (a, m)
            jumps.append(a), levels.append(v)
        last = x
    return jumps, levels


jumps, levels = steps(1500)
for a, b in zip(jumps + levels, (375, 1250, 64000, 16000, 0)):
    near(a, b, 0.01)
average = [np.array([2000, 6760]) @ toy(K)[1] / T for K in (200, 800, 1500)]
near(50000 / 1600, 31.25)
P.says("up to 375 MW.", "up to $1{,}000 / 0.8 = 1{,}250$ MW", r"$1{,}600 \cdot 40 = 64{,}000$", r"$1{,}600 \cdot 10 = 16{,}000$", "or \\$31.25 for each megawatt-hour", "Mid still runs in 6,760 of the 8,760 hours")
P.says(f"with the extra megawatt the average price of the year is \\${average[1]:.2f}/MWh", f"the average price with it is \\${average[1]:.2f}/MWh, and the value factor is {10/average[1]:.2f}", "the average price of the year is still \\$33, above its cost")
for K, v, x, (lo, hi) in zip((200, 800, 1500), (64, 16, 0), average, (("up to 375 MW", 40), ("375 to 1,250 MW", 10), ("above 1,250 MW", 0))):
    near(toy(K)[1][0], hi)
    P.says(f"<tr><td>Toy system, solar</td><td>{lo}</td><td>${v*1000:,}</td><td>${hi}</td><td>${x:.2f}</td></tr>")
_, _, used, p, _ = toy(375)
near(used[0], 300); near(p[0, 0], 700); near(p[1, 0], 0, 1e-6)
save, pay = toy(0)[0] - toy(375)[0], 375 * 50000
P.says(f"$375 \\cdot 64{{,}}000 = {save/1e6:.0f}$ million dollars a year and costs {pay/1e6:.2f} million", f"The system gains \\${(save-pay)/1e6:.2f} million a year")
P.says("64,000 $ for the next megawatt after 374 MW", "16,000 $ for the next megawatt after 376 MW", "16,000 $ for the next megawatt after 1,249 MW", "0 $ for the next megawatt after 1,251 MW", "375 MW in the plan, sunny price 31.25 $/MWh")
near(toy(800, store=160)[1][0], 10); near(toy(450, store=160)[1][0], 34)       # the lab's store, and its step of 34 $/MWh
P.says(r"$0.85 \cdot 40 = 34$ dollars")

# ---------------------------------------------------------------- the island without a store: every hour gets a price by its rank
LEVEL, RANK = np.array([V, 100, 40, 10]), (10, 1000, 6000)


def income(K, a):
    """$ per MW per year of a source `a` with K MW of it, and the average price: the least and the most over all optimal prices.
    Equal hours at a border may change places, and an hour with a residual load of zero may have any price from 0 to that of Base."""
    r = np.round(D - K * a, 9)
    s, price = np.sort(r)[::-1], np.empty(T)
    price[np.argsort(-r, kind="stable")] = np.repeat(LEVEL, [10, 990, 5000, 2760])
    price[r < 0] = 0
    least = most = price @ a
    for j, h in enumerate(RANK):
        if s[h - 1] == s[h] >= 0:                                              # equal hours on both sides of the border
            g = r == s[h]
            out, m, gap = np.sort(a[g]), int((price[g] == LEVEL[j]).sum()), LEVEL[j] - LEVEL[j + 1]
            high = gap * (a[g] @ (price[g] == LEVEL[j]))
            least, most = least - high + gap * out[:m].sum(), most - high + gap * out[-m:].sum()
    none = r == 0
    return least - (a * price)[none].sum(), most, price.mean() - price[none].sum() / T, price.mean()


def one(form, *x):
    """the same text for the least and the most, or an error"""
    a, b = (form.format(v) for v in x)
    assert a == b, (a, b)
    return a


near(W.mean(), 0.34, 0.005); near(Z.mean(), 0.24, 0.005); P.says("capacity factors, 0.34 and 0.24")
even = np.full(T, Z.mean())
for K in (50, 100, 200, 400, 800):
    a, b, low, high = income(K, Z)
    P.says(one("{:.0f}", a / 1e3, b / 1e3) + one(" {:.0f}", a / Z.sum(), b / Z.sum()) + one(" {:.2f}", low, high) + one(" {:.2f}", a / Z.sum() / high, b / Z.sum() / low) + f" {K}")
for name, a, K in (("solar", Z, 100), ("solar", Z, 1000), ("wind", W, 1000), ("a source with even output", even, 1000)):
    lo, hi, low, high = income(K + 1e-6, a)                                    # as in the lab: the prices that the next megawatt meets
    P.says(f"<tr><td>The island, {name}</td><td>{K:,} MW</td><td>$" + one("{:.0f}", lo / 1e3, hi / 1e3) + ",000</td><td>$" + one("{:.0f}", lo / a.sum(), hi / a.sum()) + "</td><td>$" + one("{:.2f}", low, high) + "</td></tr>")
near(income(800, Z)[1] / Z.sum() / income(800, Z)[2], 1 / 3, 0.02); P.says("At 800 MW it earns a third of the average price")
assert (D - 400 * Z).min() > 0 > (D - 800 * Z).min(); near(income(400, Z)[2], income(0, Z)[2]); P.says("Up to 400 MW no solar is curtailed, and the average price does not change")
near(1 / income(0, Z)[2] * (10 * V + 990 * 100 + 5000 * 40 + 2760 * 10) / T, 1)
for K in (50, 200, 400):                                                       # the part of the ten hours of shortage
    r = np.round(D - K * Z, 9)
    s = np.sort(r)[::-1]
    sure, tied, m = r > s[9], r == s[9], 10 - int((r > s[9]).sum())
    x = [V * (Z[sure].sum() + z) for z in (np.sort(Z[tied])[:m].sum(), np.sort(Z[tied])[-m:].sum())]
    P.says(one("{:.0%}", x[0] / income(K, Z)[1], x[1] / income(K, Z)[0]) + f" of the value is paid in the hours of shortage, with {K} MW")
for K, a, b in ((0, 14, 16), (200, 17, 23)):
    r = np.round(D - K * Z, 9)
    hour = np.nonzero(r >= np.sort(r)[-10])[0] % 24
    assert a <= hour.min() and hour.max() <= b, hour
P.says("Without solar, these hours fall between 14:00 and 17:00 (standard time); with 200 MW, they fall after 17:00")


# ---------------------------------------------------------------- the planning problem with wind, solar and a battery
class Plan:
    """Least-cost plan for hours with these loads and availabilities. Columns: 6 capacities, then for every hour 5 outputs, unserved load,
    charge, discharge, level. `fix` gives the capacities, `tech` the sources that may be built. Costs in k$."""
    def __init__(s, dem, wind, sun, weight, period, fix=None, tech=range(6), ipm=False):
        n = len(dem)
        eye, unit, rest = sp.identity(n, format="csr"), np.eye(6), [None] * 9
        cap = lambda i, a: sp.csr_matrix(np.outer(a, unit[i]))
        row = lambda first, **k: [first] + [k.get("c%d" % j) for j in range(9)]
        before = np.arange(n) - 1
        before[::period] += period
        table = [row(sp.csr_matrix((n, 6)), c0=eye, c1=eye, c2=eye, c3=eye, c4=eye, c5=eye, c6=-eye, c7=eye, c8=0 * eye)]
        table += [row(cap(i, a), **{"c%d" % i: -eye}) for i, a in enumerate([np.ones(n)] * 3 + [wind, sun])]
        table += [row(cap(5, np.full(n, h)), **{"c%d" % j: -eye}) for j, h in ((6, 1.0), (7, 1.0), (8, 4.0))]
        table += [row(None, c6=0.85 * eye, c7=-eye, c8=eye[before] - eye)]
        s.M, inf, s.n = sp.bmat(table, format="csc"), highspy.kHighsInf, n
        s.cost = np.concatenate([F] + [weight * c / 1e3 for c in C] + [weight * V / 1e3, np.zeros(3 * n)])
        s.lo, s.hi = np.concatenate([dem, np.zeros(9 * n)]), np.concatenate([np.full(9 * n, inf), np.zeros(n)])
        s.lb, s.ub = np.zeros(6 + 9 * n), np.full(6 + 9 * n, inf)
        for i in range(6):
            if fix is not None:
                s.lb[i] = s.ub[i] = fix[i]
            elif i not in tech:
                s.ub[i] = 0
        h = s.run(s.cost, s.lb, s.ub, s.hi, ipm)
        x = h.getSolution()
        s.x, s.y, s.d, s.value = np.array(x.col_value), np.array(x.row_dual), np.array(x.col_dual), h.getInfo().objective_function_value
        s.basis, s.K, s.weight = h.getBasis(), s.x[:6], weight
        s.lost = s.x[6 + 5 * n:6 + 6 * n] @ weight

    def run(s, cost, lb, ub, hi, ipm=False, start=None):
        h, m = highspy.Highs(), highspy.HighsLp()
        h.setOptionValue("output_flag", False)
        if ipm:
            h.setOptionValue("solver", "ipm"), h.setOptionValue("run_crossover", "off")
        m.num_col_, m.num_row_ = s.M.shape[1], s.M.shape[0]
        m.col_cost_, m.col_lower_, m.col_upper_, m.row_lower_, m.row_upper_ = cost, lb, ub, s.lo, hi
        m.a_matrix_.format_, m.a_matrix_.start_, m.a_matrix_.index_, m.a_matrix_.value_ = highspy.MatrixFormat.kColwise, s.M.indptr, s.M.indices, s.M.data
        h.passModel(m)
        if start is not None:
            h.setBasis(start)
        h.run()
        assert h.getModelStatus() == highspy.HighsModelStatus.kOptimal
        return h

    def span(s, v):
        """least and most of v @ x over all optimal solutions: columns with a reduced cost stay at their bound, rows with a price stay tight"""
        lb, ub, hi = s.lb.copy(), s.ub.copy(), s.hi.copy()
        ub[s.d > 1e-7], lb[s.d < -1e-7], hi[s.y > 1e-7] = lb[s.d > 1e-7], ub[s.d < -1e-7], s.lo[s.y > 1e-7]
        return [k * s.run(k * v, lb, ub, hi, start=s.basis).getInfo().objective_function_value for k in (1, -1)]

    def unit(s, i):
        return np.eye(1, len(s.x), i)[0]

    def unserved(s):
        v = np.zeros(len(s.x))
        v[6 + 5 * s.n:6 + 6 * s.n] = s.weight
        a, b = s.span(v)
        near(a, b, 0.01)
        return a


week = np.arange(52 * 168).reshape(52, 168)
ones = np.ones(T)
near(6 + 9 * T, 78846); P.says("78,846 variables")


def typical(count):
    """the week of each block whose load, wind and sun are closest to the mean week of the block"""
    x = np.stack([D / 1000, W, Z], 1)[:52 * 168].reshape(52, -1)
    blocks = np.array_split(np.arange(52), count)
    return [int(b[((x[b] - x[b].mean(0)) ** 2).sum(1).argmin()]) for b in blocks], [len(b) for b in blocks]


def study(chosen, weight):
    """plan on these weeks, proved unique, and its cost in all hours"""
    h = week[chosen].ravel()
    near(sum(weight), 52)
    a = Plan(D[h], W[h], Z[h], np.repeat(np.array(weight, float), 168) * T / 8736, 168)
    for i in range(6):
        lo, hi = a.span(a.unit(i))
        near(lo, hi, 1e-3)
    b = Plan(D, W, Z, ones, T, fix=a.K)
    return a, b, b.unserved()


chosen, weight = typical(4)
assert chosen == [5, 23, 30, 50] and D.argmax() // 168 == 29
four = study(chosen, weight)
five = study(chosen + [29], [13, 13, 12, 13, 1])
full = Plan(D, W, Z, ones, T, ipm=True)                                        # one optimal plan: spans of its capacities computed once, below 1e-3 MW
for name, k, promise, cost in (("Four typical weeks", four[0].K, four[0].value, four[1].value), ("With the peak week", five[0].K, five[0].value, five[1].value), ("All 8,760 hours", full.K, full.value, full.value)):
    P.says(f"| {name} | " + " | ".join(f"{abs(x):.0f}" for x in k) + f" | {promise/1e3:.1f} | {cost/1e3:.1f} |")
for (a, b, lost), name in ((four, "four typical weeks"), (five, "with the peak week")):
    P.says(f"{a.value/1e3:.1f} {b.value/1e3:.1f} {lost:,.0f} {name}")
gap = (four[1].value - four[0].value) / 1e3
P.says(f"leaves {four[2]:,.0f} MWh unserved, which accounts for {four[2]*V/1e6:.1f} of the {gap:.1f} million dollars", f"promises {four[0].value/1e3:.1f} million dollars a year and costs {four[1].value/1e3:.1f} million", f"### Where do {gap:.0f} million dollars come from?")
near(1 - five[2] / four[2], 0.9, 0.02); P.says("removes nine tenths of the unserved energy and brings wind into the plan")
assert four[0].lost < 1e-6 and four[0].K[3] < 1e-6 < five[0].K[3]

# the figure: highest residual load of each week under the plan of four weeks, y = 200 - 0.18 MW
K = four[0].K
top = (D - K[3] * W - K[4] * Z)[:8736].reshape(52, 168).max(axis=1)
most = K[:3].sum() + K[5]
P.says(f"All plants and the battery together can deliver {most:.0f} MW", f"plants and battery: {most:.0f} MW", "Eight other weeks need more")
near(top[chosen].max(), most, 0.5)
over = np.nonzero(top > most + 1e-6)[0]
near(len(over), 8); assert not set(over) & set(chosen)
near(sum(w < 13 or w > 39 for w in over), 2)
P.says("two in winter and six in su")
figure = P.raw[P.raw.index('id="fig-weeks"'):P.raw.index("</figure>")]
bars = {kind: re.findall(r"M([\d.]+) ([\d.]+)V([\d.]+)h9V", d) for kind, d in re.findall(r'<path class="fl ([^"]+)" d="([^"]+)"', figure)}
near(len(bars["ink"]) + len(bars["cx solid"]), 52); near(len(bars["bad solid"]), 8); near(len(bars["cx solid"]), 4)
for kind, items in bars.items():
    for x, y0, y1 in items:
        w = round((float(x) - 53.1) / 11.2)
        near(float(x), 53.1 + 11.2 * w, 0.051)
        near(float(y1), 200 - 0.18 * (top[w] if kind == "bad solid" else min(top[w], most)), 0.051)
        near(float(y0), 200 - 0.18 * most if kind == "bad solid" else 200, 0.051)
        assert (w in chosen) == (kind == "cx solid") and (kind != "bad solid" or w in over)

# ---------------------------------------------------------------- exercises
wind = dict(hours=(3000, 5760), out=(0.6, 0.25))
jumps, levels = steps(4200, **wind)
P.answers("p-wind", [levels[0], jumps[1], jumps[2], 100 * 200 * 3000 / (2000 * 3240)])
for a, b in zip(jumps, (500, 1200, 5000 / 3, 4000)):
    near(a, b, 0.01)
for i, (a, b) in enumerate(((40, 40), (10, 40), (10, 10), (0, 10))):
    end = [0] + [f"{x:,.0f}" for x in jumps]
    near(3000 * 0.6 * a + 5760 * 0.25 * b, levels[i], 1e-2)
    P.says(f"| {end[i]} to {end[i+1]} | {a} | {b} | {levels[i]:,.0f} |")
near(levels[-1], 0, 1e-3)
used = toy(2000, **wind)[2]
near(used[0], 1000); near(used[1], 500)
P.says(r"$200 \cdot 3{,}000 = 600{,}000$ MWh of $2{,}000 \cdot 3{,}240 = 6{,}480{,}000$ MWh, or 9.3%")
used = toy(4000, **wind)[2]
P.says(r"If wind in [Exercise 22.1](#p-wind){.cx-ref} costs \$14,000 a year, the least-cost plan has 4,000 MW, and in windy hours more than half of the available wind is curtailed")
near(1 - used[0] / 2400, 0.583, 1e-3); assert levels[3] > 14000

store = dict(store=160, eta=0.7)
jumps, levels = steps(1600, **store)
for a, b in zip(jumps + levels, (375, 575, 1450, 64000, 44800, 16000, 0)):
    near(a, b, 0.01)
earns = {K: (toy(K, store=160, eta=0.7)[0] - toy(K, store=161, eta=0.7)[0]) for K in (450, 800)}
P.answers("p-store", [levels[1] / 1600, levels[1], earns[800]])
near(earns[450], 0, 1e-3); near(toy(450, **store)[4], 60, 1e-6); near(toy(800, **store)[4], 160, 1e-6)
P.says(r"$1{,}600 \cdot 28 = 44{,}800$ dollars up to 575 MW, \$16,000 up to 1,450 MW", "solar and Base produce 1,060 MW, and only 60 of the store's 160 MW can be filled", f"= {earns[800]:,.0f}$ dollars a year", "the plan has 200 MW more solar")

results = {4: four}
for count in (2, 8, 13):
    results[count] = study(*typical(count))
P.answers("p-weeks", [results[8][1].value / 1e3, results[13][1].value / 1e3])
for count in (2, 4, 8, 13):
    a, b, lost = results[count]
    P.says(f"| {count} | {D[week[typical(count)[0]]].max():.0f} | {a.value/1e3:.1f} | {b.value/1e3:,.1f} | {lost:,.0f} |")
    assert a.value < full.value < b.value
assert results[8][1].value / full.value < 1.005
P.says("within 0.5% of the least cost", f"Every promise is below the least cost of {full.value/1e3:.1f} million", f"The least cost of the full problem is {full.value/1e3:.1f} million", f"close to the peak of {D.max():,.0f} MW")


def winter(linked):
    """the store of the exercise in daily steps: 183 days with a surplus, 182 days with the Peaker"""
    n, sunny = 365, np.arange(365) < 183
    size, ch, out, E = cp.Variable(nonneg=True), cp.Variable(n, nonneg=True), cp.Variable(n, nonneg=True), cp.Variable(n + 1, nonneg=True)
    rows = [E[1:] == E[:-1] + 0.5 * ch - out, E <= size, ch <= 2400 * sunny, out <= 1440 * ~sunny, E[0] == E[n]]
    if not linked:
        rows += [0.5 * ch == out]                                              # every day ends at the level at which it began
    q = cp.Problem(cp.Minimize(2 * size + 100 * cp.sum(1440 * ~sunny - out)), rows)
    q.solve(solver=cp.HIGHS)
    return float(size.value), q.value, float(cp.sum(out).value)


near(winter(False)[0], 0, 1e-6)
size, cost, moved = winter(True)
P.answers("p-seasonal", [size])
near(moved, size, 1e-3); near(cost, winter(False)[1] - 98 * size, 1)
P.says(r"$100 \cdot 24 \cdot 183 = 439{,}200$ MWh puts 219,600 MWh into the store", r"$60 \cdot 24 \cdot 182 = 262{,}080$ MWh", f"It saves \\${100*size/1e6:.2f} million a year and costs \\${2*size/1e6:.2f} million")


def merit(K):
    """cost in all hours of Base, Mid, Peaker and solar without a store, by merit order"""
    left, cost = np.maximum(D - K[4] * Z, 0), F @ K
    for i in range(3):
        cost, left = cost + C[i] / 1e3 * np.minimum(left, K[i]).sum(), np.maximum(left - K[i], 0)
    return (cost + V / 1e3 * left.sum()) / 1e3


tech = (0, 1, 2, 4)
for k in (24, 3):
    a = Plan(*(x.reshape(-1, k).mean(1) for x in (D, W, Z)), np.full(T // k, float(k)), T // k, tech=tech)
    span = np.array([a.span(a.unit(i)) for i in range(6)])
    both = a.unit(0) + a.unit(1)
    near(*a.span(both), 1e-3)                                                  # a tie moves about 1 MW between Base and Mid; the rest is unique
    near(np.ptp(span[2:], axis=1).max(), 0, 1e-3)
    ends = [np.concatenate([[b, a.K[0] + a.K[1] - b], a.K[2:]]) for b in span[0]]
    if k == 24:
        P.says(f"the averaged problem promises {a.value/1e3:.2f} million dollars a year, and its plan costs " + one("{:,.0f}", *map(merit, ends)) + " million", f"the one with $k = 24$ builds {a.K[4]:,.0f} MW")
    else:
        P.says(f"With $k = 3$ the numbers are {a.value/1e3:.2f} and " + one("{:.2f}", *map(merit, ends)))
        P.answers("p-average", [100 * (merit(ends[0]) * 1e3 / a.value - 1)])
year = Plan(D, W, Z, ones, T, tech=tech)
near(merit(year.K) * 1e3, year.value, 0.01); near(*year.span(year.unit(4)), 1e-3)
P.says(f"The full problem builds {year.K[4]:.0f} MW of solar")

# ---------------------------------------------------------------- the ledger and the error analysis
P.says("in the toy system 64,000 up to 375 MW, then 16,000, then 0", r"$2{,}000 \cdot 0.8 = 1{,}600$ MWh a year", "With 375 MW installed, solar produces 300 MW in the sunny hours, and Mid is off in those hours")
P.done()
