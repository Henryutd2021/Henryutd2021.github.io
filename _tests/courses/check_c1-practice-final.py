"""Practice final of the first course: every number of the statements and of the solutions, computed from the data of each problem and, where there is a
second way, by a solver. The optimum, the prices and the multipliers are shown to be the only ones."""
import itertools
import re

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/practice-final")
exam, solutions = P.raw.split("{#solutions}")


def part(name, text=P.raw):
    return re.search(r"\{#%s\}(.*?)(?=\n#{2,3} |\n<details|\Z)" % name, text, re.S).group(1)


def least(objective, constraints, solver=cp.HIGHS):
    q = cp.Problem(objective, constraints)
    q.solve(solver=solver)
    assert q.status == "optimal", q.status
    return q.value


# ---- the frame: points and minutes of the problems and of their parts, in the exam and in the solutions
heads = re.findall(r'\.cx-prob data-kind="[a-z]+" data-min="(\d+)" data-points="(\d+)"( data-level="grad")? data-after="([\d, ]+)"\}\s*### .*?\{#(p-[a-z]+)\}', P.raw)
near(len(heads), 7)
near(sum(int(p) for m, p, g, a, i in heads if not g), 100)
minutes = sum(int(m) for m, p, g, a, i in heads if not g)
near(minutes, 120 - 6)
P.says("120 minutes in the classroom. The minutes printed with the problems leave six")
for m, p, g, a, i in heads:
    parts = [int(x) for x in re.findall(r"\((\d+)\s+points\)", part(i, exam))] or [4] * 5
    near(sum(parts), int(p))
folds = re.split(r"<details", solutions)[1:]
near(len(folds), 7)
for (m, p, g, a, i), fold in zip(heads, folds):
    assert "<small>%s points</small>" % p in fold
    steps = []
    for t, what, line in re.findall(r"\n\*(\d+)\s+points( for \([a-c]\)| for each question)?: (.*?)\*\n", fold, re.S):
        given = [sum(int(k) for k in x.split(" + ")) for x in re.findall(r"\((\d+(?: \+ \d+)*)\)", line)]
        near(sum(given), int(t))
        steps += [int(t)] * (5 if what == " for each question" else 1)
    assert steps == ([int(x) for x in re.findall(r"\((\d+)\s+points\)", part(i, exam))] or [4] * 5)
grad = [h for h in heads if h[2]][0]
assert grad[:2] == heads[0][:2]                               # it replaces problem 1 with the same points and minutes
P.says(f"Problem 7 replaces Problem 1. It has the same {grad[1]} points and the same {grad[0]} minutes")

# ---- problem 1
near(180_000 / 4_500, 40)
P.says("\\$180,000 a year", "At 4,500 MWh a year this is \\$40", f"4,500 · 0.8 = {4500*0.8:,.0f} MWh: 180,000 / 3,600 = {180_000/3_600:.0f}", "(a) \\$50/MWh", "by a quarter")
near(50 / 40, 1.25)


def small(cost_c):                                            # a system whose price is 53: A at 20 is full, B at 53 has room
    x = cp.Variable(3, nonneg=True)
    balance = cp.sum(x) >= 150
    least(cp.Minimize(20 * x[0] + 53 * x[1] + cost_c * x[2]), [balance, x[0] <= 100, x[1] <= 100, x[2] <= 40])
    return balance.dual_value, x.value[2]


near(62 - small(62)[0], 9)
assert small(62)[1] < 1e-6 and small(53.5)[1] < 1e-6 and small(52.5)[1] > 1
P.says("costs \\$62/MWh", "a reduced cost of 9", "worth 62 − 9 = \\$53")


def line(extra=0):                                            # reference bus with a plant at 40, a second bus with a plant at 30, bus 5 with the factor -0.25
    p = cp.Variable(2, nonneg=True)
    d = 60 + extra
    limit = 0.5 * p[1] + 0.25 * d <= 30
    return least(cp.Minimize(40 * p[0] + 30 * p[1]), [cp.sum(p) == d, limit]), limit.dual_value


