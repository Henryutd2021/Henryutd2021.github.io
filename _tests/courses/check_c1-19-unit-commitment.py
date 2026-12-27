"""Numbers of session 19: each is computed here from the statement of the problem, then looked for on the page.
Schedules by enumeration of all on-off patterns with a linear program for each, prices from a second linear program."""
import itertools

import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

P = Page("energy-optimization/19-unit-commitment")
A = dict(c=50, lo=0, hi=100, on=0, st=0)
B = dict(c=20, lo=60, hi=200, on=1000, st=500)
LOAD = (30, 70, 150)
usd = lambda v: f"{v:,.0f}"                                                                     # noqa: E731


def starts(u, before=0):
    return sum(x and not y for x, y in zip(u, (before, *u)))


def dispatch(units, on, loads):
    """cost of the energy, outputs and prices for these on-off values; None when the loads cannot be served"""
    out, price, energy = [], [], 0
    for t, d in enumerate(loads):
        r = linprog([u["c"] for u in units], A_eq=[[1] * len(units)], b_eq=[d],
                    bounds=[(u["lo"] * on[i][t], u["hi"] * on[i][t]) for i, u in enumerate(units)], method="highs")
        if r.status:
            return None
        out.append(r.x)
        price.append(r.eqlin.marginals[0])
        energy += r.fun
    return energy, np.array(out).T, np.array(price)


def schedules(units, loads, before=None, allowed=lambda on: True):
    """all feasible schedules, cheapest first: (cost, on-off values, outputs, prices)"""
    before, T, found = before or [0] * len(units), len(loads), []
    for on in itertools.product(itertools.product((0, 1), repeat=T), repeat=len(units)):
        r = dispatch(units, on, loads) if allowed(on) else None
        if r:
            fixed = sum(u["on"] * sum(on[i]) + u["st"] * starts(on[i], before[i]) for i, u in enumerate(units))
            found.append((r[0] + fixed, on, r[1], r[2]))
    return sorted(found, key=lambda s: (round(s[0], 6), sum(map(sum, s[1]))))


def profit(u, on, out, price):
    return float(np.dot(out, price) - u["c"] * sum(out) - u["on"] * sum(on) - u["st"] * starts(on))


def own(u, price):
    """the most this unit can earn at these prices with a schedule of its own, and that schedule"""
    best = (0.0, (0,) * len(price))
    for on in itertools.product((0, 1), repeat=len(price)):
        out = [x * (u["hi"] if p > u["c"] else u["lo"]) for x, p in zip(on, price)]
        best = max(best, (profit(u, on, out, price), tuple(out)), key=lambda b: b[0])
    return best


def uplift(units, s, price):
    """make-whole payments and lost opportunity costs of a schedule at these prices"""
    pi = [profit(u, s[1][i], s[2][i], price) for i, u in enumerate(units)]
    top = [own(u, price)[0] for u in units]
    return sum(max(0, -x) for x in pi), sum(m - max(0, x) for m, x in zip(top, pi)), pi


# the opening vote: one hour, 70 MW, no start-up cost
hour = dict(B, st=0)
one = schedules([A, hour], (70,))
near(one[0][3][0], 20)
near(profit(hour, (1,), one[0][2][1], one[0][3]), -1000)
P.says("A loss of $1,000", f"${70*20:,}".replace("$", "= ") + "$ dollars", f"B alone costs \\${usd(one[0][0])}, A alone \\${usd(70*50)}",
       f"A profit of ${usd(70*(50 - 20) - 1000)}", f"A profit of ${usd(70*(50 - 20))}")

# minimum up time of three hours, tested on the sequence of the vote
u = (0, 1, 1, 0, 0, 1, 1, 1)
v = [int(x and not y) for x, y in zip(u, (0, *u))]
sums = [sum(v[max(0, t - 2):t + 1]) for t in range(8)]
fails = [t + 1 for t in range(8) if sums[t] > u[t]]
assert fails == [4]
held = (0, 1, 0)                                                                                # u of hours -1, 0 and 1: a start in hour 0 and a stop after one hour
start = [int(b and not a) for a, b in zip((0, *held), held)]
assert sum(start) > held[2] >= start[2]                                                         # the row of hour 1 fails with the start of hour 0 in it, and holds without
P.says("Starts before hour 1 enter the sum as data")
P.says("$u = 0, 1, 1, 0, 0, 1, 1, 1$", f"$v = {', '.join(map(str, v))}$", f"$ {', '.join(map(str, sums))}$".replace("$ ", "$"), "Hour 4. The starts")

