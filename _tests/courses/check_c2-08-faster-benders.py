"""Numbers of session 8 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The toy system, the two seasons and the system in which one cut wins: a Benders loop of its own, with the operating problems and the master problems solved by
scipy and the proximal master problem by a search in one variable. The lab: its typical days from the data of the year, its fourteen runs with cvxpy (the lab
has an interior-point method of its own). Meridia: the programs of the page run as they stand there; the counts of the table, of the exercise and of the
questions come from the same functions, and every bound is compared with the least cost of the whole model."""
import contextlib
import io
import re
from types import SimpleNamespace

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import SITE, Page, near
from scipy.optimize import linprog, minimize_scalar

import meridia

P = Page("large-scale-optimization/08-faster-benders")
INF = float("inf")
money = lambda v: f"{v:,.0f}"


def operate(b, x):
    """least cost of block b under the plan x (a number) and one optimal dual solution: an extreme point, from the simplex method"""
    r = linprog(b.q, A_ub=-b.W, b_ub=-(b.h - b.T * x), method="highs-ds")
    d = linprog(-(b.h - b.T * x), A_ub=b.W.T, b_ub=b.q, method="highs-ds")
    near(r.fun, -d.fun, 1e-6)
    return r.fun, d.x


def benders(c, blocks, separate, rho=0.0, x=0.0, tol=1e-9, top=1000.0, start=()):
    """rows (plan, cost, lower bound, upper bound, value of the proximal master, model value at the next plan); cuts as (block or 0, slope, constant)"""
    cuts, best, center, log = list(start), INF, None, []
    G = len(blocks) if separate else 1
    model = lambda z: c * z + sum(max([0.0] + [s * z + k for g, s, k in cuts if g == i]) for i in range(G))
    while True:
        costs, duals = zip(*[operate(b, x) for b in blocks])
        cost = c * x + sum(costs)
        if cost < best:
            best, center = cost, x
        new = [(-(b.T @ p), b.h @ p) for b, p in zip(blocks, duals)]
        cuts += [(i, *n) for i, n in enumerate(new)] if separate else [(0, sum(n[0] for n in new), sum(n[1] for n in new))]
        A = [[s] + [-float(i == g) for i in range(G)] for g, s, k in cuts]
        r = linprog([c] + [1] * G, A_ub=A, b_ub=[-k for _, _, k in cuts], bounds=[(0, top)] + [(0, None)] * G, method="highs")
        nxt = r.x[0]
        if rho:
            nxt = minimize_scalar(lambda z: model(z) + rho / 2 * (z - center) ** 2, bounds=(0, top), method="bounded", options={"xatol": 1e-10}).x
        log.append((x, cost, r.fun, best, model(nxt) + rho / 2 * (nxt - center) ** 2, model(nxt)))
        if best - r.fun <= tol * abs(best):
            return log
        x = float(nxt)


# ------------------------------------------------------------------------------------- the two seasons: Example 8.1 and its figure
season = lambda d, w=0.5: SimpleNamespace(q=np.array([50 * w]), W=np.eye(1), T=np.array([1.0]), h=np.array([float(d)]))
two = [season(80), season(120)]
one_cut, both = benders(20, two, False), benders(20, two, True)
assert [round(r[0], 6) for r in one_cut] == [0, 100, 120] and [round(r[1]) for r in one_cut] == [5000, 2500, 2400] and [round(r[2]) for r in one_cut] == [2000, 2400, 2400]
assert [round(r[0], 6) for r in both] == [0, 120] and [round(r[2]) for r in both] == [2400, 2400]
F2 = lambda x: 20 * x + sum(operate(b, x)[0] for b in two)
near(min(F2(x) for x in range(0, 161)), 2400)
P.says("Capacity costs $20 per megawatt. The demand is 80 MW in season\\ 1 and 120 MW in season\\ 2, each with weight ½. A missing megawatt costs $50", "${Q_1(x) = 25 \\max(0,\\ 80 - x)}$", "${Q_2(x) = 25 \\max(0,\\ 120 - x)}$",
       f"the plan costs {money(one_cut[0][1])}. The cuts are ${{\\theta_1 \\ge 2,000 - 25x}}$ and ${{\\theta_2 \\ge 3,000 - 25x}}$", f"The cut $\\Theta \\ge 5,000 - 50x$ reaches zero at 100 MW. The single-cut master problem goes there and reports {money(one_cut[0][2])}. The plan costs {money(one_cut[1][1])}, because season 2 is short of 20 MW",
       f"$\\Theta \\ge 3,000 - 25x$ leads to 120 MW and the lower bound {money(one_cut[1][2])}", "With one cut a round, three plans are needed", f"goes there at once and reports {money(both[0][2])}. Two plans are enough", "needs the average demand, 100 MW")
