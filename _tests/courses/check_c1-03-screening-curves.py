"""Numbers of session 3: each is computed here from the statement of the problem. The screening method is compared with two others, which share no code
with it: every slice of the load is given to its cheapest technology, and a linear program chooses capacities and outputs for all 8,760 hours at once.
The code printed in the solutions is executed after the cells of the page."""
import contextlib
import io
import itertools
import re

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/03-screening-curves")
T = 8760
FIX, RUN, V = np.array([339e3, 159e3, 99e3]), np.array([10.0, 40, 100]), 1e4
data = load("island_2025")
year = data["load"]


def lowest(h, fix=FIX, run=RUN, v=V):
    """the number of the cheapest option for h hours and its cost; option 3 is load that is not served; at a tie the later one"""
    cost = np.array([f + c * np.asarray(h, float) for f, c in zip([*fix, 0], [*run, v])])
    best = cost.min(axis=0)
    return 3 - np.argmax(np.isclose(cost[::-1], best, rtol=0, atol=1e-6), axis=0), best


def slices(demand, step=1.0, **costs):
    """the least cost of a year in million $ and the four capacities, slice by slice: every slice goes to its cheapest option"""
    levels = np.arange(0, demand.max(), step)
    order = np.sort(demand)
    hours = len(demand) - np.searchsorted(order, levels + step / 2)
    who, best = lowest(hours, **costs)
    return best.sum() * step / 1e6, np.array([(who == i).sum() * step for i in range(4)])


def toy_year(n=400000, **costs):
    """the same for the toy load 1,000 - 0.05 h: n slices, each with the hours of its middle; also the energies in MWh"""
    d = 1000 / n
    y = (np.arange(n) + 0.5) * d
    hours = np.minimum(T, (1000 - y) / 0.05)
    who, best = lowest(hours, **costs)
    return best.sum() * d / 1e6, np.array([(who == i).sum() * d for i in range(4)]), np.array([hours[who == i].sum() * d for i in range(4)])


def dispatch(mix, demand, fix=FIX, run=RUN, v=V):
    """cost of a year in million $ and the outputs, by merit order, for given capacities"""
    left, out = demand.astype(float), []
    for k in mix:
        out.append(np.minimum(left, k))
        left = left - out[-1]
    return (np.dot(fix, mix) + sum(c * p.sum() for c, p in zip(run, out)) + v * left.sum()) / 1e6, out, left


def program(demand, ramp=None, battery=False):
    """capacities, outputs and unserved load of all hours at once; ramp: MW per hour for Base; battery: 124 k$/MW-yr, 4 hours, 85% round trip"""
    n = len(demand)
    K, B, out, short = cp.Variable(3, nonneg=True), cp.Variable(nonneg=True), cp.Variable((3, n), nonneg=True), cp.Variable(n, nonneg=True)
    cost, rows, given = FIX @ K / 1e6 + cp.sum(RUN @ out) / 1e6 + V * cp.sum(short) / 1e6, [out[i] <= K[i] for i in range(3)], cp.sum(out, axis=0) + short
    if ramp is not None:
        rows += [cp.diff(out[0]) <= ramp, cp.diff(out[0]) >= -ramp]
    if battery:
        up, down, store, e = cp.Variable(n, nonneg=True), cp.Variable(n, nonneg=True), cp.Variable(n, nonneg=True), 0.85 ** 0.5
        rows += [up <= B, down <= B, store <= 4 * B, store[1:] == store[:-1] + e * up[1:] - down[1:] / e, store[0] == store[-1] + e * up[0] - down[0] / e]
        cost, given = cost + 124e3 * B / 1e6, given + down - up
    m = cp.Problem(cp.Minimize(cost), rows + [given >= demand])
    m.solve(solver=cp.HIGHS)
    assert m.status == "optimal"
    return m.value, K.value


def meet(f1, c1, f2, c2):
    return (f1 - f2) / (c2 - c1)


