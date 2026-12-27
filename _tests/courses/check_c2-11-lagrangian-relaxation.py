"""Numbers of session 11 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The two units: the dual function by trying every output of a fine grid, the optimum and the LP relaxation by HiGHS, the uplift from the definition. The ten
units: the page's programs are run as they stand there. A unit's best day is compared with a mixed-integer program on random prices, the optimal schedule
with a second formulation (on, start and stop), and the highest bound with Kelley's method on the dual function, which knows nothing of the convex hull."""
import contextlib
import io
import json
import os
import re

import numpy as np
from page_numbers import SITE, Page, near
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

import course_tools


def table(name):
    with open(os.path.join(SITE, "assets", "learn", "courses", "data", name + ".json"), encoding="utf8") as f:
        return json.load(f)


course_tools._table = table
os.environ["COURSE_NO_PLOT"] = "1"
P = Page("large-scale-optimization/11-lagrangian-relaxation")
RUN, FIX, CAP = np.array([30.0, 10.0]), np.array([0.0, 1200.0]), 100.0        # the two units
GRID = np.arange(0, 101.0)                                                    # every whole output


# ------------------------------------------------------------------------------------------------ the two units
def profit(i, price, p):
    return p * (price - RUN[i]) - FIX[i] * (p > 0)


def most(i, price):
    return max(profit(i, price, p) for p in GRID)


def answers(i, price):
    top = most(i, price)
    return [p for p in GRID if profit(i, price, p) > top - 1e-9]


def g(price, load):
    return price * load - most(0, price) - most(1, price)


def model(load, loose=False, relaxed=False, n=1):
    """n copies of both units by HiGHS: columns P1, P2, u per copy; cost, columns"""
    c = np.tile([RUN[0], RUN[1], FIX[1]], n)
    A = [np.tile([1.0, 1, 0], n)] + [np.eye(3 * n)[3 * j + 2] * (200 if loose else 100) - np.eye(3 * n)[3 * j + 1] for j in range(n)]
    r = milp(c, constraints=LinearConstraint(np.array(A), np.r_[load, np.zeros(n)]), bounds=Bounds(0, np.tile([100, 100, 1], n)),
             integrality=np.zeros(3 * n) if relaxed else np.tile([0, 0, 1], n), options={"mip_rel_gap": 0})
    assert r.status == 0
    return r.fun, r.x


def best_bound(load):
    fine = np.arange(0, 60.001, 0.25)
    v = [g(x, load) for x in fine]
    return max(v), fine[int(np.argmax(v))]


def uplift(price, load):
    """what each unit gives up in the cheapest schedule: (loss, rest) per unit"""
    _, (p1, p2, _) = model(load)
    out = []
    for i, p in ((0, p1), (1, p2)):
        earns = profit(i, price, round(p, 6))
        out.append((max(0, -earns), most(i, price) - max(0, earns)))
    return out


def steps(start, load, rule, n):
    """prices and bounds of the subgradient method; an indifferent unit stays off"""
    x, log = start, []
    for k in range(1, n + 1):
        supply = sum(min(answers(i, x)) for i in (0, 1))
        log.append((x, g(x, load), supply, min(answers(1, x))))
        x = max(0, x + rule(k) * (load - supply))
    return log


opt, plan = model(80)
near(opt, 2000, 1e-3), near(plan[1], 80, 1e-3)
P.says("$1{,}200 + 800 = 2{,}000$ dollars, G1 alone \\$2,400", "So $f^\\star = 2{,}000$")
near(1200 + 10 * 80, opt), near(30 * 80, 2400)
for x in np.arange(0, 40.5, 0.5):                      # the three pieces
    near(g(x, 80), 80 * x if x <= 22 else 2200 - 20 * x if x <= 30 else 5200 - 120 * x)
P.says("$80\\lambda$ up to 22, then $2{,}200 - 20\\lambda$ up to 30, then $5{,}200 - 120\\lambda$", "The slopes 80, −20 and −120")
top, at = best_bound(80)
near(top, 1760), near(at, 22)
P.says("$g^\\star = 80 \\cdot 22 = 1{,}760$", f"The gap is \\${opt - top:.0f}")
assert answers(1, 22) == [0, 100] and answers(0, 22) == [0] and answers(0, 30) == list(GRID) and answers(1, 30) == [100]
assert not any(80 in [a + b for a in answers(0, x) for b in answers(1, x)] for x in np.arange(0, 60, 0.25))
P.says("Supply is 0 MW below \\$22, 100 MW between \\$22 and \\$30, and 200 MW above. No price yields 80 MW")