sum1 = lambda x: 20 * x + max(0, 5000 - 50 * x)
X, Y = lambda x: 70 + (x - 40) * 4, lambda v: 250 - (v - 1800) * 0.115
draw = lambda f, xs, X, Y: [v for x in xs for v in (X(x), Y(f(x)))]


def drawn(fig, cls):
    body = re.search(rf'id="{fig}">(.*?)</svg>', P.raw, re.S).group(1)
    return [[float(n) for n in re.findall(r"[\d.]+", d)] for d in re.findall(rf'<path class="[^"]*{cls}[^"]*" d="([^"]+)"', body)], [(float(a), float(b)) for a, b in re.findall(rf'<circle class="dt {cls}" cx="([\d.]+)" cy="([\d.]+)"', body)]


assert np.allclose(drawn("fig-average", "ink")[0][0], draw(F2, (40, 80, 120, 160), X, Y), atol=0.06)
assert np.allclose(drawn("fig-average", "cx dash")[0][0], draw(sum1, (80, 100, 120), X, Y), atol=0.06)
assert np.allclose(drawn("fig-average", "cx")[1], [(X(100), Y(2000))]) and np.allclose(drawn("fig-average", "ink")[1], [(X(120), Y(2400))])
labels = lambda fig: re.findall(r"<text[^>]*>([^<]*)</text>", re.search(rf'id="{fig}">(.*?)</svg>', P.raw, re.S).group(1))
assert {f"{money(F2(120))} at 120 MW", "sum of both cuts:", f"{money(sum1(100))} at 100 MW"} <= set(labels("fig-average"))
for x in np.linspace(40, 160, 61):                                      # after round 1 the model with two cuts is the true cost, the sum of the cuts is the cost at the average demand
    near(20 * x + max(0, 2000 - 25 * x) + max(0, 3000 - 25 * x), F2(x), 1e-6), near(sum1(x), 20 * x + 50 * max(0, 100 - x), 1e-9)

# ------------------------------------------------------------------------------------- the system in which the single cut needs fewer rounds
mix = lambda d, old, a, b: SimpleNamespace(q=np.array([0, a, b]) / 2, W=np.array([[1.0, 1, 1], [-1, 0, 0], [0, -1, 0]]), T=np.array([0.0, 1, 0]), h=np.array([d, 0.0, -old]))
pair = [mix(40, 30, 20, 120), mix(90, 80, 40, 80)]
a, b = benders(35, pair, False), benders(35, pair, True)
assert [round(r[0], 4) for r in a] == [0, 29, 10] and [round(r[0], 4) for r in b] == [0, 50, 15, 10]
near(a[-1][3], 2250), near(b[-1][3], 2250), near(a[0][2], 1015, 1e-6), near(b[0][2], 1750, 1e-6)
P.says("New capacity costs $35 per megawatt and nothing to run", "In the first season 40 MW are needed, and old plants can supply 30 MW at $20/MWh. In the second season 90 MW are needed, and old plants can supply 80 MW at $40/MWh", "at $120/MWh in the first season and at $80/MWh in the second",
       "one cut a round prices 0, 29 and 10 MW. With a cut for each season it prices 0, 50, 15 and 10 MW. The optimal plan is 10 MW, with a cost of $2,250", "the higher one, 1,750 compared with 1,015")