# ---- the table and the opening question
lcoe = lambda i, h: FIX[i] / h + RUN[i]
near(0.9 * T, 7884)
sheet = load("cost_sheet")
near(np.abs(np.asarray(sheet["fixed"][:3]) - FIX / 1000).max(), 0, 0.51)
for i, n in enumerate(["Base", "Mid", "Peaker"]):
    P.says(f"| {n} | \\${FIX[i]:,.0f} | \\${RUN[i]:.0f}/MWh | \\${lcoe(i, 7884):.0f}/MWh |")
P.says("$0.9 \\cdot 8{,}760 = 7{,}884$ hours", "$339{,}000/7{,}884 + 10 = 53$ dollars")
one = lambda i, h: FIX[i] + RUN[i] * h
P.says(f"$339{{,}}000 + 500 \\cdot 10 = {one(0, 500):,.0f}$ dollars a year from Base and $99{{,}}000 + 500 \\cdot 100 = {one(2, 500):,.0f}$ from Peaker")
who, _ = lowest(np.arange(10, T), fix=np.array([99e3, 159e3, 99e3]))
assert set(who.tolist()) == {0}, "Base alone wins if it costs no more to build than a Peaker"
for h in (7884, 3000, 500):
    c = [lcoe(i, h) for i in range(3)]
    P.says(f"| {h:,} | \\${c[0]:.0f} | \\${c[1]:.0f} | \\${c[2]:.0f} | {['Base', 'Mid', 'Peaker'][int(np.argmin(c))]} |")

# ---- breakeven hours
h1, h2, h3 = meet(FIX[0], 10, FIX[1], 40), meet(FIX[1], 40, FIX[2], 100), meet(FIX[2], 100, 0, V)
P.says(f"$h_1 = (339{{,}}000 - 159{{,}}000)/(40 - 10) = {h1:,.0f}$", f"$h_2 = (159{{,}}000 - 99{{,}}000)/(100 - 40) = {h2:,.0f}$ hours", f"$h_3 = (99{{,}}000 - 0)/(10{{,}}000 - 100) = {h3:.0f}$ hours")
near(one(0, 6000), 399000), near(one(1, 6000), 399000), near(10 * 6000, 60000), near(40 * 6000, 240000)
P.says("Base costs $339{,}000 + 60{,}000$ and Mid $159{,}000 + 240{,}000$ dollars, which is 399,000 for both")
hb = meet(FIX[0], 10, FIX[2], 100)
near(one(0, hb), one(2, hb), 1e-6)
P.says(f"Base and Peaker break even at {hb:,.0f} hours, where each costs \\${one(0, hb):,.0f} a year, but Mid costs \\${one(1, hb):,.0f} there")
grid = np.arange(0, T + 1)
who, _ = lowest(grid)
for i, (a, b) in enumerate([(6001, T), (1001, 5999), (11, 999), (0, 9)]):
    assert set(who[a:b + 1].tolist()) == {i}

# ---- six hours, the two curves
six = [620, 580, 810, 940, 870, 700]
assert sum(d > 800 for d in six) == 3 and sorted(six, reverse=True) == [940, 870, 810, 700, 620, 580]
P.says("620, 580, 810, 940, 870 and 700 MW", "940, 870, 810, 700, 620 and 580 MW", "needed in the first three")
near(1000 - 0.05 * T, 562), near((1000 - 800) / 0.05, 4000)
P.says(f"it exceeds 800 MW in {(year > 800).sum()} hours, whereas the toy load does so in 4,000 hours", f"The toy load exceeds 700 MW in 6,000 hours, the load of 2025 in {(year > 700).sum():,}")
near((1000 - 700) / 0.05, 6000), near(year.max(), 1000)
# the drawings: 546 units for the year from x = 70; Figure 3.1 has 266 units for 520,000 dollars above y = 286, the other two 240 for 1,000 MW above y = 266
X, Y1, Y2 = lambda h: 70 + 546 * h / T, lambda usd: 286 - 266 * usd / 520e3, lambda mw: 266 - 240 * mw / 1000