# the example: 6 of 64 patterns are feasible; A on at 0 MW costs nothing, so each cost appears with A on and off
all_s = schedules([A, B], LOAD)
costs = sorted({round(s[0]) for s in all_s})
assert len(all_s) == 6 and costs == [8400, 9500]
star, late = all_s[0], next(s for s in all_s if round(s[0]) == 9500)
assert star[1] == ((1, 0, 0), (0, 1, 1))
P.says(f"= {30*50:,}$ dollars", f"= {1000 + 150*20:,}$ dollars", f"= {70*50:,}$ dollars", f"= {1000 + 70*20:,}$",
       f"= {costs[0]:,}$ dollars. With B on in hour 3 only it costs \\${costs[1]:,}", "Six on-off values give 64 patterns", f"$2^{{{10*24}}}$")

# prices: unique, because one unit is strictly between its limits in every hour
price = star[3]
for t, p in enumerate((50, 20, 20)):
    near(price[t], p)
    up = dispatch([A, B], star[1], [d + (k == t) for k, d in enumerate(LOAD)])
    down = dispatch([A, B], star[1], [d - (k == t) for k, d in enumerate(LOAD)])
    near(up[0] - dispatch([A, B], star[1], LOAD)[0], p)
    near(dispatch([A, B], star[1], LOAD)[0] - down[0], p)
P.says("| 1 | A | 30 | 100 | 50 |", "| 2 | B | 70 | 200 | 20 |", "| 3 | B | 150 | 200 | 20 |")

# the settlement
whole, lost, (pa, pb) = uplift([A, B], star, price)
paid = float(star[2][1] @ price)
energy = float(np.dot(LOAD, price))
near(pa, 0)
P.says(f"| Energy, MWh | 30 | 70 | 150 | {sum(LOAD)} |", f"| Load pays, \\$ | 1,500 | 1,400 | 3,000 | {usd(energy)} |", f"| Units' costs, \\$ | 1,500 | 2,900 | 4,000 | {usd(star[0])} |", f"= {usd(paid)}$ dollars",
       f"a total of \\${usd(paid - pb)}", f"$\\pi_B = {usd(pb)}$", f"\\${usd(whole)} to unit B", f"$5,900 + 2,500 = {usd(energy + whole)}$ dollars", f"adds \\${whole/sum(LOAD):.0f}/MWh",
       f"= {usd(own(B, price)[0])}$ dollars", f"= {usd(whole + lost)}$ dollars")
near(1500 + 1400 + 3000, energy)
near(1500 + 2900 + 4000, star[0])
assert own(B, price)[1] == (200, 0, 0)

# a dearer start changes the payment only
dear = schedules([A, dict(B, st=900)], LOAD)
assert dear[0][1] == star[1] and np.allclose(dear[0][3], price)
near(min(s[0] for s in dear if s[1][1] == (0, 0, 1)) - dear[0][0], 1100)
P.says(f"The payment rises to \\${usd(uplift([A, dict(B, st=900)], dear[0], price)[0])}", f"stays \\${costs[1] - costs[0]:,} cheaper")

# the table behind the lab
choice = {(50, 20, 20): "200 MW in hour 1, earns $4,500", (50, 30, 32): "200 MW in all three hours, earns $6,900", (25, 25, 27.5): "nothing better than staying off"}
for q, text in choice.items():
    w, o, (x, y) = uplift([A, B], star, q)
    money = lambda z: ("−" if z < -0.5 else "") + f"${abs(z):,.0f}"                               # noqa: E731
    label = "50, 20, 20 (commitment fixed)" if q[1] == 20 else ", ".join("27.50" if z == 27.5 else str(z) for z in q)
    top, plan = own(B, q)
    P.says(f"<td>{label}</td><td>{money(x)}</td><td>{money(y)}</td><td>{text}</td><td>{money(w + o)}</td>")
    assert (f"earns ${usd(top)}" in text) if top > 0 else "staying off" in text
    assert [bool(z) for z in plan] == {4500: [True, False, False], 6900: [True] * 3, 0: [False] * 3}[round(top)]