# ------------------------------------------------------------------------------------- the toy system of session 7: Example 8.2, its figure, the flawed answer, Exercise 8.1
toy = SimpleNamespace(q=np.array([10.0, 40]), W=np.array([[1.0, 1], [-1, 0], [0, -1]]), T=np.array([0.0, 1, 0]), h=np.array([90.0, 0, -60]))
F = lambda x: 25 * x + operate(toy, x)[0]
M = lambda x: 25 * x + max(0, 3600 - 30 * x)
least = min(F(x) for x in range(30, 161))
near(least, 3150), near(F(90), 3150), near(F(30), 3450)


def proximal(rho, center):
    x = minimize_scalar(lambda z: M(z) + rho / 2 * (z - center) ** 2, bounds=(30, 400), method="bounded", options={"xatol": 1e-11}).x
    return x, M(x), M(x) + rho / 2 * (x - center) ** 2


plain = linprog([25, 1], A_ub=[[-30, -1]], b_ub=[-3600], bounds=[(30, None), (0, None)], method="highs")
near(plain.x[0], 120), near(plain.fun, 3000)
x, two_values, value = proximal(0.1, 30)
near(x, 80, 1e-4), near(two_values, 3200, 1e-3), near(value, 3325, 1e-3), near(F(80), 3200), near(operate(toy, 80)[0], 1200), near(F(120) - M(120), 900)
assert two_values > least and value > least and value > F(80)
P.says("In session 7 the master jumped from 30 to 120 MW", "at 120 MW the model was $900 too low", "new capacity costs $25 per megawatt and runs at $10/MWh, an old plant has 60 MW at $40/MWh, and the demand is 90 MW", "the center is $\\hat x = 30$ with a cost of 3,450",
       "until the estimate is zero: $x = 120$, value 3,000", "${3,600 - 5x + 0.05\\,(x - 30)^2}$", "${x^+ = 30 + 5/0.1 = 80}$, where $\\theta^+ = 1,200$", "$c^\\top x^+ + \\theta^+ = 2,000 + 1,200 = 3,200$", "$0.05 \\cdot 50^2 = 125$, so the proximal master problem has the value 3,325",
       "Operation at 80 MW costs $800 + 400 = 1,200$. The plan costs 3,200", "The least cost is 3,150, so neither 3,200 nor 3,325 is a lower bound", "$5/\\rho = 50$\\ MW", "the two values are 3,200 and 3,325, and $z^* = 3,150$",
       "3,000. The value of the proximal master problem, 3,325, is not a bound", "At 80 MW the raised model is $125 above the true cost")
near(value - F(80), 125, 1e-3)
P.says("jumps to $x = 120$ with a value of $3,000", "returns $x = 80$", "Its optimal value is $3,325, which is the new and tighter lower bound", "costs $2,000 to build and $1,200 to operate, $3,200 in total. This is a better upper bound than $3,450",
       "The term adds $125 at 80 MW, and 3,325 is above the optimal cost of 3,150", "a lower bound of 3,325 above a known upper bound of 3,200 is impossible")
assert P.raw.count('data-bad="3"') == 1
X, Y = lambda x: 70 + (x - 20) * 480 / 115, lambda v: 250 - (v - 2850) * 0.205
R = lambda x: M(x) + 0.05 * (x - 30) ** 2
assert np.allclose(drawn("fig-proximal", "thick ink")[0][0], draw(F, (30, 90, 122), X, Y), atol=0.06) and np.allclose(drawn("fig-proximal", "cx dash")[0][0], draw(M, (90, 120, 134), X, Y), atol=0.06)
curve = np.array(drawn("fig-proximal", "s3")[0][0]).reshape(-1, 2)
assert all(abs(Y(R((px - 70) * 115 / 480 + 20)) - py) < 0.6 for px, py in curve) and abs(curve[0][0] - X(30)) < 0.06 and abs(curve[-1][0] - X(134)) < 0.06
for cls, at in (("s1", (30, 3450)), ("s3", (80, 3325)), ("ink", (80, 3200)), ("cx", (120, 3000))):
    assert np.allclose(drawn("fig-proximal", cls)[1], [(X(at[0]), Y(at[1]))], atol=0.06)