def drawn(name, tag, cls):
    """the coordinates of the elements of one class in a figure, as lists of numbers"""
    svg = re.search(rf'id="{name}">(.*?)</svg>', P.raw, re.S).group(1)
    return [[float(v) for v in re.findall(r'(?:x1|y1|x2|y2|cx|cy|points)="([^"]+)"', e)[0].replace(",", " ").split()] if tag in ("polygon", "polyline")
            else [float(v) for v in re.findall(r' (?:x1|y1|x2|y2|cx|cy)="([-\d.]+)"', e)] for e in re.findall(rf'<{tag} class="{cls}"[^>]*>', svg)]


def same(got, *points):
    got = np.array(got)
    want = np.array([v for p in points for v in p])
    assert got.shape == want.shape and np.abs(got - want).max() <= 0.06, (got, want)


at = lambda i, h: (X(h), Y1(one(i, h)))
for name, i, ends in [("base", 0, (0, T)), ("mid", 1, (0, T)), ("peak", 2, (0, 4150))]:
    same(drawn("fig-lines", "line", f"ln {name}")[0], *(at(i, h) for h in ends))
for name, i, ends in [("peak", 2, (0, h2)), ("mid", 1, (h2, h1)), ("base", 0, (h1, T))]:
    same(drawn("fig-lines", "line", f"ln thick {name}")[0], *(at(i, h) for h in ends))
same(sum(drawn("fig-lines", "line", "ln thin soft dash"), []), at(1, h2), (X(h2), 286), at(0, h1), (X(h1), 286))
same(sum(drawn("fig-lines", "circle", "dt ink"), []), at(2, h2), at(1, h1))
order = np.sort(year)[::-1]
curve = np.array(drawn("fig-sorted", "polyline", "ln thick ink")[0]).reshape(-1, 2)
for x, y in curve:                  # a point is rounded to 0.1 unit, which is 1.6 hours and 0.4 MW
    h, mw = (x - 70) / 546 * T, (266 - y) / 240 * 1000
    assert order[max(0, round(h) - 1)] + 0.25 >= mw >= order[min(T - 1, round(h) + 1)] - 0.25, (x, y)
same(drawn("fig-sorted", "line", "ln soft")[0], (X(0), Y2(1000)), (X(T), Y2(562)))
same(sum(drawn("fig-sorted", "line", "ln thin soft dash"), []), (70, Y2(800)), (X(4000), Y2(800)), (X(694), Y2(800)), (X(694), 266), (X(4000), Y2(800)), (X(4000), 266))
same(sum(drawn("fig-sorted", "circle", "dt ink") + drawn("fig-sorted", "circle", "dt soft"), []), (X(694), Y2(800)), (X(4000), Y2(800)))
P.says(f"The load of 2025 falls steeply at first and ends at {order[-1]:.0f} megawatts")
D = lambda h: 1000 - 0.05 * h
same(drawn("fig-blocks", "polygon", "fl base")[0], (70, 266), (616, 266), (616, Y2(562)), (X(h1), Y2(700)), (70, Y2(700)))
same(drawn("fig-blocks", "polygon", "fl mid")[0], (70, Y2(700)), (X(h1), Y2(D(h1))), (X(h2), Y2(D(h2))), (70, Y2(950)))
same(drawn("fig-blocks", "polygon", "fl peak")[0], (70, Y2(950)), (X(h2), Y2(950)), (X(h3), Y2(D(h3))), (70, Y2(999.5)))
same(drawn("fig-blocks", "line", "ln thick ink")[0], (70, Y2(1000)), (616, Y2(562)))
same(sum(drawn("fig-blocks", "circle", "dt ink"), []), (X(h2), Y2(950)), (X(h1), Y2(700)))
P.says("rises so steeply that it cannot be distinguished from the vertical axis")
assert 546 * (520e3 / V) / T < 4          # it leaves the picture 3 units to the right of the axis

# ---- the mix of the toy year: by the method and slice by slice
mix = np.array([D(h1), D(h2) - D(h1), D(h3) - D(h2)])
cost, K, E = toy_year()
for a, b in zip(mix, K):
    near(a, b, 0.003)