base, mu = line()
near(mu, 20)
near(line(1)[0] - base, 40 - 20 * -0.25)
P.says("price at the reference bus is \\$40/MWh", "its multiplier is \\$20", "is −0.25", "40 − 20 · (−0.25) = 45", "(c) \\$45/MWh")

H = np.array([[4, 6], [6, 6]])
near(np.array([1, -1]) @ H @ np.array([1, -1]), -2)
assert np.linalg.eigvalsh(H)[0] < 0
f = lambda v: 0.5 * v @ H @ v
assert f(np.array([0.1, -0.1])) < 0 and f(np.array([-0.1, 0.1])) < 0 and f(np.array([0.1, 0])) > 0 and f(np.array([0, 0.1])) > 0
P.says("\\begin{pmatrix} 4 & 6 \\\\ 6 & 6 \\end{pmatrix}", "4 − 2 · 6 + 6 = −2")


def unit(low):                                                # a unit with the marginal cost 24 + 0.2 P, which is 34 at 50 MW
    x = cp.Variable()
    limit = x >= low
    return least(cp.Minimize(24 * x + 0.1 * cp.square(x) - 31 * x), [limit], cp.CLARABEL), limit.dual_value, x.value


near(24 + 0.2 * 50, 34)
v, mu, x = unit(50)
near(mu, 3, 1e-4), near(x, 50, 1e-4), near((v - unit(49.99)[0]) / 0.01, 3, 5e-3)
P.says("\\$31/MWh. A unit is running and must produce at least 50 MW. At 50 MW its marginal cost is \\$34/MWh", "34 − 31 = 3", "(e) \\$3/MWh")

# ---- problem 2
C = lambda i, p: ((12, 18)[i] * p + 0.05 * p * p)
M = lambda i, p: (12, 18)[i] + 0.1 * p


def dispatch(limit=None):
    p = cp.Variable(2, nonneg=True)
    con = [cp.sum(p) >= 260] + ([p[0] <= limit] if limit else [])
    v = least(cp.Minimize(np.array([12, 18]) @ p + 0.05 * cp.sum_squares(p)), con, cp.CLARABEL)
    return v, p.value, [k.dual_value for k in con]


v0, p, (lam,) = dispatch()
near(p[0], 160, 1e-3), near(p[1], 100, 1e-3), near(lam, 28, 1e-3), near(M(0, 160), M(1, 100)), near(M(0, 160), 28)
P.says("a load of 260 MW", "$P_1 = P_2 + 60$", "160 MW from unit 1 and 100 MW from unit 2", "12 + 16 = \\$28/MWh")
v1, p, (lam, mu) = dispatch(110)
near(p[0], 110, 1e-3), near(p[1], 150, 1e-3), near(lam, 33, 1e-3), near(mu, 10, 1e-3), near(M(1, 150), 33), near(M(0, 110), 23)
near(v1 - dispatch(110.01)[0], 0.1, 1e-3)
P.says("allows only 110 MW", "Unit 1 produces 110 MW and unit 2 the other 150 MW", "18 + 15 = \\$33/MWh", "12 + 11 = \\$23/MWh", "33 − 23 = 10")
surplus = [33 * q - C(i, q) for i, q in enumerate((110, 150))]
P.says(f"110 · 33 = \\${110*33:,}", f"12 · 110 + 0.05 · 110² = \\${C(0, 110):,.0f}", f"Its surplus is \\${surplus[0]:,.0f}", f"150 · 33 = \\${150*33:,}", f"18 · 150 + 0.05 · 150² = \\${C(1, 150):,.0f}", f"Its surplus is \\${surplus[1]:,.0f}")
grid = np.linspace(0, 400, 40_001)
near(max(33 * grid - C(1, grid)), surplus[1], 1e-6), near(max(33 * q - C(0, q) for q in grid if q <= 110), surplus[0], 1e-6)
near(0.5 * 150 * (33 - 18), surplus[1])
P.says(f"½ · 150 · (33 − 18) = \\${surplus[1]:,.0f}", "2 MW with a running cost of \\$25/MWh", "offer its running cost, \\$25/MWh", "here about \\$33")
gain = lambda offer, price: 2 * (price - 25) if offer <= price else 0
for price in (18, 24, 26, 33, 60):                            # no other offer earns more than the cost, at any price
    assert all(gain(25, price) >= gain(offer, price) for offer in range(0, 80))