assert all(R(x) > least for x in np.linspace(30, 200, 1701))            # "lies above the least cost everywhere"
said = labels("fig-proximal")
assert [said[said.index(name) + 1] for name in ("proximal master:", "master:")] == [f"{money(R(80))} at 80 MW", f"{money(M(120))} at 120 MW"] and f"{R(80) - F(80):.0f}" in said

xa, va, pa = proximal(0.2, 60)
free = lambda rho: proximal(rho, 60)[0]
P.answers("p-step", [xa, pa, 5 / 30, 5 / 60])
near(xa, 85, 1e-4), near(va, 3175, 1e-3), near(F(85), 3175), near(proximal(1 / 6, 60)[0], 90, 1e-4), near(proximal(1 / 6, 60)[2], 3225, 1e-3), near(free(1 / 12), 120, 1e-3), near(free(0.05), 120, 1e-3)
assert free(1 / 12 + 0.002) < 119                                     # a larger weight does change the plan
P.says("$x^+ = 85$ and $\\theta^+ = 3,600 - 2,550 = 1,050$. The first value is $2,125 + 1,050 = 3,175$, and the term adds $0.1 \\cdot 25^2 = 62.5$, which gives 3,237.5. Operation costs $850 + 5 \\cdot 40 = 1,050$", "so the plan costs 3,175",
       "$\\rho = 5/30 = 1/6$. The plan costs 3,150 and the proximal master problem has the value 3,225", "stays at 3,000 until the master problem holds the cut $\\theta \\ge 900$. This cut is exact at 90 MW, and so is the old cut", "the next step leads to 120 MW and brings the missing cut", "$60\\rho \\le 5$ or $\\rho \\le 1/12$")
near(operate(toy, 90)[0], 900), near(3000, plain.fun)
for p in ([10.0, 0, 0], [40.0, 30, 0]):                               # at 90 MW two extreme points of the dual are optimal, so the operator may return either cut
    assert np.all(toy.W.T @ p <= toy.q + 1e-9) and abs((toy.h - 90 * toy.T) @ p - 900) < 1e-9
near(proximal(1 / 6, 90)[0], 120, 1e-3), near(toy.h @ operate(toy, 120)[1], 900, 1e-6), near(toy.T @ operate(toy, 120)[1], 0, 1e-6)
near(linprog([25, 1], A_ub=[[-30, -1], [0, -1]], b_ub=[-3600, -900], bounds=[(30, None), (0, None)], method="highs").fun, 3150)

# units of 30 MW, rho = 1: the proximal master stays at 30 although 90 is best
units = range(30, 181, 30)
assert min(units, key=lambda x: M(x) + 0.5 * (x - 30) ** 2) == 30 and min(units, key=F) == 90
P.says("Suppose that the toy plant comes in units of 30 MW, with $\\rho = 1$. The step from 30 to 60 MW saves $150 and is charged $450", "returns 30 MW again, although 90 MW is best")
near(M(30) - M(60), 150), near(0.5 * 30 ** 2, 450)

# ------------------------------------------------------------------------------------- many dual solutions at 30 MW: Example 8.3 and Exercise 8.2
face = lambda w: linprog(w, A_ub=np.vstack([toy.W.T, -(toy.h - 30 * toy.T)]), b_ub=np.r_[toy.q, -2700 + 1e-9], bounds=[(0, 50 + 40)] * 3, method="highs")     # the optimal dual solutions, cut off at t = 50
for w in (np.array([1.0, -1, 0]), np.array([1.0, 0, -1])):             # along the whole face the two dual constraints stay active, so it is the ray of the page
    near(face(-w).fun, -[10, 40][int(w[2] != 0)], 1e-4), near(face(w).fun, [10, 40][int(w[2] != 0)], 1e-4)