# no prices support a schedule: the best bound over all prices, from a linear program over the 8 patterns of B and of A
# maximize sum of price * load - sA - sB  with  s_i >= profit of every pattern with its outputs at either limit
rows, rhs = [], []
for k, unit in enumerate((A, B)):
    for on in itertools.product((0, 1), repeat=3):
        for ends in itertools.product((unit["lo"], unit["hi"]), repeat=3):
            out = [x * e for x, e in zip(on, ends)]
            rows.append([*out, *(-1.0 * (np.arange(2) == k))])
            rhs.append(unit["c"] * sum(out) + unit["on"] * sum(on) + unit["st"] * starts(on))
best = linprog([-d for d in LOAD] + [1, 1], A_ub=rows, b_ub=rhs, bounds=[(None, None)] * 5, method="highs")
bound = -best.fun
near(sum(uplift([A, B], star, best.x[:3])[:2]), star[0] - bound, 1e-6)
P.says(f"In the example it is \\${usd(bound)}, compared with a least cost of \\${usd(star[0])}", f"The difference, \\${usd(star[0] - bound)}, is the smallest uplift")

# the proposition on random systems: (a) prices do not see the no-load and start-up costs, (b) the loss, (c) no support
rng = np.random.default_rng(19)
seen = 0
for _ in range(60):
    units = [dict(c=int(rng.integers(10, 80)), lo=int(rng.integers(0, 60)), hi=int(rng.integers(80, 200)), on=int(rng.integers(1, 1500)), st=int(rng.integers(1, 900))) for _ in range(2)]
    loads = [int(x) + 0.5 for x in rng.integers(30, 250, 3)]
    found = schedules(units, loads)
    if not found:
        continue
    s = found[0]
    other = schedules([dict(x, on=x["on"] + 1, st=x["st"] + 1) for x in units], loads)[0]
    if other[1] == s[1]:
        assert np.allclose(other[3], s[3])
    for i, x in enumerate(units):
        hours = [t for t in range(3) if s[1][i][t]]
        if not hours or any(s[2][i][t] > x["hi"] - 1e-6 for t in hours):
            continue
        fixed = x["on"] * len(hours) + x["st"] * starts(s[1][i])
        assert profit(x, s[1][i], s[2][i], s[3]) <= -fixed + 1e-6
        if all(s[2][i][t] > x["lo"] + 1e-6 for t in hours):
            seen += 1
            for q in [s[3], *rng.uniform(0, 150, (40, 3)), [x["c"]] * 3]:
                assert own(x, q)[0] > profit(x, s[1][i], s[2][i], q) + 1e-6
assert seen > 15

# the figure and the average cost
avg = one[0][0] / 70
far = 200 * avg - (1000 + 200 * 20)
P.says(f"price {avg:.2f}", f"earns ${far:,.0f} at 200 MW", f"At \\${avg:.2f}/MWh", f"earn \\${far:,.0f}", "a straight line from 2,200 dollars at 60 megawatts to 5,000 dollars at 200 megawatts", "70 MW, $2,400")
near(1000 + 60 * 20, 2200)
near(1000 + 200 * 20, 5000)
X, Y = (lambda mw: 60 + 2.6 * mw), (lambda d: 264 - 0.0325 * d)
P.says(f"M{X(60):.0f} {Y(2200):.1f}L{X(200):.0f} {Y(5000):.1f}", f"L{X(200):.0f} {Y(4000):.0f}", f"L{X(200):.0f} {Y(200*avg):.1f}", f'cx="{X(70):.0f}" cy="{Y(2400):.0f}"', f"M{X(70):.0f} 192V{Y(1400):.1f}")

# error analysis and ledger
P.says(f"$20 \\cdot 220 = {20*220:,}$ dollars", f"= {4400 + 2000 + 500:,}$", f"starting B one hour later costs \\${costs[1]:,}", f"make-whole payment of \\${usd(whole)}", "here 50, 20 and 20")

# exercises
s = schedules([A, B], (30, 50, 150))[0]
w = uplift([A, B], s, s[3])[0]
P.answers("p-lighter", [s[0], s[3][1], w])
assert np.allclose(s[3], (50, 50, 20))
P.says(f"= {usd(s[0])}$ dollars. A is the only unit on in hour 2", f"rises by \\${usd(s[0] - star[0])}", f"so the payment is \\${usd(w)}")