# ---- problem 3
prices = np.array([20, 36, 60, 90])


def quarry(hours=(0, 1, 2, 3), turbine4=3, crew=0, relaxed=False):
    pump, turbine = cp.Variable(4, nonneg=True), cp.Variable(4, nonneg=True)
    lake = cp.cumsum(0.75 * pump - turbine)
    con = [lake >= 0, lake[3] == 0, pump <= 3, turbine <= 3, turbine[3] <= turbine4] + [pump[t] + turbine[t] == 0 for t in range(4) if t not in hours]
    pay = crew * (cp.sum(pump + turbine) / 3 if relaxed else len(hours))
    v = least(cp.Maximize(prices @ (turbine - pump) - pay), con)
    return v, pump.value, turbine.value


v, pump, turbine = quarry()
near(v, 192, 1e-6)
assert np.allclose(pump, [3, 3, 0, 0], atol=1e-6) and np.allclose(turbine, [0, 0, 1.5, 3], atol=1e-6)
P.says("up to 3 MW, and the turbine delivers up to 3 MW", "adds 0.75 MWh to the lake, and the turbine delivers all that it takes out", "| Price, \\$/MWh | 20 | 36 | 60 | 90 |", "0.75 · 60 = \\$45", f"The 6 MWh return {6*0.75} MWh", f"3 · 90 + 1.5 · 60 − 3 · 20 − 3 · 36 = \\${3*90 + 1.5*60 - 3*20 - 3*36:.0f}")
lake = np.cumsum(0.75 * pump - turbine)
P.says("The lake holds 2.25, 4.5 and 3 MWh")
for got, want in zip(lake, (2.25, 4.5, 3, 0)):
    near(got, want, 1e-6)
bound = lambda value: 3 * sum(max(0.75 * value - q, 0) + max(q - value, 0) for q in prices)
near(bound(60), 192)                                          # the value 60 proves the schedule, and no other value does
assert all(bound(w) > 192 + 1e-6 for w in np.arange(0, 121, 0.5) if w != 60)
reserve, pump, turbine = quarry(turbine4=2)
near(192 - reserve, 30, 1e-6), near(turbine[3], 2, 1e-6), near(turbine[2], 2.5, 1e-6)
P.says("1 MW of reserve in hour 4", "The turbine delivers 2 MWh in hour 4", "\\$60 instead of \\$90", "costs the owner \\$30")
plans = {h: quarry(h, crew=24)[0] for k in range(5) for h in itertools.combinations(range(4), k)}
order = sorted(plans.items(), key=lambda q: -q[1])
near(plans[0, 1, 2, 3], 96, 1e-6), near(order[0][1], 102, 1e-6)
assert order[0][0] == (0, 1, 3) and [h for h, w in order if w > 96 + 1e-6] == [(0, 1, 3)]
v, pump, turbine = quarry((0, 1, 3))
assert np.allclose(pump, [3, 1, 0, 0], atol=1e-6) and np.allclose(turbine, [0, 0, 0, 3], atol=1e-6)
P.says("The crew costs \\$24 an hour", f"192 − 4 · 24 = \\${192 - 4*24}", f"1.5 · 60 − 2 · 36 = \\${1.5*60 - 2*36:.0f}", f"270 − 60 − 36 − 3 · 24 = \\${270 - 60 - 36 - 3*24}")
near(1.5 / 0.75, 2)
near(quarry(crew=24, relaxed=True)[0], 118, 1e-6)
P.says("Its best profit is \\$118", "no schedule earns more", f"at most \\${118 - 102} below", "6 · 0.75 = 4.5 = 1.5 + 3 in (a), and 4 · 0.75 = 3 in (d)")
draw = re.search(r'id="fig-final-day">(.*?)</svg>', P.raw, re.S).group(1)
step = re.search(r'class="ln cx thick" d="M([\d.]+) ([\d.]+)H[\d.]+V([\d.]+)H[\d.]+V([\d.]+)H[\d.]+V([\d.]+)H', draw)
ys, dash = [float(step.group(k)) for k in (2, 3, 4, 5)], [float(k) for k in re.findall(r'M[\d.]+ ([\d.]+)H', re.search(r'<path class="ln ink thin dash".*', draw).group(0))]
unit_y = (ys[0] - ys[3]) / 70
for q, y in zip(prices, ys):
    near(y, ys[0] - unit_y * (q - 20), 0.11)