# the table behind the lab
for x in (10, 16, 22, 25, 30, 35):
    said = [("0 to 100 MW" if len(a) > 2 else " or ".join("%.0f" % v for v in a) + " MW") for a in (answers(0, x), answers(1, x))]
    P.says(f"<td>${x}/MWh</td><td>{said[0]}</td><td>{said[1]}</td><td>${g(x, 80):,.0f}</td><td>${sum(map(sum, uplift(x, 80))):,.0f}</td>")
    near(sum(map(sum, uplift(x, 80))), opt - g(x, 80))

# the steps
log = steps(16, 80, lambda k: 0.1 / k, 7)
for (x, b, _, _), said, bound in zip(log, ("16", "24", "23", "22.333", "21.833"), ("1,280", "1,720", "1,740", "1,753", "1,747")):
    near(x, float(said), 5e-4), near(b, float(bound.replace(",", "")), 0.5)
    P.says(f"**At \\${said}**"), P.says(f"\\${bound}")
near(log[5][0], 23.433, 5e-4), near(log[6][0], 23.1), near(max(b for _, b, *_ in log), 1753.333, 1e-3)
P.says("= 1.60$ to \\$23.433", "The price falls by \\$0.667", "The price falls by \\$0.50")
assert [min(answers(0, 16)) + min(answers(1, 16)), len(answers(0, 16)) * len(answers(1, 16))] == [0, 1]
P.says("Nor do the answers have to serve the load: at \\$16 they leave 80 MW unserved", "At the best price of the example it is 80 or −20 MW, never zero")
near(0.1 / 3 * 20, 0.667, 1e-3), near(0.1 / 4 * 20, 0.5), near(0.1 / 5 * 80, 1.6)
loop = steps(17, 80, lambda k: 0.1, 50)
assert [round(x, 9) for x, *_ in loop[1:7]] == [25, 23, 21, 29, 27, 25] and all(abs(loop[k][0] - loop[k + 5][0]) < 1e-9 for k in range(1, 45))
near(max(b for _, b, *_ in loop), 1740)
P.says("the prices are 25, 23, 21, 29, 27, and then 25 again", "the best bound stays at \\$1,740")

# the convex hull: LP relaxation, the looser model, the envelope of the figure
relaxed, x = model(80, relaxed=True)
near(relaxed, 1760), near(x[2], 0.8)
P.says("$P_2 = 80$ with $u = 0.8$ costs $800 + 960 = 1{,}760$")
loose, x = model(80, loose=True, relaxed=True)
near(loose, 1280), near(x[2], 0.4), near(model(80, loose=True)[0], 2000)
P.says("takes $u = 0.4$ and falls to \\$1,280")
curve = re.search(r'class="ln ink" d="([^"]+)"', P.raw).group(1)
env = re.search(r'class="ln cx dash" d="([^"]+)"', P.raw).group(1)
pts = lambda d: [tuple(map(float, q.split())) for q in re.split("[ML]", d)[1:]]          # noqa: E731
for (px, py), load in zip(pts(curve), (0, 60, 100, 130)):
    near(px, 56 + 332 / 130 * load, 0.06), near(py, 296 - 286 / 3200 * model(load)[0], 0.06)
for (px, py), load in zip(pts(env), (0, 100)):
    near(px, 56 + 332 / 130 * load, 0.06), near(py, 296 - 286 / 3200 * best_bound(load)[0], 0.06)
for shade, value in (("ink", opt), ("cx", top)):          # the two dots at 80 MW
    px, py = map(float, re.search(r'class="dt %s" cx="([\d.]+)" cy="([\d.]+)" r="5"' % shade, P.raw).groups())
    near(px, 56 + 332 / 130 * 80, 0.06), near(py, 296 - 286 / 3200 * value, 0.06)
for load in range(0, 101, 10):
    near(best_bound(load)[0], 22 * load)

# the uplift
for x, word in ((10, "a make-whole payment of \\$1,200"), (22, "it is paid \\$1,760 and loses \\$240"), (25, "a lost opportunity cost of \\$300"), (30, "a lost opportunity cost of \\$400")):
    (a, b), (c, d) = uplift(x, 80)
    assert a == b == 0 and min(c, d) == 0
    near(c + d, {10: 1200, 22: 240, 25: 300, 30: 400}[x]), P.says(f"**At \\${x}**", word)