X3 = dict(c=30, lo=40, hi=120, on=600, st=900)
q, out = (45, 30, 22), (120, 80, 40)
pi, (top, plan) = profit(X3, (1, 1, 1), out, q), own(X3, q)
P.answers("p-three-prices", [-pi, top])
assert plan == (120, 0, 0)
P.says(f"= {usd(np.dot(q, out))}$ dollars", f"a total of \\${usd(np.dot(q, out) - pi)}", f"therefore \\${usd(top - pi)}")

u = (1, 1, 0, 1, 1, 0, 0, 1)
w = [int(y and not x) for x, y in zip(u, (1, *u))]
sums = [sum(w[max(0, t - 1):t + 1]) for t in range(8)]
fails = [t + 1 for t in range(8) if sums[t] > 1 - u[t]]


def two_down(on, before=1):
    seq = (before, *on)
    return all(not (seq[t - 1] and not seq[t] and t + 1 < len(seq) and seq[t + 1]) for t in range(1, len(seq)))


free = schedules([A, B], (70, 30, 70), before=[0, 1])[0]
rule = schedules([A, B], (70, 30, 70), before=[0, 1], allowed=lambda on: two_down(on[1]))[0]
P.answers("p-down", [fails[0], rule[0], free[0]])
assert fails == [4] and rule[1][1] == (1, 0, 0) and free[1][1] == (1, 0, 1)
P.says(f"$w = {', '.join(map(str, w))}$", f"${', '.join(map(str, sums))}$", f"$1 - u = {', '.join(str(1 - x) for x in u)}$", f"= {usd(free[0])}$ dollars", f"= {usd(rule[0])}$ dollars")

# starts for free: v <= u - last and v >= 0, so a stop is infeasible and a start costs nothing
never_stops = lambda on: all(all(x <= y for x, y in zip(z, z[1:])) for z in on)                 # noqa: E731
nothing = [dict(A), dict(B, st=0)]
wrong = [schedules(nothing, l, allowed=lambda on: all(b >= a for z in on[1:] for a, b in zip(z, z[1:])))[0] for l in (LOAD, (70, 30))]
right = schedules([A, B], (70, 30))[0]
P.answers("p-free-starts", [wrong[1][0], right[0]])
P.says(f"reports a cost of \\${usd(wrong[0][0])} for the example", f"= {usd(wrong[1][0])}$ dollars", f"= {usd(right[0])}$. The error")

grid = np.arange(20, 50.001, 0.25)
wide = np.array([sum(uplift([A, hour], one[0], (x,))[:2]) for x in grid])
P.answers("p-smallest", [grid[wide.argmin()], wide.min()])
for x, y in zip(grid, wide):
    near(y, 2400 - 70 * x if x <= 25 else 130 * x - 2600, 1e-6)
values = [70 * x - own(A, (x,))[0] - own(hour, (x,))[0] for x in np.arange(0, 100, 0.25)]
relax = linprog([50, 20, 1000], A_eq=[[1, 1, 0]], b_eq=[70], A_ub=[[0, 1, -200], [0, -1, 60]], b_ub=[0, 0], bounds=[(0, 100), (0, None), (0, 1)], method="highs").fun
near(max(values), relax, 1e-6)
P.says(f"there it is \\${usd(relax)}", f"The smallest value is \\${usd(wide.min())}, at a price of 25")

# questions
low, high = schedules([A, hour], (59,))[0], schedules([A, hour], (60,))[0]
P.says(f"59 MW cost \\${usd(low[0])} and 60 MW cost \\${usd(high[0])}", f"the price of {low[3][0]:.0f} announces a rise", f"the cost falls by \\${usd(low[0] - high[0])}",
       f"\\${2500/220 + 20:.2f}/MWh instead of 20", f"The load has paid \\${usd(energy)} for energy that costs \\${usd(star[0])}", f"costs \\${costs[1] - costs[0]:,} more")

# the island: a different formulation (starts and stops as binaries of a sparse model), prices from one linear program for each hour
F = load("island_units")
N, T = 10, 24
year = load("island_2025")["load"].reshape(365, 24)


days = np.flatnonzero(year.max(axis=1) > F["pmax"].sum())                                          # no schedule: 20 June, then 9 July to 22 August with breaks
assert (days[0], days[-1]) == (170, 233)
P.says(f"On {len(days)} summer days there is no schedule: the load exceeds {F['pmax'].sum():.0f} MW, all that the ten units can produce")