P.says(f"$K_1 = D(6{{,}}000) = 1{{,}}000 - 300 = {mix[0]:.0f}$ MW", f"$K_1 + K_2 = D(1{{,}}000) = {D(h2):.0f}$ MW, so $K_2 = {mix[1]:.0f}$ MW", f"$K_1 + K_2 + K_3 = D(10) = {D(h3):.1f}$ MW, so $K_3 = {mix[2]:.1f}$ MW")
energy = np.array([700 * 6000 + (700 + 562) / 2 * 2760, 250 * (1000 + 6000) / 2, 49.5 * (10 + 1000) / 2, 0.5 * 10 / 2])
for a, b in zip(energy, E):
    near(a, b, 20)
near(energy.sum(), 562 * T + 438 * T / 2, 1e-6)
P.says("$0.5 \\cdot 10/2 = 2.5$ MWh a year", f"Base produces {energy[0]:,.0f} MWh, {100 * energy[0] / (700 * T):.0f}% of what 700 MW can produce in a year. Mid reaches {100 * energy[1] / (250 * T):.0f}%, and Peaker {100 * energy[2] / (49.5 * T):.0f}%")
fixed_cost, running = FIX @ mix / 1e6, (RUN @ energy[:3] + V * energy[3]) / 1e6
near(fixed_cost + running, cost, 1e-3)
base_only = (339e3 * 1000 / 1e6, 10 * energy.sum() / 1e6)
P.says(f"| Fixed cost | {base_only[0]:.1f} | {fixed_cost:.1f} |", f"| Running cost and lost load | {base_only[1]:.1f} | {running:.1f} |", f"| Cost of the year | {sum(base_only):.1f} | {fixed_cost + running:.1f} |")
save = sum(base_only) - cost
P.says(f"The mix spends {base_only[0] - fixed_cost:.1f} million dollars less on plants and {running - base_only[1]:.1f} million more on running them. Each year it saves {save:.1f} million, or {100 * save / sum(base_only):.0f}%")
P.says("so $D(6{,}000)$ becomes 800, $D(1{,}000)$ becomes 1,050 and $D(10)$ becomes 1,099.5 MW")          # the smelter
hourly = np.array([D(h + 0.5) for h in range(T)])
near(slices(hourly + 100, 0.05)[1][0] - slices(hourly, 0.05)[1][0], 100, 0.11)
near(np.abs(slices(hourly + 100, 0.05)[1][1:] - slices(hourly, 0.05)[1][1:]).max(), 0, 0.11)

P.says("The last 0.5 MW, in at most 10 hours", "The mix of the toy year was 700 MW of Base, 250 MW of Mid and 49.5 MW of Peaker", "compare it with 700, 250 and 49.5 MW", "The load that is not served would be a triangle 0.5 MW high and 10 hours wide")
P.says("A megawatt needed in more than 6,000 hours should come from Base, one needed in 1,000 to 6,000 hours from Mid, and one needed in 10 to 1,000 hours from Peaker", "It falls from the peak of 1,000 MW to 562 MW", "swings between 562 and 1,000 MW")

# ---- Mid at 60 and the table behind the lab
def toy(fix=FIX, run=RUN, v=V):
    c, k, _ = toy_year(fix=np.array(fix, float), run=np.array(run, float), v=v)
    return c, k
c60, k60 = toy(run=[10, 60, 100])
P.says(f"the breakeven hours move from 6,000 to {meet(339e3, 10, 159e3, 60):,.0f} and from 1,000 to {meet(159e3, 60, 99e3, 100):,.0f}. Mid loses slices at both ends, {k60[0] - 700:.0f} MW to Base and {k60[2] - 49.5:.0f} MW to Peaker")
def tr(what, hours, k, c):
    digits = lambda v: f"{v:,.1f}".rstrip("0").rstrip(".")
    P.says(f"<tr><td>{what}</td><td>{hours}</td><td>{', '.join(digits(round(v, 1)) for v in k[:3])} MW</td><td>${c:.1f} million</td></tr>")