near(dash[0], ys[2], 0.11), near(dash[1], ys[0] - unit_y * 25, 0.11)

# ---- problem 4
fixed, run, co2 = np.array([140_000, 40_000]), np.array([20, 60]), np.array([0.9, 0.4])
load, hours = np.array([500, 400, 250]), np.array([1_000, 3_000, 4_760])
near(hours.sum(), 8_760)


def plan(limit=None, built=None):
    K, E = cp.Variable(2, nonneg=True), cp.Variable((2, 3), nonneg=True)
    balance = cp.sum(E, axis=0) >= load
    con = [balance, E[0] <= K[0], E[1] <= K[1]] + ([K == built] if built is not None else [])
    tonnes = cp.sum(cp.multiply(np.outer(co2, hours), E))
    if limit:
        con.append(tonnes <= limit)
    v = least(cp.Minimize(fixed @ K + cp.sum(cp.multiply(np.outer(run, hours), E))), con)
    return v, K.value, balance.dual_value / hours, tonnes.value, con[-1].dual_value if limit else None


P.says("| Coal | 140,000 | 20 | 0.9 |", "| Gas | 40,000 | 60 | 0.4 |", "500 MW for 1,000 hours of the year, 400 MW for 3,000 hours and 250 MW for the other 4,760 hours")
even = (fixed[0] - fixed[1]) / (run[1] - run[0])
P.says(f"costs \\${fixed[0] - fixed[1]:,} a year more", f"100,000 / 40 = {even:,.0f} hours", "The next 150 MW are needed for 4,000 hours and the lowest 250 MW all year", "400 MW of coal and 100 MW of gas")
v, K, lam, tonnes, _ = plan()
near(K[0], 400, 1e-4), near(K[1], 100, 1e-4), near(tonnes, 2_551_000, 1e-2)
assert np.allclose(lam, (100, 40, 20))
y, m = cp.Variable(3, nonneg=True), cp.Variable((2, 3), nonneg=True)
dual = [y - m[i] <= run[i] * hours for i in (0, 1)] + [cp.sum(m[i]) <= fixed[i] for i in (0, 1)] + [load @ y >= v - 1e-6]
for t, want in enumerate((100, 40, 20)):                      # the only prices
    for sense in (cp.Minimize, cp.Maximize):
        near(least(sense(y[t] / hours[t]), dual), want, 1e-4)