near(profit(1, 10, 80), -1200), near(profit(1, 25, 80), 0), near(most(1, 25), 300), near(profit(1, 30, 80), 400), near(most(1, 30), 800), near(2000 / 80, 25)
P.says("equal to 800, 1,760, 1,700 and 1,600")
assert [round(g(x, 80)) for x in (10, 22, 25, 30)] == [800, 1760, 1700, 1600]
assert min(opt - g(x, 80) for x in np.arange(0, 60, 0.25)) == 240
assert all(sum(u[0] for u in uplift(x, 80)) < 1e-9 for x in np.arange(25, 40, 0.5)) and sum(u[0] for u in uplift(24.5, 80)) > 0
near(uplift(22, 80)[1][0], 240), near(uplift(25, 80)[1][0], 0), near(sum(map(sum, uplift(25, 80))), 300)
P.says("The first part alone can be smaller at another price: in the example it is \\$240 at \\$22 and zero at \\$25")
P.says("which vanish at prices of \\$25 and above", "At 80 MW it earns $80 \\cdot 12 = 960$ dollars above its running cost, which leaves it \\$240 short")
near(80 * (22 - 10), 960)

# --------------------------------------------------------------------------------------------------- the exercises
opt50, plan50 = model(50)
b50, at50 = best_bound(50)
near(opt50, 1500), near(plan50[0], 50), near(at50, 22)
u50 = uplift(22, 50)
P.answers("p-fifty", [opt50, b50, sum(map(sum, u50))])
near(u50[0][0], 400), near(sum(u50[1]), 0)
for x in np.arange(0, 40.5, 0.5):
    near(g(x, 50), 50 * x if x <= 22 else 2200 - 50 * x if x <= 30 else 5200 - 150 * x)
P.says("$50\\lambda$ up to 22, then $2{,}200 - 50\\lambda$ up to 30, then $5{,}200 - 150\\lambda$", "G2 alone $1{,}200 + 500 = 1{,}700$", "$50 \\cdot 22 = 1{,}100$")
log = steps(16, 50, lambda k: 0.1 / k, 4)
P.answers("p-steps", [log[3][0], max(b for _, b, *_ in log), b50 - max(b for _, b, *_ in log)])
P.says("$g = 800$", "$g = 1{,}050$", "$g = 2{,}200 - 1{,}175 = 1{,}025$", f"$g = {log[3][1]:,.2f}$", f"\\${opt50 - log[3][1]:.2f} higher")
assert [round(b) for _, b, *_ in log] == [800, 1050, 1025, 1092] and [round(x, 3) for x, *_ in log] == [16, 21, 23.5, 21.833]
last = loop[-5:]
near(np.mean([x for x, *_ in last]), 25), near(np.mean([s for _, _, s, _ in last]), 80)
out, on = np.mean([y for *_, y in last]), np.mean([y > 0 for *_, y in last])
near(out, 80), near(on, 0.8)
P.answers("p-average", [max(b for _, b, *_ in loop), 10 * out + 1200 * on])
P.says("the average price is \\$25.00 and the average supply is 80.0 MW", "found at \\$23", "four of the five rounds",
       f"the 100 MW of G2 serve it with a surplus, for \\${10 * 100 + 1200:,}")
near(sum(min(answers(i, 25)) for i in (0, 1)), 100)

gaps = [model(80 * n, n=n)[0] - 22 * 80 * n for n in range(1, 6)]
assert np.allclose(gaps, [240, 480, 320, 160, 0], atol=1e-6), gaps
P.says("the gap is 240, 480, 320, 160 and 0 dollars", "is 80, 60, 40, 20 and 0 MW")


def cheapest(D, n):
    """exact least cost with n copies of both units: j copies of G2 on, filled first"""
    return min(1200 * j + 10 * min(100 * j, D) + 30 * (D - min(100 * j, D)) for j in range(n + 1) if D - min(100 * j, D) <= 100 * n)


for n in range(1, 6):
    for D in range(0, 100 * n + 1, 20):
        near(cheapest(D, n), model(D, n=n)[0], 1e-3)
        assert cheapest(D, n) <= 22 * D + 480 + 1e-9
        r = D % 100
        near(cheapest(D, n) - 22 * D, min(8 * r, 12 * (100 - r)) if r else 0, 1e-6)