tr("Nothing, the toy year", "6,000, 1,000, 10", K, cost)
tr("Mid runs at $60/MWh", "3,600, 1,500, 10", k60, c60)
c, k = toy(run=[10, 77.5, 100])
near(meet(339e3, 10, 159e3, 77.5), hb, 1e-9), near(meet(159e3, 77.5, 99e3, 100), hb, 1e-9)
tr("Mid runs at $77.50/MWh", f"{hb:,.0f}, 10", [k[0], 0, k[1] + k[2]], c)
c, k = toy(v=42000)
tr("Lost load costs $42,000/MWh", f"6,000, 1,000, {meet(99e3, 100, 0, 42000):.2f}", k, c)
c, k = toy(fix=[99e3, 159e3, 99e3])
near(k[1] + k[2], 0, 0.02)
tr("Base has a fixed cost of $99,000", f"{meet(99e3, 10, 0, V):.2f}", [k[0], 0, 0], c)

# ---- the island in 2025: the method, slice by slice, the linear program and the dispatch
assert len(year) == T
best, k25 = slices(year)
lp, klp = program(year)
near(best, lp, 1e-4), near(k25[0], klp[0], 1e-3), near(k25[1] + k25[2], klp[1] + klp[2], 1e-3)
assert list(k25) == [566, 194, 229, 11]
c25, out, left = dispatch(k25[:3], year)
near(c25, best, 1e-9), near(left.sum(), 41)
tr("The island's load in 2025", "6,000, 1,000, 10", k25, best)
near((year > 760).sum(), 1000), near(one(1, 1000), 199000), near(one(2, 1000), 199000), near(dispatch([566, 195, 228], year)[0], best, 1e-9)
P.says("The slice from 760 to 761 MW is needed in exactly 1,000 hours and costs \\$199,000 both from Mid and from Peaker. So 195 MW of Mid with 228 MW of Peaker is")
outs = re.findall(r"```\{\.cx-out\}\n(.*?)```", P.raw, re.S)
assert len(outs) == 3
rows = dict((r[:11].strip(), [float(x) for x in r[11:].split()]) for r in outs[0].splitlines()[2:])
for n, a, b in zip(["Base", "Mid", "Peaker", "Not served"], [*mix, 0.5], k25):
    near(rows[n][0], a, 0.05), near(rows[n][1], b, 0.05)
for mw, c in zip([k25[:3], mix, [1000, 0, 0], [400, 300, 200]], re.findall(r"^([\d.]+) million", outs[1], re.M)):
    near(float(c), dispatch(mw, year)[0], 0.05)
moves = sorted(round((dispatch([k25[i] - (i == a) + (i == b) for i in range(3)], year)[0] - best) * 1e6) for a, b in itertools.permutations(range(4), 2))
assert [int(x) for x in re.findall(r"^\$(\d+) more", outs[1], re.M)] == moves[:3] and moves[0] == 0 and moves[1] > 0
for row in outs[2].splitlines()[1:]:
    m, *k = [float(x) for x in re.findall(r"[\d.]+", row)]
    kk = slices(year, run=np.array([10, m, 100]))[1]
    for a, b in zip(k, kk):
        near(a, b, 0.5)

P.says("In the toy year the load exceeds 950 MW for 1,000 hours, but in 2025 it exceeds only 760 MW for that long. The slices above this level go to Peaker, more than four times as many as before")
near(order[1000], 760), near(D(1000), 950)
assert k25[0] < mix[0] and 4 < k25[2] / mix[2] < 5

# ---- error analysis
P.says("3. The load exceeds 700 MW for 6,000 hours, so Base is 700 MW. 4. The load exceeds 950 MW for 1,000 hours, so Mid is 250 MW", "Peaker is 49.5 MW, and up to 0.5 MW is not served in at most 10 hours", "99,000 / 9,900 = 10 hours", f"Per megawatt that costs \\${one(2, 5):,.0f} with Peaker and \\${5 * V:,.0f} without it", "180,000 / 30 = 6,000 hours", "60,000 / 60 = 1,000 hours")