def day(D, keep):
    f = {k: np.asarray(x)[keep] for k, x in F.items() if k != "unit"}
    n = len(keep)
    before = np.array([float(i < 6) for i in keep])
    at = lambda k, i, t: k * n * T + i * T + t                                                   # noqa: E731
    rows, lo, hi = [], [], []

    def row(entries, a, b):
        r = np.zeros(4 * n * T)
        for j, x in entries:
            r[j] += x
        rows.append(r)
        lo.append(a)
        hi.append(b)

    for t in range(T):
        row([(at(0, i, t), 1) for i in range(n)], D[t], D[t])
        for i in range(n):
            row([(at(0, i, t), 1), (at(1, i, t), -f["pmax"][i])], -np.inf, 0)
            row([(at(0, i, t), 1), (at(1, i, t), -f["pmin"][i])], 0, np.inf)
            e = [(at(1, i, t), 1), (at(2, i, t), -1), (at(3, i, t), 1)] + ([(at(1, i, t - 1), -1)] if t else [])
            row(e, 0 if t else before[i], 0 if t else before[i])
            for s in range(max(0, t + 1 - int(f["up"][i])), t + 1):
                row([(at(2, i, s), 1), (at(1, i, t), -1)], -np.inf, 0)
            for s in range(max(0, t + 1 - int(f["down"][i])), t + 1):
                row([(at(3, i, s), 1), (at(1, i, t), 1)], -np.inf, 1)
    c = np.concatenate([np.repeat(f["cost"], T), np.repeat(f["noload"], T), np.repeat(f["start"], T), np.zeros(n * T)])
    r = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=np.r_[np.zeros(n * T), np.ones(3 * n * T)],
             bounds=Bounds(0, np.r_[np.full(n * T, np.inf), np.ones(3 * n * T)]), options=dict(mip_rel_gap=0))
    on = np.round(r.x[n * T:2 * n * T]).reshape(n, T)
    units = [dict(c=f["cost"][i], lo=f["pmin"][i], hi=f["pmax"][i]) for i in range(n)]
    _, out, price = dispatch(units, on, D)
    fixed = f["noload"] * on.sum(axis=1) + f["start"] * (np.diff(on, axis=1, prepend=before[:, None]) > 0).sum(axis=1)
    return r.fun, price, out @ price - f["cost"] * out.sum(axis=1) - fixed, on


def text(x):
    return f"{x:,.0f}"


for name, number, peakers in (("1 September", 243, 0), ("5 October", 277, 4)):
    D = year[number]
    cost, price, pi, on = day(D, np.arange(10))
    P.says(f"{name}: top price {price.max():.0f} $/MWh, the load pays {text(price @ D)} $ and {text(-pi[pi < 0].sum())} $ on top", f"{'the load' if number == 243 else name + ' it'} peaks at {D.max():.0f} MW")
    mid, top = F["cost"][2:6], F["cost"][6:]
    assert (price > mid.max() + 1).sum() == peakers and set(price.round(2)) <= set(np.r_[mid, top].round(2))
    fixed = F["noload"] * on.sum(axis=1) + F["start"] * (np.diff(on, axis=1, prepend=np.array([1] * 6 + [0] * 4)[:, None]) > 0).sum(axis=1)
    if peakers:                                        # the hours of the peaker pay the no-load and start-up costs of Mid
        assert (pi[2:6] > 0).all() and (fixed[2:6] > 0).all()
    else:                                              # a unit of Mid sets every price, and no unit of Mid recovers these costs
        assert (pi[2:6] < 0).all() and (fixed[2:6] > 0).all()
quiet = {n: -day(year[n], np.arange(10))[2] for n in (243, 277)}
assert quiet[243][quiet[243] > 0].sum() > quiet[277][quiet[277] > 0].sum() and year[243].max() < year[277].max()

D = year[277]
full, fp, *_ = day(D, np.arange(10))
less, lp, *_ = day(D, np.delete(np.arange(10), 6))
P.says(f"all units   cost {text(full)} $, the load pays {text(fp @ D)} $, top price {fp.max():.0f} $/MWh", f"without P1  cost {text(less)} $, the load pays {text(lp @ D)} $, top price {lp.max():.0f} $/MWh",
       f"cost {100*(less/full - 1):.3f} percent higher, energy payments {100*(lp @ D/(fp @ D) - 1):.1f} percent higher")
assert (less - full) / less < 1e-4                    # inside the gap at which HiGHS stops unless told otherwise
P.done()