near(face(np.array([1.0, 0, 0])).x[0], 40, 1e-4)
for t in (0, 1, 20, 300):
    p = np.array([40 + t, 30 + t, t])
    assert np.all(toy.W.T @ p <= toy.q + 1e-9) and abs((toy.h - 30 * toy.T) @ p - operate(toy, 30)[0]) < 1e-9
    for x in (0, 30, 77, 120):
        near((toy.h - x * toy.T) @ p, 3600 - 30 * x + t * (30 - x), 1e-9)
poor = linprog([25, 1], A_ub=[[-50, -1]], b_ub=[-4200], bounds=[(30, None), (0, None)], method="highs")
near(poor.x[0], 84), near(poor.fun, 2100)
P.says("All $\\pi = (40 + t,\\ 30 + t,\\ t)$ with $t \\ge 0$ are optimal", "$\\theta \\ge 3,600 - 30x + t\\,(30 - x)$", "With $t = 20$ the cut is $4,200 - 50x$. The master problem builds 84 MW and reports 2,100 as its lower bound. With $t = 0$ it reports 3,000")


def pareto(core):
    r = linprog(-(toy.h - core * toy.T), A_ub=toy.W.T, b_ub=toy.q, A_eq=[toy.h - 30 * toy.T], b_eq=[2700], method="highs")
    return (r.x, -r.fun) if r.status == 0 else (None, INF if r.status == 3 else None)


pi, height = pareto(100)
P.answers("p-pareto", [height])
assert np.allclose(pi, [40, 30, 0], atol=1e-6) and pareto(10)[1] == INF
P.says("90\\pi_1 - 100\\pi_2 - 60\\pi_3", "90\\pi_1 - 30\\pi_2 - 60\\pi_3 = 2,700", "the objective is $600 - 70t$. The maximum is 600 at $t = 0$, which gives the cut $3,600 - 30x$. The solution with $t = 20$ has the value $-800$", "The objective becomes $3,300 + 20t$")
near((toy.h - 100 * toy.T) @ [60, 50, 20], -800), near((toy.h - 10 * toy.T) @ [41, 31, 1] - (toy.h - 10 * toy.T) @ [40, 30, 0], 20), near((toy.h - 10 * toy.T) @ [40, 30, 0], 3300)

# ------------------------------------------------------------------------------------- the weight applied twice: Exercise 8.3
wrong, plans = [(0.5 * -25.0, 0.5 * 2000), (0.5 * -25.0, 0.5 * 3000)], []
halved = lambda cuts: linprog([20, 1, 1], A_ub=[[s] + [-float(i == g) for i in range(2)] for g, (s, _) in cuts], b_ub=[-k for _, (_, k) in cuts], bounds=[(0, None)] * 3, method="highs")
cuts = list(enumerate(wrong))
for _ in range(3):
    r = halved(cuts)
    plans.append((round(r.x[0], 6), round(r.fun, 6), round(F2(r.x[0]), 6)))
    cuts += [(g, (-0.5 * (s.T @ operate(s, r.x[0])[1]), 0.5 * (s.h @ operate(s, r.x[0])[1]))) for g, s in enumerate(two)]
assert plans == [(80, 2100, 2600)] * 3
P.answers("p-weights", [plans[0][0], plans[0][1]])
P.says("$\\theta_1 \\ge 1,000 - 12.5x$ and $\\theta_2 \\ge 1,500 - 12.5x$", "falls by $25 - 20 = 5$ dollars per megawatt, and beyond that it rises by $20 - 12.5 = 7.5$", "reports $1,600 + 500 = 2,100$. The plan costs $1,600 + 1,000 = 2,600$", "The gap stays at 500, and the optimal plan of 120 MW for 2,400 is never found",
       "the two wrong cuts add up to 2,500, but the operator reported 5,000", "each week stands for 4⅓ weeks")