# ---- a carbon price of 50 $/t
rate = np.array([0, 0.37, 0.55])
run = RUN + 50 * rate
g1, g2, g3 = meet(FIX[0], run[0], FIX[1], run[1]), meet(FIX[1], run[1], FIX[2], run[2]), meet(FIX[2], run[2], 0, V)
cc, kc, ec = toy_year(run=run)
new = np.array([D(g1), D(g2) - D(g1), D(g3) - D(g2)])
for a, b in zip(new, kc):
    near(a, b, 0.003)
e_new = np.array([0, new[1] * (g1 + g2) / 2, new[2] * (g2 + g3) / 2])
near(e_new[1], ec[1], 10), near(e_new[2], ec[2], 10)
before, after = rate @ energy[:3], rate @ e_new
P.answers("p-carbon", [g1, g2, new[1], 100 * (1 - after / before)])
P.says(f"$40 + 50 \\cdot 0.37 = {run[1]:.1f}$ and $100 + 50 \\cdot 0.55 = {run[2]:.1f}$", f"$180{{,}}000/{run[1] - 10:.1f} = {g1:,.0f}$, $60{{,}}000/{run[2] - run[1]:.0f} = {g2:.0f}$ and $99{{,}}000/{V - run[2]:,.1f} = {g3:.2f}$")
P.says(f"$D({g1:,.0f}) = {D(g1):.1f}$, $D({g2:.0f}) = {D(g2):.1f}$ and $D({g3:.2f}) = {D(g3):.1f}$ MW. The mix is {new[0]:.1f} MW of Base, {new[1]:.1f} MW of Mid and {new[2]:.1f} MW of Peaker")
P.says(f"Mid loses {250 - new[1]:.1f} MW, and Peaker only {49.5 - new[2]:.1f} MW", f"grows from 30 to {run[1] - run[0]:.1f} dollars", f"grows from 60 to {run[2] - run[1]:.0f}")
P.says(f"$250 \\cdot 3{{,}}500 = {energy[1]:,.0f}$ MWh", f"$49.5 \\cdot 505 = {energy[2]:,.0f}$ MWh", f"Together they emit {round(before, -2):,.0f} t", f"they produce {round(e_new[1], -2):,.0f} and {round(e_new[2], -2):,.0f} MWh and emit {round(after, -2):,.0f} t, {100 * (1 - after / before):.0f}% less")
gain = (new[0] * g1 + (new[0] + 562) / 2 * (T - g1)) - energy[0]
near(gain, energy[1] + energy[2] - e_new[1] - e_new[2], 2)
P.says(f"the island builds {new[0] - 700:.1f} MW more of Base. This capacity produces {round(gain, -3):,.0f} MWh that came from Mid and Peaker before")

# ---- what the method leaves out
step = np.abs(np.diff(year)).max()
P.says(f"In 2025 the load never changes by more than {step:.0f} MW from one hour to the next")
assert max(np.abs(np.diff(p)).max() for p in out) <= step
for limit in (100, 81):
    near(program(year, ramp=limit)[0], best, 1e-4)
slow, k10 = program(year, ramp=10)
near(k25[0] - k10[0], 5, 0.05), near(k10[1] + k10[2] - k25[1] - k25[2], 5, 0.05), near(k10[2], 228.5, 0.55)          # the tied slice may come from Mid or from the Peaker
P.says(f"then moves {k25[0] - k10[0]:.0f} MW from Base to Mid, and the year costs {slow:.1f} instead of {best:.1f} million dollars")
stored, kb = program(year, battery=True)
assert stored < best - 0.05 and kb[2] < 229 - 5 and abs(kb[1] - 194) < 4 and abs(kb[0] - 566) < 2          # a battery takes its place from the Peaker first