earn = lambda lam: [float((np.maximum(lam - run[i], 0) * hours).sum()) for i in (0, 1)]
near(earn(np.array([100, 40, 20]))[0], 140_000), near(earn(np.array([100, 40, 20]))[1], 40_000)
P.says("| 250 MW | 4,760 | \\$20/MWh |", "| 500 MW | 1,000 | \\$100/MWh | zero profit of gas: 1,000 · (100 − 60) = 40,000 |", "| 400 MW | 3,000 | \\$40/MWh | zero profit of coal: 1,000 · 80 + 3,000 · 20 = 140,000 |", "1,000 · 80 = \\$80,000 of its \\$140,000, and the other \\$60,000", "3,000 hours at 400 MW, \\$20 in each")
near(60_000 / 3_000, 20)
capped = earn(np.minimum([100, 40, 20], 80))
P.says("A price cap of \\$80/MWh", f"1,000 · 20 = \\${capped[1]:,.0f} of its \\$40,000", f"1,000 · 60 + 3,000 · 20 = \\${capped[0]:,.0f} of its \\$140,000", "Both fall \\$20,000 short", "1,000 · (100 − 80) dollars")
near(140_000 - capped[0], 20_000), near(40_000 - capped[1], 20_000)
v2, K2, _, _, tau = plan(2_451_000)
near(K2[0], 350, 1e-3), near(K2[1], 150, 1e-3), near(v2 - v, 3_000_000, 1e-2), near(tau, 30, 1e-5)
near(plan(2_450_999)[0] - v2, 30, 1e-3), near(v2 - plan(2_451_001)[0], 30, 1e-3)
coal, gas = 140_000 + 4_000 * 20, 40_000 + 4_000 * 60
P.says("emits 2,551,000 t a year, and the limit is 100,000 t lower", f"140,000 + 4,000 · 20 = \\${coal:,} a year, and one of gas 40,000 + 4,000 · 60 = \\${gas:,}", f"The change costs \\${gas - coal:,} and saves 4,000 · 0.5 = {4000*0.5:,.0f} t", "100,000 / 2,000 = 50 MW", "350 MW of coal and 150 MW of gas", f"50 · 60,000 = \\${50*60000:,} a year", "60,000 / 2,000 = \\$30/t")
old, _, _, _, tau = plan(2_451_000, built=[400, 100])
near(tau, 80, 1e-5), near(old - v, 80 * 100_000, 1e-2)
P.says("at an extra \\$40/MWh and save 0.5 t/MWh, which is \\$80/t", f"8,760 · 40 − 100,000 = \\${8760*40 - 100000:,} more and saves {8760*0.5:,.0f} t, about \\${(8760*40 - 100000)/(8760*0.5):.0f}/t")

# ---- problem 5
need, chance = np.array([90, 40]), np.array([0.4, 0.6])
near(120 - 30, 90), near(120 - 80, 40)
cost = lambda x, w=chance: 40 * x + float(w @ (100 * np.maximum(need - x, 0) - 20 * np.maximum(x - need, 0)))
P.says("120 MWh tonight", "30 MWh with probability 0.4 and 80 MWh with probability 0.6", "at \\$40/MWh. At night every missing megawatt-hour costs \\$100, and every megawatt-hour left over is sold for \\$20")
P.says(f"40 · 40 + 0.4 · 50 · 100 = \\${cost(40):,.0f}", f"90 · 40 − 0.6 · 50 · 20 = \\${cost(90):,.0f}")
rp = min(cost(x) for x in np.arange(0, 121, 0.5))
near(rp, 3_000), near(sum(abs(cost(x) - rp) < 1e-9 for x in np.arange(0, 121, 0.5)), 1)
x, short, left = cp.Variable(nonneg=True), cp.Variable(2, nonneg=True), cp.Variable(2, nonneg=True)
near(least(cp.Minimize(40 * x + chance @ (100 * short - 20 * left)), [x + short - left == need]), 3_000, 1e-6), near(x.value, 90, 1e-5)
near(cost(61) - cost(60), 40 - 40 - 12), near(cost(20) - cost(21), 60), near(cost(101) - cost(100), 20)
P.says("40 − 40 − 12 = −\\$12", "falls by 100 − 40 = \\$60", "rises by 40 − 20 = \\$20")
mean = float(chance @ need)
eev, ws = cost(mean), float(chance @ (40 * need))
P.says(f"0.4 · 90 + 0.6 · 40 = {mean:.0f} MWh", f"60 · 40 + 0.4 · 30 · 100 − 0.6 · 20 · 20 = 2,400 + 1,200 − 240 = \\${eev:,.0f}", f"3,360 − 3,000 = \\${eev - rp:.0f} a night")
P.says(f"0.4 · 90 · 40 + 0.6 · 40 · 40 = 1,440 + 960 = \\${ws:,.0f} on average", f"3,000 − 2,400 = \\${rp - ws:.0f} a night", "For \\$500 a night the depot can get a forecast", "2,400 ≤ 3,000 ≤ 3,360")
near(eev, 3_360), near(ws, 2_400)
assert ws <= rp <= eev and rp - ws > 500
for p, best in ((0.2, 40), (0.249, 40), (0.251, 90), (0.4, 90)):
    assert min(range(121), key=lambda x: cost(x, np.array([p, 1 - p]))) == best