near(52 / 12, 4 + 1 / 3)

# ------------------------------------------------------------------------------------- the proof about large weights, in the toy system: one step lowers the cost by slope^2 / rho
near(F(30) - F(80), 5 ** 2 / 0.1), P.says("one step lowers the cost by $25/0.1 = 250$, from 3,450 to 3,200")

# ------------------------------------------------------------------------------------- the lab: typical days from the data of the year, then the fourteen runs
source = open(f"{SITE}/assets/learn/courses/large-scale-optimization/08-faster-benders.js", encoding="utf8").read()
DAYS = np.array([[float(v) for v in row.split(",")] for row in re.findall(r"\[((?:\d+, ){12}\d+)\]", re.search(r"const DAYS = \[(.*?)\];", source, re.S).group(1))])
reg, year = load("meridia_regions"), load("island_2025")
at = {n: i for i, n in enumerate(reg["region"])}
total = sum(reg["load"][i] for i in range(3)) * year["load"] / year["load"].mean()
hours = (np.arange(8760) - int(reg["lag"][at["Plains"]])) % 8760
wind = np.minimum(1, reg["wind"][at["Plains"]] * year["wind"][hours] / year["wind"].mean())
sun = np.minimum(1, reg["solar"][at["Coast"]] * year["solar"] / year["solar"].mean())
made, daily = [], wind.reshape(365, 24).mean(1)
for s in range(4):
    days = [d for d in range(365) if int(d // 91.25) == s]
    for part in np.array_split(sorted(days, key=lambda d: -daily[d]), 3):
        mean = lambda a: a.reshape(365, 4, 6).mean(2)[part].mean(0)
        made.append([len(part), *np.round(mean(total)), *np.round(100 * mean(wind)), *np.round(100 * mean(sun))])
assert np.array_equal(DAYS, made) and DAYS[:, 0].sum() == 365
sheet = load("cost_sheet")
assert [sheet["fixed"][sheet["plant"].index(p)] for p in ("Wind", "Solar")] == [138, 71] and (reg["wind_max"][at["Plains"]], reg["solar_max"][at["Coast"]]) == (60, 30)
P.says("up to 60 GW of wind in the Plains, at $138 million per gigawatt per year, and up to 30 GW of solar at the Coast, at $71 million", "four periods of six hours", "at $80/MWh. The first plan is 10 GW of each")

n_days, D, A, S = DAYS[:, 0], DAYS[:, 1:5], DAYS[:, 5:9] / 100, DAYS[:, 9:13] / 100
c, top, unit = np.array([138.0, 71.0]), np.array([60.0, 30.0]), n_days * 6 * 80 / 1000


def lab_run(many, rho):
    G = 12 if many else 1
    cuts, x, best, center, rounds, bad = [], np.array([10.0, 10.0]), INF, None, 0, 0
    z, t = cp.Variable(2), cp.Variable(G, nonneg=True)
    while True:
        rounds += 1
        rest = np.maximum(0, D - A * x[0] - S * x[1])
        on = rest > 1e-6
        q, s = unit * rest.sum(1), -unit[:, None] * np.c_[(A * on).sum(1), (S * on).sum(1)]
        cost, k = c @ x + q.sum(), q - s @ x
        bad += cost > best + 1e-6
        if cost < best:
            best, center = cost, x
        cuts.append((s, k) if many else (s.sum(0, keepdims=True), k.sum(keepdims=True)))
        rows = [z >= 0, z <= top] + [t >= a @ z + b for a, b in cuts]
        low = cp.Problem(cp.Minimize(c @ z + cp.sum(t)), rows).solve(solver=cp.HIGHS)
        nxt = z.value.copy()
        if best - low <= 1e-3 * best:
            return rounds, bad, best
        if rho:
            cp.Problem(cp.Minimize((c @ z + cp.sum(t)) / 100 + rho / 200 * cp.sum_squares(z - center)), rows).solve(solver=cp.CLARABEL, tol_gap_abs=1e-10, tol_gap_rel=1e-10, tol_feas=1e-10)
            nxt = z.value.copy()
        x = np.clip(nxt, 0, top)


RHO = (0, 0.1, 0.3, 1, 3, 10, 30)
lab = {many: [lab_run(many, r) for r in RHO] for many in (False, True)}
for many, name in ((False, "One, the sum"), (True, "One a day")):
    P.says(f"<tr><td>{name}</td>" + "".join(f"<td>{r[0]}</td>" for r in lab[many]) + "</tr>")
pick = [0, 2, 4, 6]
P.says("the four runs take {}, {}, {} and {} rounds, and with one cut a day they take {}, {}, {} and {}".format(*[lab[False][i][0] for i in pick], *[lab[True][i][0] for i in pick]))
words = {5: "five", 12: "twelve"}
P.says(f"without the term, {words[lab[False][0][1]]} of the {words[lab[False][0][0]]} plans cost more than the best plan before them")
assert lab[False][6][1] == 1

# ------------------------------------------------------------------------------------- Meridia: the programs of the page, then the table, the situations, the level method and the periods
cells = re.findall(r"::: \{\.cx-py[^\n]*\n```\{\.python\}\n(.*?)```\n\n```\{\.cx-out\}\n(.*?)```", P.raw, re.S)
names = {}
for cell, shown in cells:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(cell, "cell", "exec"), names)
    said = re.sub(r"\[chart: .*\n", "", out.getvalue())                 # what chart prints where no picture can be drawn
    assert said.rstrip() == shown.rstrip(), (said, shown)
assert len(cells) == 4
m, run, master, price = names["m"], names["benders"], names["master"], names["price"]
whole = meridia.lp(*meridia.whole(m)).cost
assert (len(m.cx), len(m.blocks)) == (11, 12)
shown = [int(v.replace(",", "")) for v in re.findall(r"^\s*([\d,]+) M\$", cells[1][1], re.M)]
near(shown[2], whole, 0.5)
P.says(f"the bounds are {money(shown[0])} and {money(shown[1])} million dollars a year, and the least cost is {money(whole)}")
assert shown[0] < shown[1] < whole and P.raw.count('#v-planners data-answer="C"') == 1

weights = (0.1, 0.3, 1, 3, 10, 30)
count = {}
for groups in (1, 12):
    for rho in weights:
        log = run(m.cx, m.ux, m.blocks, groups, rho)
        plans, costs, lows, tops = zip(*log)
        assert max(lows) <= whole + 1e-3 and min(tops) >= whole - 1e-3 and tops[-1] - lows[-1] <= 1e-3 * tops[-1]
        count[groups, rho] = len(log)
P.says("| One cut a round | " + " | ".join(str(count[1, r]) for r in weights) + " |", "| One cut a week | " + " | ".join(str(count[12, r]) for r in weights) + " |")
best1, best12 = min(count[1, r] for r in weights), min(count[12, r] for r in weights)
P.says(f"the best run of A needs {best1} rounds to reach a gap of 0.1%, and the best run of B needs {best12}", f"with {best1} and {best12} rounds")
assert [r for r in weights if count[1, r] == best1] == [3, 10] and [r for r in weights if count[12, r] == best12] == [0.1, 0.3, 1]
P.says("so it needs strong restraint, with $\\rho$ from 3 to 10", "it does best with $\\rho$ of at most 1", "twelve cuts a round with $\\rho = 0.3$ against one cut with $\\rho = 3$")
free = {g: len(run(m.cx, m.ux, m.blocks, g, 0)) for g in (1, 12)}
assert 70 <= free[1] <= 130 and 16 <= free[12] <= 25                    # these two depend on the solver: 77 to 121 and 19 to 23 in twenty reordered copies of the master problem
P.says("Without the term the runs take about 100 and about 20 rounds")

a, b = count[12, 0.3], count[1, 3]
P.says(f"| A | {12 * a * 5 / 60:.0f} h | {12 * b * 5 / 60:.0f} h | the weeks solved, {12 * a} against {12 * b} |")
assert (a * 5, b * 5) == (60, 140)
P.says(f"| B | 1 h | 2 h 20 min | the rounds, {a} against {b} |")
slow = lambda groups, n: sum(groups * k for k in range(1, n + 1)) / 10 + 12 * n / 60
P.says(f"| C | {slow(12, a):.0f} min | {slow(1, b):.0f} min | the cuts held: the large master problem grows by twelve rows a round |")
rows4 = {(g, r): (count[g, r] * 12 * 5, count[g, r] * 5, slow(g, count[g, r])) for g, r in ((1, 0.3), (1, 3), (12, 0.3), (12, 3))}
assert [min(rows4, key=lambda k: rows4[k][i]) for i in range(3)] == [(12, 0.3), (12, 0.3), (1, 3)]

code = re.search(r"\{#p-level\}.*?::: cx-sol\n```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
exec(compile(code, "exercise", "exec"), names)
loop = cells[2][0].split("print(")[0]
old = "        x = master(*model, rho, center)[0] if rho else plan\n"
assert loop.count(old) == 1
P.says("the last line of the loop becomes `x = level_step(*model, low, best, lam, center)`")
exec(compile(loop.replace(old, "        x = level_step(*model, low, best, lam, center)\n").replace("def benders(c, limit, blocks, groups, rho,", "def by_level(c, limit, blocks, groups, lam,"), "level", "exec"), names)
level = {(g, lam): len(names["by_level"](m.cx, m.ux, m.blocks, g, lam)) for g in (1, 12) for lam in (0.3, 0.5, 0.7)}
P.answers("p-level", [level[1, 0.5], level[12, 0.5]])
P.says("take {}, {} and {} rounds for $\\lambda$\\ =\\ 0.3, 0.5 and 0.7, and those with twelve cuts take {}, {} and {}".format(*[level[g, lam] for g in (1, 12) for lam in (0.3, 0.5, 0.7)]))
near(level[12, 0.7] / level[12, 0.3], 1.7, 0.05)
spread = {g: (min(count[g, r] for r in weights), max(count[g, r] for r in weights)) for g in (1, 12)}
P.says(f"with twelve cuts $\\lambda = 0.7$ takes about 70% more rounds than 0.3. Over the weights of the table, {weights[0]} to {weights[-1]}, the spread is larger, {spread[1][0]} to {spread[1][1]} rounds with one cut and {spread[12][0]} to {spread[12][1]} with twelve")
assert all(spread[g][1] - spread[g][0] > level[g, 0.7] - level[g, 0.3] for g in (1, 12))

periods = []
for b in m.blocks:
    r, k = len(b.h) // m.periods, len(b.q) // m.periods
    periods += [SimpleNamespace(q=b.q[t * k:(t + 1) * k], W=b.W[t * r:(t + 1) * r, t * k:(t + 1) * k], T=b.T[t * r:(t + 1) * r], h=b.h[t * r:(t + 1) * r]) for t in range(m.periods)]
assert len(periods) == 672
P.says(f"each of the {len(periods)} three-hour periods can have a cut of its own. With $\\rho = 1$ the bounds then meet after {len(run(m.cx, m.ux, periods, 672, 1))} rounds instead of {count[12, 1]}, but every round adds 672 rows")
weeks = names["rounds"]
assert weeks["One cut a week"][-1] < weeks["One cut a week"][0] and weeks["One cut a round"][-1] > weeks["One cut a round"][0] and weeks["One cut a round"][-1] == count[1, 1]
P.done()