near(max(min(8 * r, 12 * (100 - r)) for r in np.arange(0, 100, 0.5)), 480)
big = cheapest(8080, 101)
near(big, 178000), near(big - 22 * 8080, 240)
P.answers("p-copies", [gaps[1], gaps[2], 100 * 240 / big])
P.says("the gap is \\$240 on a cost of \\$178,000: 0.135%", "the load is 8,080 MW")

# ---------------------------------------------------------------------------------------------- ten units, one day
cells = re.findall(r"```\{\.python\}\n(.*?)```", P.raw, re.S)
assert len(cells) == 5                                 # four cells, and the solution of an exercise
ns = {}
with contextlib.redirect_stdout(io.StringIO()):
    for c in cells[:4]:
        exec(c, ns)
units, demand, own_day = ns["units"], ns["demand"], ns["own_day"]
T, n = 24, len(units)
near(len(units), 10), near(units[:, 0].sum(), 900)
P.says("two Base units, four Mid units and four peakers, 900 MW in all", "# MW, 15 September; the units have 900", "Ramp limits are left out")
year = table("island_2025")["columns"]["load"]
assert len(year) == 8760 and np.allclose(demand, year[257 * 24:258 * 24]) and max(year) == 1000


def day_rows(unit, T):
    """one unit with on u, start v and stop w: a second formulation; rows A x >= b, columns P, u, v, w"""
    size, least, _, _, _, up, down = unit
    I, O, up, down = np.eye(T), np.zeros((T, T)), int(up), int(down)
    A = [np.hstack([-I, size * I, O, O]), np.hstack([I, -least * I, O, O])]
    b = [np.zeros(T), np.zeros(T)]
    for t in range(T):                                 # u_t - u_(t-1) = v_t - w_t, off before the first hour
        r = np.zeros(4 * T)
        r[T + t], r[2 * T + t], r[3 * T + t] = 1, -1, 1
        if t:
            r[T + t - 1] = -1
        A += [r[None], -r[None]]
        b += [[0], [0]]
        for s in range(t, min(t + up, T)):             # after a start at t the unit is on in hour s
            r = np.zeros(4 * T)
            r[T + s], r[2 * T + t] = 1, -1
            A.append(r[None]), b.append([0])
        for s in range(t, min(t + down, T)):           # after a stop at t it is off in hour s
            r = np.zeros(4 * T)
            r[T + s], r[3 * T + t] = -1, -1
            A.append(r[None]), b.append([-1])
    return np.vstack(A), np.concatenate(b)


def cost_of(unit, T):
    return np.concatenate([np.full(T, unit[2]), np.full(T, unit[3]), np.full(T, unit[4]), np.zeros(T)])


TOP, INT = np.concatenate([np.full(T, np.inf), np.ones(3 * T)]), np.concatenate([np.zeros(T), np.ones(3 * T)])
rng = np.random.default_rng(11)
for trial in range(12):                                # one unit's day against a mixed-integer program
    i, price = trial % 10, rng.uniform(5, 110, T) if trial < 6 else rng.uniform(0.6, 1.5, T) * (units[trial % 10][2] + units[trial % 10][3] / units[trial % 10][0])
    A, b = day_rows(units[i], T)
    r = milp(cost_of(units[i], T) - np.r_[price, np.zeros(3 * T)], constraints=LinearConstraint(A, b), bounds=Bounds(0, TOP), integrality=INT, options={"mip_rel_gap": 0})
    value, day = own_day(units[i], price)
    near(value, -r.fun, 1e-5)
    on = day > 0                                       # the plan it returns is feasible and earns this profit
    starts = np.diff(on * 1, prepend=0) > 0
    near(((price - units[i][2]) * day - units[i][3] * on - units[i][4] * starts).sum(), value, 1e-6)

A = np.zeros((T, 4 * T * n))
for i in range(n):
    A[:, 4 * T * i:4 * T * i + T] = np.eye(T)
blocks = [day_rows(u, T) for u in units]
rows, rhs = [A], [demand]
for i, (Ai, bi) in enumerate(blocks):
    Z = np.zeros((len(bi), 4 * T * n))
    Z[:, 4 * T * i:4 * T * (i + 1)] = Ai
    rows.append(Z), rhs.append(bi)
r = milp(np.concatenate([cost_of(u, T) for u in units]), constraints=LinearConstraint(np.vstack(rows), np.concatenate(rhs)),
         bounds=Bounds(0, np.tile(TOP, n)), integrality=np.tile(INT, n), options={"mip_rel_gap": 1e-9})