near(cost(40, np.array([0.25, 0.75])), cost(90, np.array([0.25, 0.75])))
P.says("$100p + 20(1 - p) > 40$", "$p > 1/4$")
draw = re.search(r'id="fig-final-cost">(.*?)</svg>', P.raw, re.S).group(1)
curve = [tuple(map(float, q.split())) for q in re.search(r'class="ln cx thick" d="M([^"]+)"', draw).group(1).split("L")]
want = [(x, cost(x)) for x in (0, 40, 60, 90, 120)]
sx, sy = (curve[-1][0] - curve[0][0]) / 120, (curve[3][1] - curve[0][1]) / 3_000
for (a, b), (u, w) in zip(curve, want):
    near(a, curve[0][0] + sx * u, 0.11), near(b, curve[0][1] + sy * (6_000 - w), 0.11)

# ---- problem 6: the strong answer, one day of the greenhouse with a heat demand of 5 MW
def greenhouse(size, gas=27, price=(10,) * 8 + (50,) * 16):
    e, g = cp.Variable(24, nonneg=True), cp.Variable(24, nonneg=True)
    cap = e <= size
    return least(cp.Minimize(np.array(price) @ e + gas / 0.9 * cp.sum(g)), [e + g >= 5, cap]), cap.dual_value


near(27 / 0.9, 30), near(0.8 * 27 / 0.9, 24)
near(greenhouse(1)[0] - greenhouse(2)[0], 160, 1e-5)
near(greenhouse(1.5)[1].sum(), 160, 1e-5), near(greenhouse(1.5, gas=0.8 * 27)[1].sum(), 8 * 14, 1e-5)
rng = np.random.default_rng(27)
for q in rng.uniform(0, 60, 200):                             # the multiplier of the capacity falls by up to 6 when gas gets cheaper
    assert 0 <= max(30 - q, 0) - max(24 - q, 0) <= 6
near.count += 200
P.says("the price of gas, \\$27/MWh. At an efficiency of 0.9 heat from gas costs \\$30/MWh", "If gas is a fifth cheaper, heat from gas costs \\$24/MWh", "falls by up to \\$6", "\\$10/MWh for 8 hours and \\$50/MWh for 16 hours", f"8 · (30 − 10) = \\${8*20}", "the cost fell by \\$160")

# ---- problem 7: random programs in the form of the problem; the weighted cut is valid everywhere, exact at the trial plan, and the method ends
rng = np.random.default_rng(26)


def operate(A, a, b, c, x):
    y = cp.Variable(len(c), nonneg=True)
    row = A @ y >= b - a * x
    return least(cp.Minimize(c @ y), [row]), row.dual_value


for _ in range(6):
    A, a = np.hstack([rng.uniform(0, 1, (3, 2)), np.eye(3)]), rng.uniform(0.2, 1, 3)
    c, chances = rng.uniform(1, 5, 5), rng.dirichlet(np.ones(3))
    bs, F = rng.uniform(1, 9, (3, 3)), rng.uniform(0.3, 2)
    total = lambda x: sum(w * operate(A, a, b, c, x)[0] for w, b in zip(chances, bs))
    cuts, lower, upper, xk, seen = [], 0, np.inf, 0.0, 0
    for k in range(40):
        reply = [operate(A, a, b, c, xk) for b in bs]
        value, slope = sum(w * r[0] for w, r in zip(chances, reply)), sum(w * a @ r[1] for w, r in zip(chances, reply))
        for x in (0, 1, 3, 7):                                # the cut holds for every plan
            assert total(x) >= value - slope * (x - xk) - 1e-6
            near.count += 1
        upper = min(upper, F * xk + value)
        cuts.append((value, slope, xk))
        x, theta = cp.Variable(nonneg=True), cp.Variable(nonneg=True)
        lower = least(cp.Minimize(F * x + theta), [theta >= v - s * (x - z) for v, s, z in cuts])
        assert lower <= upper + 1e-6
        if upper - lower < 1e-6:
            break
        xk = float(x.value)
    near(lower, upper, 1e-6)
    near(upper, min(F * z + total(z) for z in np.append(np.linspace(0, 12, 25), xk)), 1e-6)
P.says("at most $K^N$ different cuts", "after at most $K^N + 1$ rounds")
P.done()