# ---- the report on wind
cf = 0.338
near(data["wind"].mean(), cf, 5e-4), near(data["solar"].mean(), 0.24, 5e-4)
P.says(f"{100 * data['wind'].mean():.1f}% for wind and {100 * data['solar'].mean():.1f}% for solar")
wind, base = 138e3 / (cf * T), lcoe(0, 7884)
farm = 100 * 7884 / (cf * T)
claim = 100 * 7884 * (base - wind) / 1e6
near(claim, (100 * one(0, 7884) - farm * 138e3) / 1e6, 1e-9)
P.answers("p-wind-report", [wind, claim])
P.says(f"Check the four numbers \\${wind:.1f}, \\${base:.1f}, {farm:.0f} MW and \\${claim:.0f} million")
P.says(f"its levelized cost is \\${wind:.1f}/MWh. Base costs \\${base:.1f}/MWh at 90%. A wind farm of {farm:.0f} MW", f"it saves \\${claim:.0f} million a year", f"$138{{,}}000/(0.338 \\cdot 8{{,}}760) = {wind:.1f}$", f"$339{{,}}000/7{{,}}884 + 10 = {base:.1f}$")
P.says(f"$100 \\cdot 7{{,}}884 = {100 * 7884:,}$ MWh, and one megawatt of wind {cf * T:,.0f} MWh, which gives {farm:.0f} MW", f"$788{{,}}400 \\cdot ({base:.1f} - {wind:.1f}) = {claim:.1f}$ million dollars")
top = np.flatnonzero(year >= np.sort(year)[-12])
assert len(top) == 12               # no thirteenth hour shares the load of the twelfth
w, s = data["wind"][top], data["solar"][top]
P.says(f"In the twelve hours of 2025 with the highest load, one megawatt of wind produced {w.mean():.3f} MW on average and {w.min():.3f} MW in the worst of them")
P.says(f"266 MW of wind would produce {266 * w.mean():.0f} MW on average and {266 * w.min():.0f} MW in the worst hour", f"a megawatt of solar produced {s.mean():.3f} MW on average and a megawatt of wind {w.mean():.3f} MW")
assert all(5 <= (i // 24) // 30 <= 8 and 12 <= i % 24 <= 18 for i in top), "summer afternoons"


def exact(demand):
    """least cost of a year whose loads are no whole megawatts: every step of the sorted load is one slice"""
    o = np.sort(demand)
    return np.sum(lowest(T - np.arange(T))[1] * np.diff(o, prepend=0)) / 1e6


for f, name, mw, change in [(138e3, "wind", 266, None), (138e3, "wind", 100, None), (71e3, "solar", 100, None)]:
    rest = year - mw * data[name]
    assert rest.min() > 0
    near(exact(rest), program(rest)[0], 1e-3)
total = exact(year - 266 * data["wind"]) + 266 * 138e3 / 1e6
P.says(f"With 266 MW of wind the year costs {total:.1f} million dollars, {total - best:.1f} million more than without it")
o = np.sort(year - 266 * data["wind"])[::-1]
P.says(f"The other plants together shrink by about {round(989 - o[10], -1):.0f} MW, half of what the report removes")
near(989, np.sort(year)[::-1][10])

# ---- the residual load: the page's own code after its cells
scope, printed = {}, io.StringIO()
cells = re.findall(r"::: \{\.cx-py[^}]*\}\n```\{\.python\}\n(.*?)```", P.raw, re.S)
assert len(cells) == 3
with contextlib.redirect_stdout(io.StringIO()):
    for code in cells:
        exec(code, scope)
code = re.search(r"\{#p-residual\}.*?```\{?\.?python\}?\n(.*?)```", P.raw, re.S).group(1)
with contextlib.redirect_stdout(printed):
    exec(code, scope)
said = re.findall(r"(-?[\d.]+) million \$, worth \$([\d.]+)/MWh", printed.getvalue())
assert len(said) == 2, printed.getvalue()
worth, change = {}, {}
for (name, f), (a, b) in zip([("wind", 138e3), ("solar", 71e3)], said):
    rest = year - 100 * data[name]
    change[name], worth[name] = exact(rest) + 100 * f / 1e6 - best, (best - exact(rest)) * 1e6 / (100 * data[name].sum())
    near(float(a), change[name], 0.006), near(float(b), worth[name], 0.06)
sun = 71e3 / (0.24 * T)
P.answers("p-residual", [change["wind"], change["solar"]])
P.says(f"The wind farm raises the cost of the year by {change['wind']:.2f} million dollars, and the solar farm lowers it by {-change['solar']:.2f} million", f"wind is worth \\${worth['wind']:.1f} to the island, less than the \\${wind:.1f} it costs", f"solar is worth \\${worth['solar']:.1f}, more than twice its cost of \\${sun:.1f}", f"\\${wind:.1f}/MWh for wind and \\${sun:.1f}/MWh for solar")
assert worth["solar"] > 2 * sun
peak = {n: 229 - scope["least_cost_mix"](year - 100 * data[n])[2] for n in ("wind", "solar")}
P.says(f"The solar farm replaces {peak['solar']:.0f} MW of Peaker, the wind farm hardly any")
assert abs(peak["wind"]) < 1.1
rest = year - 500 * data["solar"]
assert rest.min() > 0
P.says(f"With 500 MW of solar a megawatt-hour is worth \\${(best - exact(rest)) * 1e6 / (500 * data['solar'].sum()):.1f} on average")

# ---- a technology that is never built
c_out = 10 + 180e3 * 90 / 240e3
low, high = meet(240e3, 25, 159e3, 40), meet(339e3, 10, 240e3, 25)
P.answers("p-never", [c_out, 240e3 / 90, low, high])
P.says(f"$10 + 180{{,}}000 \\cdot 90/240{{,}}000 = {c_out:.1f}$", f"$240{{,}}000/90 = {240e3 / 90:,.0f}$ hours", f"$81{{,}}000/15 = {low:,.0f}$ hours", f"$99{{,}}000/15 = {high:,.0f}$ hours", f"the slices from {D(high):.0f} to {D(low):.0f} MW")
h = np.arange(1, T + 1)
four = np.array([339e3 + 10 * h, 240e3 + 25 * h, 159e3 + 40 * h, 99e3 + 100 * h])
assert set(h[four.argmin(axis=0) == 1].tolist()) >= set(range(5401, 6600)) and h[four.argmin(axis=0) == 1].min() >= 5400 and h[four.argmin(axis=0) == 1].max() <= 6600
rng = np.random.default_rng(3)
for _ in range(4000):               # (a) and (b): the three ways to say it agree
    c = np.sort(rng.uniform(0, 150, 3))
    f = np.sort(rng.uniform(20, 400, 3))[::-1]
    a, b = meet(f[0], c[0], f[1], c[1]), meet(f[1], c[1], f[2], c[2])
    chord = ((c[2] - c[1]) * f[0] + (c[1] - c[0]) * f[2]) / (c[2] - c[0])
    x = (a + b) / 2
    assert (a > b) == (f[1] < chord) == (f[1] + c[1] * x < min(f[0] + c[0] * x, f[2] + c[2] * x))
for m, built in ((77, True), (78, False)):
    assert (toy(run=[10, m, 100])[1][1] > 0) == built

# ---- questions
v24 = 100 + 99e3 / 2.4
near(meet(99e3, 100, 0, v24), 2.4, 1e-9)
P.says(f"$100 + 99{{,}}000/2.4 = {v24:,.0f}$ dollars per megawatt-hour, four times the value used here")
near(v24 / V, 4, 0.2)
P.says(f"\\${1000 * sheet['fom'][0]:,.0f} for Base, \\${1000 * sheet['fom'][1]:,.0f} for Mid and \\${1000 * sheet['fom'][2]:,.0f} for Peaker")
r, n = 0.07, 20                    # two present values against F/h + c: a Peaker of 900 $/kW with fixed O&M 14 that runs 500 hours
d = np.array([(1 + r) ** -t for t in range(1, n + 1)])
crf = 1 / d.sum()
near((900e3 + (14e3 + 100 * 500) * d.sum()) / (500 * d.sum()), (900e3 * crf + 14e3) / 500 + 100, 1e-9)
P.says("here 6,000, 1,000 and 10")
P.done()