near(r.fun, ns["exact"].cost, 0.5), near(r.fun, 491720, 0.5)

# the highest bound: Kelley's method on the dual function, from the page's prices
cuts, lam, best = [], ns["log"][-1][0], -np.inf
for k in range(400):
    pr, days = zip(*[own_day(u, lam) for u in units])
    value, s = lam @ demand - sum(pr), demand - sum(days)
    best = max(best, value)
    cuts.append(np.r_[s, -1, value - s @ lam])         # theta <= value + s (price - lam)
    C = np.array(cuts)
    m = linprog(np.r_[np.zeros(T), -1], A_ub=np.hstack([-C[:, :T], -C[:, T:T + 1]]), b_ub=C[:, -1], bounds=[(0, 200)] * T + [(None, 1e7)], method="highs")
    lam = m.x[:T]
    if -m.fun - best < 0.05:
        break
near(best, ns["hull"].cost, 0.5), near(-m.fun, ns["hull"].cost, 0.5), near(best, 489196, 0.5)

bounds, costs, hull, exact = ns["bounds"], ns["costs"], ns["hull"].cost, ns["exact"].cost
near(bounds[99], 488264, 0.5), near(costs[99], 491720, 0.5), near(costs[19], 491720, 0.5), near(ns["bound"], hull, 1e-3)
assert costs[18] > 491720 + 1 and all(b <= hull + 1e-6 for b in bounds)
P.says(f"{bounds[99]:,.0f} to {costs[99]:,.0f} $ after 100 rounds")
P.says(f"{bounds[99]:,.0f} $ best bound after 100 rounds", f"{hull:,.0f} $ LP over the convex hulls", f"{hull:,.0f} $ bound at its prices", f"{exact:,.0f} $ optimal schedule")
P.says(f"the gap is still {100 * (costs[99] - bounds[99]) / costs[99]:.1f}%", f"\\${exact - hull:,.0f} of the gap is the duality gap. The other \\${hull - bounds[99]:,.0f} remains")
P.says("schedule from round 20 is optimal")
base = units[:2]
assert base[:, 4].max() == 20000 and set(base[:, 5]) == {12} and len(units) == 2 + 4 + 4
P.says("A Base unit costs up to \\$20,000 to start and must then stay on for 12 hours")

# the exercise with the other step rule: the page's solution, and a loop of its own
price, low, high, gamma, idle, seen = np.full(T, 50.0), -np.inf, np.inf, 1.0, 0, {}
for k in range(1, 101):
    res = [own_day(u, price) for u in units]
    value, s = float(price @ demand - sum(v for v, _ in res)), demand - np.sum([d for _, d in res], axis=0)
    high = min(high, ns["serve"](units, demand, np.array([d for _, d in res])))
    if value > low:
        low, idle = value, 0
    else:
        idle += 1
    if idle == 5:
        gamma, idle = gamma / 2, 0
    price = np.maximum(price + gamma * (high - value) / (s @ s) * s, 0)
    seen[k] = (low, high)
said = dict(ns)
with contextlib.redirect_stdout(io.StringIO()), np.errstate(invalid="ignore"):
    exec(cells[4], said)
near(said["low"], seen[100][0], 0.5), near(said["high"], seen[100][1], 0.5)
P.answers("p-polyak", [seen[20][0], seen[100][0]])
P.says(f"best bound is \\${seen[20][0]:,.0f}, after 100 rounds \\${seen[100][0]:,.0f}", f"has reached \\${bounds[19]:,.0f} and \\${bounds[99]:,.0f} by then",
       f"is \\${hull:,.0f}, so only \\${hull - seen[100][0]:.0f} is left", f"costs \\${seen[100][1]:,.0f}, more than the \\${costs[99]:,.0f}", f"with a gap of \\${seen[100][1] - seen[100][0]:,.0f}",
       f"\\${hull - seen[100][0]:.0f} from unfinished steps, a duality gap of \\${exact - hull:,.0f}, and \\${seen[100][1] - exact:,.0f} because the schedule")
near(round(hull - seen[100][0]) + round(exact - hull) + round(seen[100][1] - exact), round(seen[100][1] - seen[100][0]), 1)

# questions, ledger
P.says("the gap of the example is \\$400 on a cost of \\$1,500", "at best 1,760 at $\\lambda = 22$", "The gap of 240 is the uplift")
P.done()
