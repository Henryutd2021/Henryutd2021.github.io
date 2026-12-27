"""Numbers of session 13 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The two areas: every answer comes from a numerical minimization over the outputs, not from the page's formulas, and every bound from the areas' best profits.
The propositions and the theorem are tried on random blocks with bounds on their variables. The regional cells are run as they stand on the page; the least cost comes
from one linear program in SciPy, and the bound of a run is recomputed from the regions' own programs. The three blocks are examined by the eigenvalues of a sweep."""
import contextlib
import io
import json
import os
import re
from fractions import Fraction

import numpy as np
from page_numbers import SITE, Page, near
from scipy.optimize import linprog, minimize_scalar

import course_tools


def table(name):
    with open(os.path.join(SITE, "assets", "learn", "courses", "data", name + ".json"), encoding="utf8") as f:
        return json.load(f)


course_tools._table = table
os.environ["COURSE_NO_PLOT"] = "1"
P = Page("large-scale-optimization/13-admm")
M, LOAD, TOP = (0.2, 0.05), 400.0, 1e5                                          # marginal cost of an area: M[i] times its output


def least(f, hi=TOP):
    """the output of least cost, by search from 0 up"""
    r = minimize_scalar(f, bounds=(0, hi), method="bounded", options=dict(xatol=1e-10))
    return 0.0 if f(0.0) <= r.fun else r.x


def best(price, i, m=M):
    """an area's answer to a price alone and what it earns"""
    q = least(lambda p: m[i] * p * p / 2 - price * p, hi=2000)
    return q, price * q - m[i] * q * q / 2


def g(price, m=M, load=LOAD):
    return load * price - sum(best(price, i, m)[1] for i in range(len(m)))


def spend(p, m=M):
    return sum(a * q * q / 2 for a, q in zip(m, p))


def repaired(p, load=LOAD):
    return spend([q * load / sum(p) for q in p])


def ascent(step, rounds, m=M, start=0.0, floor=True):
    """prices of dual ascent; without a floor the outputs may be negative"""
    price, out = start, []
    for _ in range(rounds):
        made = sum(best(price, i, m)[0] if floor else price / a for i, a in enumerate(m))
        price += step * (LOAD - made)
        out.append(price)
    return out


def sweeps(rho, rounds, order=(0, 1), sign=1, together=False):
    """ADMM from zero: outputs, missing, price after every sweep"""
    p, price, out = [0.0, 0.0], 0.0, []
    for _ in range(rounds):
        old = list(p)
        for i in order:
            other = (old if together else p)[1 - i]
            p[i] = least(lambda q: M[i] * q * q / 2 - price * q + rho / 2 * (LOAD - other - q) ** 2, hi=2000)
        missing = LOAD - sum(p)
        price += sign * rho * missing
        out.append((*p, missing, price))
    return out


def closed(run, tol=1e-3):
    """sweeps until the best plan so far is within the tolerance of the best bound"""
    low, high = -np.inf, np.inf
    for k, (a, b, _, price) in enumerate(run, 1):
        low, high = max(low, g(price)), min(high, repaired((a, b)))
        if high - low <= tol * high:
            return k


row = lambda v, d=0: f"{v + 0:,.{d}f}".replace("-", "−")                       # noqa: E731

# ---------------------------------------------------------------------------------------------- the opening and the runs
near(best(16, 0)[0], 80, 1e-3), near(best(16, 1)[0], 320, 1e-3), near(spend((80, 320)), 3200), near(g(16), 3200, 1e-6)
for price in (3.0, 8.0, 15.0):
    near(best(price, 0)[0], 5 * price, 1e-3), near(best(price, 1)[0], 20 * price, 1e-3), near(best(price, 0)[1], 2.5 * price**2, 1e-6), near(best(price, 1)[1], 10 * price**2, 1e-6)
near(sum(best(17, i)[0] for i in (0, 1)), 425, 1e-3), near(0.1 * 25, 2.5), near(17 - 2.5 - 16, -1.5)
one = ascent(0.1, 12)
for a, b in zip(one, (40, -20, 20, 10, 25, 2.5)):
    near(a, b, 1e-3)
assert all(abs(v - 16) > 0.5 for v in ascent(0.1, 300))
near(ascent(0.04, 1)[0], 16), near(ascent(0.04, 2)[1], 16, 1e-3)
P.says("At $17 the areas produce 425 MW, a surplus of 25, and the price falls by $2.50", "From $0 the prices are 40, −20, 20, 10, 25 and 2.50 dollars", "the first correction is $0.04 \\cdot 400 = 16$ dollars")
assert abs(400 - 25 * ascent(0.05, 3)[2]) < 10                                  # run 2 can be won: a step of 0.05, within 10 MW in the fourth round

run3 = sweeps(0.05, 4)
for k, (a, b, miss, price) in enumerate(run3, 1):
    P.says(f"| {k} | {a:.0f} | {b:.0f} | {miss:.0f} | {price:.0f} | {g(price):,.1f} | {repaired((a, b)):,.1f} |")
    last = 0 if k == 1 else run3[k - 2][1]
    near(a, 4 * (price - 0.05 * miss) + 0.2 * (400 - last), 1e-3), near(b, 10 * (price - 0.05 * miss) + 0.5 * (400 - a), 1e-3)                  # the answers on the cards
    near(M[1] * b, price, 1e-4), near(M[0] * a, price + 0.05 * (b - last), 1e-4)                                                               # lines 4 and 5
    near([8, 4, 2, 1][k - 1], 0.05 * (b - last), 1e-4), near([160, 80, 40, 20][k - 1], miss, 1e-3)
P.says("At $8 a plan for 400 MW is paid $3,200, and the areas can earn at most $2.5 \\cdot 8^2 + 10 \\cdot 8^2 = 800$ dollars", "the primal residual is 160, 80, 40 and 20 MW, and the dual residual is 8, 4, 2 and 1 dollars")
near(sum(best(8, i)[1] for i in (0, 1)), 800, 1e-6)

# -------------------------------------------------------------------------------------------------- the step limit
for step in (0.01, 0.03, 0.05, 0.07, 0.079):
    path = ascent(step, 400, start=5.0)
    near(path[-1], 16, 1e-2)
    near((path[0] - 16) / (5 - 16), 1 - 25 * step, 1e-4)
for step in (0.08, 0.081, 0.1):
    e = np.abs(np.array(ascent(step, 6, start=16.5, floor=False)) - 16)
    assert (np.diff(e) > -1e-6).all()
near(ascent(0.08, 5)[2], 32, 1e-2), near(ascent(0.08, 5)[3], 0, 1e-2)
P.says("At 0.08 the price swings between 0 and 32 dollars", "$L = 5 + 20 = 25$ MW per dollar, and the limit $2/L = 0.08$ is exact")
near(1 / M[0] + 1 / M[1], 25)


def stairs(step, rounds, offers=((10, 300), (30, 300)), load=LOAD):
    price, out = 0.0, []
    for _ in range(rounds):
        assert all(abs(price - c) > 1e-9 for c, _ in offers)                    # never at a tie
        price += step * (load - sum(q for c, q in offers if price > c))
        out.append(round(price, 6))
    return out


assert stairs(0.04, 9) == [16, 20, 24, 28, 32, 24, 28, 32, 24]
P.says("16,\\ 20,\\ 24,\\ 28,\\ 32,\\ 24,\\ 28,\\ 32,\\ 24,\\ \\dots", "the residual is 400, 100 or −200 MW")
assert {LOAD - a - b for a in (0, 300) for b in (0, 300)} == {400, 100, -200}   # never zero, so no constant step rests at this load
assert stairs(0.04, 4, load=300) == [12] * 4 and stairs(0.04, 4, load=600) == [24, 36, 36, 36]                                                   # at other loads it does: "need not"
P.says("a constant step need not come to rest", "and for the load of 400 MW in [Section 13.3](#step){.cx-ref} no constant step brings the price to rest")

# the proposition on random blocks: boxes, strongly convex quadratic costs, several shared equations
rng = np.random.default_rng(13)


def block(n):
    R = rng.normal(size=(n, n))
    return R @ R.T + rng.uniform(0.1, 1) * np.eye(n), rng.normal(size=n) * 3, -rng.uniform(0.5, 3, n), rng.uniform(0.5, 3, n)


def reply(H, c, lo, hi, x=None):
    """least of x'Hx/2 + c'x on a box, by coordinate descent"""
    x = np.zeros(len(c)) if x is None else x.copy()
    for _ in range(4000):
        old = x.copy()
        for j in range(len(c)):
            x[j] = np.clip(-(c[j] + H[j] @ x - H[j, j] * x[j]) / H[j, j], lo[j], hi[j])
        if np.abs(x - old).max() < 1e-13:
            break
    return x


for trial in range(6):
    blocks, A = [block(3) for _ in range(3)], [rng.normal(size=(2, 3)) for _ in range(3)]
    b = sum(a @ rng.uniform(lo, hi) for a, (_, _, lo, hi) in zip(A, blocks))    # a point inside every box: Slater's condition
    L = sum(np.linalg.norm(a, 2) ** 2 / np.linalg.eigvalsh(H)[0] for a, (H, *_) in zip(A, blocks))
    lam, dist = np.zeros(2), []
    for _ in range(60000):
        x = [reply(H, c - a.T @ lam, lo, hi) for a, (H, c, lo, hi) in zip(A, blocks)]
        r = b - sum(a @ v for a, v in zip(A, x))
        if np.linalg.norm(r) < 1e-7:
            break
        lam = lam + 1.95 / L * r
    assert np.linalg.norm(r) < 1e-7, (trial, r)
    star, xs = lam, x
    for step in (0.5 / L, 1.95 / L):                                           # the inequality of line 4, round by round
        lam = rng.normal(size=2) * 3
        for _ in range(30):
            x = [reply(H, c - a.T @ lam, lo, hi) for a, (H, c, lo, hi) in zip(A, blocks)]
            fall = sum(np.linalg.eigvalsh(H)[0] * ((v - w) ** 2).sum() for (H, *_), v, w in zip(blocks, x, xs))
            new = lam + step * (b - sum(a @ v for a, v in zip(A, x)))
            assert ((new - star) ** 2).sum() <= ((lam - star) ** 2).sum() - step * (2 - step * L) * fall + 1e-6
            lam = new

# the theorem and both bounds on random convex blocks, one of them only linear, with bounds on the variables
for trial in range(6):
    two, A = [block(3), block(3)], [rng.normal(size=(2, 3)) for _ in range(2)]
    if trial % 2:
        two[1] = (np.zeros((3, 3)), *two[1][1:])
    b = sum(a @ rng.uniform(lo, hi) for a, (_, _, lo, hi) in zip(A, two))
    f = lambda x: sum(v @ H @ v / 2 + c @ v for v, (H, c, *_) in zip(x, two))  # noqa: E731
    ends = []
    for rho in (0.3, 3.0):
        x, lam = [np.zeros(3), np.zeros(3)], np.zeros(2)
        for k in range(6000):
            for i in (0, 1):
                H, c, lo, hi = two[i]
                left = b - A[1 - i] @ x[1 - i]
                x[i] = reply(H + rho * A[i].T @ A[i] + 1e-12 * np.eye(3), c - A[i].T @ lam - rho * A[i].T @ left, lo, hi, x[i])
            r = b - A[0] @ x[0] - A[1] @ x[1]
            lam = lam + rho * r
            if k in (2, 20, 5999):
                low = lam @ b + sum((lambda v: v @ H @ v / 2 + (c - a.T @ lam) @ v)(reply(H + 1e-13 * np.eye(3), c - a.T @ lam, lo, hi)) for a, (H, c, lo, hi) in zip(A, two))
                ends.append((k, low, f(x), np.linalg.norm(r)))
    last = [e for e in ends if e[0] == 5999]
    near(last[0][2], last[1][2], 1e-3), near(last[0][1], last[0][2], 1e-3)
    assert all(e[3] < 1e-4 for e in last) and all(e[1] <= last[0][2] + 1e-6 for e in ends), ends

# --------------------------------------------------------------------------------------------- linear costs and both bounds
p, price, path = [0.0, 0.0], 0.0, []
for _ in range(4):
    for i, c in enumerate((10, 30)):
        p[i] = least(lambda q: (c - price) * q + 0.05 * (LOAD - p[1 - i] - q) ** 2, hi=300)
        p[i] = 300.0 if p[i] > 299.999 else round(p[i], 4)
    price += 0.1 * (LOAD - sum(p))
    path.append(round(price, 3))
assert path == [10, 20, 30, 30] and p == [300, 100], (path, p)
P.says("for $\\rho = 0.1$ the prices are 10, 20, 30, 30")

near(best(8, 0)[0], 40, 1e-3), near(best(8, 1)[0], 160, 1e-3), near(g(8), 2400, 1e-6), near(g(15), 3187.5, 1e-6)
P.says("They give $g(8) = 3{,}200 - 800 = 2{,}400$", "Scaled by $400/240$, they are 133.3 and 266.7 MW and cost $1{,}777.8 + 1{,}777.8 = 3{,}555.6$ dollars")
near(80 * 400 / 240, 133.3, 0.05), near(160 * 400 / 240, 266.7, 0.05), near(spend((400 / 3, 0)), 1777.8, 0.05), near(spend((0, 800 / 3)), 1777.8, 0.05)
gap = repaired((80, 300)) - g(15)
P.says("$g(15) = 6{,}000 - 2{,}812.5 = 3{,}187.5$", f"become {80 * 400 / 380:.1f} and {300 * 400 / 380:.1f} MW and cost ${repaired((80, 300)):,.1f}", f"at most ${gap:.1f}, or {gap / g(15):.2%}, above the optimum")
P.says(f"The outputs 80 and 300 MW themselves cost ${spend((80, 300)):,.0f}", f"its outputs cost ${spend(sweeps(0.2, 1)[0][:2]):,.0f} instead of ${spend((80, 160)):,.0f}, although 40 MW are missing")
near(sweeps(0.2, 1)[0][3], 8, 1e-4)

# ------------------------------------------------------------------------------------------ the penalties, table and figure
first = {rho: sweeps(rho, 40) for rho in (0.01, 0.05, 0.1, 0.2, 1)}
left = {rho: (r[1][3] - 16) / (r[0][3] - 16) for rho, r in first.items()}
P.says("| Missing, MW | " + " | ".join(f"{r[0][2]:,.1f}" for r in first.values()) + " |")
P.says("| Repaired plan, $ | " + " | ".join(f"{repaired(r[0][:2]):,.0f}" for r in first.values()) + " |")
P.says("| Price error left | " + " | ".join(f"{v:.0%}" for v in left.values()) + " |")
P.says("| Sweeps to 0.1% | " + " | ".join(str(closed(r)) for r in first.values()) + " |")
P.says("the first sweep ends at the same price, $3.17", "$\\sqrt{0.2 \\cdot 0.05} = 0.1$"), near(first[0.01][0][3], 3.17, 5e-3), near(first[1][0][3], 3.17, 5e-3)
for rho, step in ((0.05, 0.02), (0.2, 0.02)):
    for (*_, price), v in zip(first[rho], ascent(step, 8)):
        near(price, v, 1e-3)
assert closed(first[0.1]) == min(closed(sweeps(rho, 40)) for rho in np.geomspace(0.005, 2, 40))
js = open(os.path.join(SITE, "assets", "learn", "courses", "large-scale-optimization", "13-admm.js"), encoding="utf8").read()
slider = [float(v) for v in re.search(r"STEPS = \[([^\]]*)\]", js).group(1).split(",")]
assert [rho for rho in slider if closed(sweeps(rho, 40)) == 5] == [0.06, 0.07, 0.08, 0.09, 0.1, 0.125] and min(closed(sweeps(rho, 40)) for rho in slider) == 5
P.says("find the fewest rounds in which the gap closes to 0.1%, and every $\\rho$ that achieves this")
said = {("the price alone", 0.1): None, ("the price alone", 0.02): 5}
for step, rounds in ((0.1, None), (0.02, 5)):
    path, low, high, done = [0.0] + ascent(step, 40), -np.inf, np.inf, None
    for k in range(1, 41):
        out = [best(path[k - 1], i)[0] for i in (0, 1)]
        low, high = max(low, g(path[k]) if path[k] > -1e3 else low), min(high, repaired(out) if sum(out) > 1e-3 else high)
        done = done or (k if np.isfinite(high) and high - low <= 1e-3 * high else None)
    assert done == rounds
    P.says(f"<tr><td>the price alone</td><td>{step}</td><td>{', '.join(row(v) for v in path[1:5])}</td><td>{rounds or 'never'}</td></tr>")
for rho in (0.01, 0.05, 0.1, 1):
    d = 0 if rho == 0.05 else 2
    P.says(f"<tr><td>price and penalty</td><td>{rho}</td><td>{', '.join(row(s[3], d) for s in first[rho][:4])}</td><td>{closed(first[rho])}</td></tr>")

svg = re.search(r'id="fig-two-penalties">(.*?)</figure>', P.raw, re.S).group(1).split("</svg>")
X, Y = lambda v: "%.1f" % (52 + v * 0.625), lambda v: "%.1f" % (266 - v * 0.625)
short = lambda t: t.rstrip("0").rstrip(".") if "." in t else t                 # noqa: E731
for part, rho in zip(svg, (0.01, 1)):
    walk, dots, old = [(0, 0)], [], 0
    for a, b, *_ in first[rho][:8]:
        walk += [(a, old), (a, b)]
        dots.append((a, b))
        old = b
    drawn = [tuple(map(float, q.split())) for q in re.search(r'class="ln ink" d="M([^"]*)"', part).group(1).split("L")]
    assert len(drawn) == len(walk) == 17 and len(re.findall('class="dt ink"', part)) == 8
    for (u, v), (a, b) in zip(drawn, walk):
        near(u, float(X(a)), 0.11), near(v, float(Y(b)), 0.11)
    for (u, v), (a, b) in zip(re.findall(r'class="dt ink" cx="([\d.]+)" cy="([\d.]+)"', part), dots):
        near(float(u), float(X(a)), 0.11), near(float(v), float(Y(b)), 0.11)
    assert f'cx="{short(X(80))}" cy="{short(Y(320))}"' in part and "M52 16L302 266" in part and "M52 266L114.5 16" in part
for a, b in zip(first[0.01][:8], first[1][:8]):
    near(a[3], b[3], 1e-3), near(a[1], b[1], 1e-2)                              # the same prices, the same answers of area 2
P.says("from 19 and 63 megawatts to 67 and 265", "The first sweep jumps to 333 and 63 megawatts", "to 134 and 265 megawatts")
near(first[0.01][0][0], 19, 0.5), near(first[0.01][0][1], 63, 0.5), near(first[0.01][7][0], 67, 0.5), near(first[0.01][7][1], 265, 0.55), near(first[1][0][0], 333, 0.5), near(first[1][7][0], 134, 0.5)

# --------------------------------------------------------------------------------------------- the on-off units, both orders
UNIT = {"G1": lambda q: 30 * q, "G2": lambda q: 1200 + 10 * q if q > 0 else 0.0}
GRID = np.linspace(0, 100, 10001)
COST = {k: np.array([f(q) for q in GRID]) for k, f in UNIT.items()}
dual80 = lambda price: 80 * price + sum((c - price * GRID).min() for c in COST.values())                                                       # noqa: E731
for order, answers, cost, bound in ((("G1", "G2"), [(50, 0), (80, 0)], 2400, 1600), (("G2", "G1"), [(70, 0), (80, 0)], 2000, 800)):
    q, price, log = dict(G1=0.0, G2=0.0), 0.0, []
    for _ in range(6):
        before = dict(q)
        for k in order:
            other = q["G2" if k == "G1" else "G1"]
            q[k] = GRID[np.argmin(COST[k] - price * GRID + 0.5 * (80 - other - GRID) ** 2)]
        r = 80 - q["G1"] - q["G2"]
        price += r
        log.append((q[order[0]], q[order[1]], price, r, q[order[1]] - before[order[1]]))
    assert [l[:2] for l in log[:2]] == answers and all(l[:2] == log[1][:2] and l[3] == 0 == l[4] for l in log[1:]), log
    near(sum(UNIT[k](v) for k, v in q.items()), cost), near(dual80(price), bound, 1e-6), near(price, 30 if cost == 2400 else 10)
least80 = min(UNIT["G1"](80 - v) + UNIT["G2"](v) for v in np.linspace(0, 80, 801))
near(least80, 2000), near(2400 / least80 - 1, 0.2), near(0.5 * 30**2, 450)


def unit(k, price, still_open, rho):
    """the output of least charged cost, exactly: nothing, or the best output of a running unit"""
    fixed, slope = dict(G1=(0, 30), G2=(1200, 10))[k]
    charged = lambda q: (fixed if q > 0 else 0) + (slope - price) * q + rho / 2 * (still_open - q) ** 2                                           # noqa: E731
    running = min(max((price - slope) / rho + still_open, Fraction(0)), Fraction(100))
    value, q = min((charged(q), q) for q in (Fraction(0), running))
    near(float(value), (COST[k] - float(price) * GRID + float(rho) / 2 * (float(still_open) - GRID) ** 2).min(), 1e-4)
    return q


rho, made, price, log = Fraction(1, 10), dict(G1=Fraction(0), G2=Fraction(0)), Fraction(0), []
for _ in range(60):
    for k, other in (("G1", "G2"), ("G2", "G1")):
        made[k] = unit(k, price, 80 - made[other], rho)
    price += rho * (80 - made["G1"] - made["G2"])
    log.append((price, made["G1"], made["G2"]))
assert [l[0] for l in log[:9]] == [8, 16, 24, 20, 18, 26, 20, 18, 26]
assert log[4:7] == [(18, 0, 100), (26, 0, 0), (20, 40, 100)] and all(log[k] == log[k + 3] for k in range(4, 57))                                 # the same three sweeps
assert all(a + b != 80 for _, a, b in log)
P.says("With $\\rho = 0.1$ and G1 first, it repeats the same three sweeps forever, at prices of $20, $18 and $26, and the two outputs never add up to 80 MW", "can stop at a poor plan, or never stop")
P.says("G1 answers 50 MW", "$\\tfrac12 \\cdot 30^2 = 450$", "G2 starts and produces 70", "for $2,400", "for $2,000", "costs 20% more than the optimum", "only $g(30) = 1{,}600$ and $g(10) = 800$")

# ------------------------------------------------------------------------------------------------------ the cells of the page
cells = re.findall(r"```\{\.python\}\n(.*?)```", P.raw, re.S)
assert len(cells) == 5                                                         # four cells, and the solution of an exercise
ns, said = {}, io.StringIO()
with contextlib.redirect_stdout(said):
    for c in cells[:4]:
        exec(c, ns)
P.says(*[l for l in said.getvalue().splitlines() if l.strip()])                # every printed line stands on the page as it was printed
chart = json.loads(re.search(r'class="cx-chart">(.*?)</script>', P.raw).group(1))
for k, s in enumerate(sweeps(0.05, 8)):
    near(chart["series"]["Lower bound"][k], g(s[3]), 0.06), near(chart["series"]["Repaired plan"][k], repaired(s[:2]), 0.06)
week, needs, m = ns["week"], ns["needs"], ns["m"]
whole = linprog(week.q, A_ub=-week.W, b_ub=-needs, method="highs")
assert whole.status == 0
P.says(f"one linear program: {whole.fun:,.1f} M$")
fast = [tuple(float(v.replace(",", "")) for v in l.split()) for l in said.getvalue().split("bound M$   plan M$\n")[1].splitlines()[:4]]
for rho, k, low, high in fast:
    assert low <= whole.fun + 0.06 and high >= whole.fun - 0.06 and high - low <= 1e-3 * high + 0.1
flow, cost, parts, hours = ns["flow"], ns["cost"], ns["parts"], 52 * m.step / 1000
assert all(sum(own[j] for own, *_ in parts) == (2 if flow[j] else 1) for j in range(len(cost)))                                                   # a flow belongs to two regions
carries = [sum(name in row_ for name in m.regions) for row_ in ns["rows"]]     # so do the limits of a link; every other row belongs to one
assert set(carries) == {1, 2} and carries.count(2) == flow.sum() and sum(len(h) for *_, h in parts) == sum(carries)
assert all((week.W.toarray()[i][~flow] == 0).all() for i, k in enumerate(carries) if k == 2)
near(sum(cost[own].sum() for own, *_ in parts), week.q.sum(), 1e-6)


def regional(rho, sweeps_, tol=1e-3):
    """the exchange once more, with the region's quadratic program solved by an active-set-free method: bounds from SciPy"""
    price, z, out = [np.zeros(len(cost)) for _ in parts], np.zeros(len(cost)), []
    for k in range(1, sweeps_ + 1):
        copies = []
        for (own, W, h), pr in zip(parts, price):
            y = np.zeros(len(cost))
            y[own] = ns["qp"]((cost + pr - rho * hours * flow * z)[own], (rho * hours * flow)[own], W, h).x
            copies.append(y)
        z = flow * sum(copies) / 2
        low = high = 0
        for (own, W, h), y, i in zip(parts, copies, range(3)):
            price[i] = price[i] + own * rho * hours * flow * (y - z)
            low += linprog((cost + price[i])[own], A_ub=-W, b_ub=-h, method="highs").fun
            v = np.maximum(0, z)
            high += linprog(cost[own], A_ub=-W, b_ub=-h, bounds=np.c_[np.where(flow, v, 0)[own], np.where(flow, v, np.inf)[own]], method="highs").fun
        near(np.abs(sum(price)[flow]).max(), 0, 1e-7)                          # the prices of a flow add up to zero
        out.append((low, high))
        lo, hi = max(o[0] for o in out), min(o[1] for o in out)
        assert lo <= whole.fun + 1e-4 * whole.fun and hi >= whole.fun - 1e-6 * whole.fun
        if hi - lo <= tol * hi:
            return k
    return None


assert [regional(rho, 60) for rho in (10, 30)] == [int(f[1]) for f in fast[1:3]]
again = linprog(week.q, A_ub=-week.W, b_ub=-needs, method="highs")
bal = [i for i, n in enumerate(ns["rows"]) if n.startswith("balance")]
top_price, top_flow = (-again.ineqlin.marginals[bal] / hours).max(), again.x[flow].max()
near(top_price, 40, 0.05), near(top_flow, 5, 0.01)
P.says("prices reach $40 per megawatt-hour and flows 5 GW")

A = np.array([[1, 1, 1], [1, 1, 2], [1, 2, 2]], float)


def turn(state, rho):
    x, lam = state[:3].copy(), state[3:].copy()
    for i, a in enumerate(A.T):
        rest = -(A @ x - a * x[i])
        x[i] = np.linalg.lstsq(np.r_[a * np.sqrt(rho)].reshape(-1, 1), np.sqrt(rho) * (rest + lam / rho), rcond=None)[0][0]
    return np.r_[x, lam - rho * A @ x]


for rho in (0.01, 1, 100):
    radius = max(abs(np.linalg.eigvals(np.array([turn(e, rho) for e in np.eye(6)]).T)))
    near(radius, 1.0278, 1e-4)                                                 # above one for every penalty, as in the paper
assert np.linalg.matrix_rank(A) == 3                                           # so 0 is the only solution


def turn_strong(state, rho, m):
    """The same sweep with the cost m x^2 / 2 for every block."""
    x, lam = state[:3].copy(), state[3:].copy()
    for i, a in enumerate(A.T):
        rest = -(A @ x - a * x[i])
        x[i] = a @ (rho * rest + lam) / (m + rho * a @ a)
    return np.r_[x, lam - rho * A @ x]


# the example (4.1) of the paper: costs 0.05 x^2 for every block; it still diverges with penalty 1 and settles with a small one
strong = {rho: max(abs(np.linalg.eigvals(np.array([turn_strong(e, rho, 0.1) for e in np.eye(6)]).T))) for rho in (0.001, 1.0)}
near(strong[1.0], 1.0087, 1e-4)
assert strong[0.001] < 1
P.says("Section 4.1 shows that even strongly convex costs do not guarantee convergence for every penalty")
state, big = np.r_[np.ones(3), np.zeros(3)], {}
for k in range(1, 301):
    state = turn(state, 1.0)
    big[k] = abs(state[:3]).max()
P.says(f"rho   1: {big[100]:6,.0f} {big[200]:6,.0f} {big[300]:6,.0f}")

# ------------------------------------------------------------------------------------------------------------ the error analysis
free = ascent(0.1, 4, floor=False)
assert [round(v, 6) for v in free] == [40, -20, 70, -65]
P.says("2. The prices are 40, −20, 70 and −65", "the imbalance is 160, 80, 40 and 20 MW: it halves in every sweep")

# ------------------------------------------------------------------------------------------------------------------- the exercises
other = sweeps(0.2, 2)
P.answers("p-rho", [other[1][3], other[1][2], repaired(other[1][:2])])
for (a, b, miss, price), want in zip(other, ((200, 160, 40, 8), (140, 240, 20, 12))):
    for v, w in zip((a, b, miss, price), want):
        near(v, w, 1e-3)
near(2.5 * 8 + 0.5 * 240, 140), near(4 * 8 + 0.8 * 260, 240), near(g(12), 3000, 1e-6), near(1 / 0.4, 2.5), near(0.2 / 0.4, 0.5), near(1 / 0.25, 4), near(0.2 / 0.25, 0.8)
P.says("$g(12) = 4{,}800 - 1{,}800 = 3{,}000$", "are 147.4 and 252.6 MW and cost $2{,}171.7 + 1{,}595.6 = 3{,}767.3$ dollars", "the outputs cost $4,640; in run 3 they cost $1,280", "a much better plan, $3,250")
near(140 * 400 / 380, 147.4, 0.05), near(240 * 400 / 380, 252.6, 0.05), near(spend((140 * 400 / 380, 0)), 2171.7, 0.05), near(spend((0, 240 * 400 / 380)), 1595.6, 0.05)

three = (0.2, 0.05, 0.04)
price3 = minimize_scalar(lambda v: -g(v, three), bounds=(0, 40), method="bounded").x
near(price3, 8, 1e-3)
near(spend((40, 160, 200), three), 1600), near(g(8, three), 1600, 1e-6)
P.answers("p-step", [price3, 2 / sum(1 / a for a in three), 50])
swing = ascent(0.04, 6, three)
near(swing[0], 16, 1e-3), near(swing[1], 0, 1e-3), near(swing[2], 16, 1e-3), near(sum(16 / a for a in three), 800)
near(ascent(0.02, 1, three)[0], 8, 1e-6)
P.says("with 40, 160 and 200 MW, for $160 + 640 + 800 = 1{,}600$ dollars", "the limit is $2/50 = 0.04$", "where 800 MW are produced, 400 more than needed", "the plan is 35, 140, 175 and 50 MW, for $1,575")
four = min(((spend([q / a / sum(1 / a for a in three) for a in three], three) + 7 * (LOAD - q), LOAD - q) for q in np.linspace(300, 400, 2001)))
near(four[0], 1575, 1e-3), near(four[1], 50, 0.1), near(spend((35, 140, 175), three) + 350, 1575)
for v in np.r_[np.linspace(0, 6.999, 50), np.linspace(7.001, 40, 50)]:
    assert abs(LOAD - 50 * v - (100 if v > 7 else 0)) > 50
assert {LOAD - 50 * 7 - q for q in (0, 100)} == {50, -50}                       # at $7 itself the ends of the offer miss the load too
price, corrections = 0.0, []
for _ in range(400):                                                           # a step that hits $7 exactly, with either end as the answer there
    residual = LOAD - 50 * price - (100 if price > 7 + 1e-9 or (abs(price - 7) < 1e-9 and len(corrections) % 2) else 0)
    price += 0.0175 * residual
    corrections.append(residual)
near(0.0175 * 400, 7), near(min(abs(v) for v in corrections), 50, 1e-6)
P.says("the residual is larger than 50 MW in magnitude", "could rest only at exactly $7", "which leaves a shortage or a surplus of 50 MW as well")
price, seen = 0.0, []
for _ in range(4):
    price += 0.02 * (LOAD - 50 * price - (100 if price > 7 else 0))
    seen.append(round(price, 6))
assert seen == [8, 6, 8, 6]
P.says("the prices are 8, 6, 8, 6 and so on")

wrong = sweeps(0.05, 3, sign=-1)
for k, (a, b, miss, price) in enumerate(wrong, 1):
    P.says(f"| {k} | {a:.0f} | {b:.0f} | {miss:.0f} | {row(price, 1)} |")
P.answers("p-sign", [0.05 * 160, -16])
for rho in (1e-3, 0.005, 0.05, 0.1, 1, 50):                                    # the wrong sign: a real eigenvalue above one for every penalty
    def back(s):
        a = (s[0] - rho * s[1]) / (0.2 + rho)
        b = (s[0] - rho * a) / (0.05 + rho)
        return np.array([s[0] + rho * (a + b), b])
    assert max(np.linalg.eigvals(np.array([back(e) for e in np.eye(2)]).T).real) > 1 + 1e-6
y, q = 0.0, [0.0, 0.0]                                                         # the other sign convention
for _ in range(60):
    for i in (0, 1):
        q[i] = (-y + 0.05 * (400 - q[1 - i])) / (M[i] + 0.05)
    y += 0.05 * (sum(q) - 400)
near(y, -16, 1e-6)

phi = lambda rho, a=0.2, b=0.05: (a * b + rho**2) / ((a + rho) * (b + rho))    # noqa: E731
P.answers("p-best-rho", [np.sqrt(0.01), phi(0.1), 0.01 / (0.25 + 0.05 + 0.01 / 0.05)])
near(minimize_scalar(phi, bounds=(1e-3, 2), method="bounded", options=dict(xatol=1e-8)).x, 0.1, 1e-5)
for _ in range(60):
    a, b, rho = rng.uniform(0.01, 2, 3)
    lam, y, star = 0.0, 0.0, 400 / (1 / a + 1 / b)
    path = []
    for _ in range(5):
        x = (lam + rho * (400 - y)) / (a + rho)
        y = (lam + rho * (400 - x)) / (b + rho)
        lam += rho * (400 - x - y)
        path.append(lam)
        near(lam, b * y, 1e-8 * (1 + abs(lam)))
    near((path[1] - star) / (path[0] - star), phi(rho, a, b), 1e-6), near(phi(rho, a, b), phi(a * b / rho, a, b), 1e-12)
    step = a * b / (a + b + rho + a * b / rho)
    assert phi(rho, a, b) < 1 and step < 1 / (1 / a + 1 / b)
    v = 0.0
    for w in path:
        v += step * (400 - v / a - v / b)
        near(v, w, 1e-6 * (1 + abs(w)))
P.says("$\\varphi(0.1) = 0.02 / 0.045 = 0.444$", "the step is $0.01/0.5 = 0.02$")
near(0.02 / 0.045, phi(0.1)), near(0.25 + 0.05 + 0.2, 0.5)

out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(cells[4], ns)
runs = re.findall(r"\((\d+), ([\d.]+)\)", out.getvalue())
P.answers("p-balance", [float(runs[0][0])])
fixed = [ns["agree"](rho)[0] for rho in (1, 300)]
P.says(f"it needs {runs[0][0]} sweeps instead of {fixed[0]}, and from $\\rho = 300$ it needs {runs[1][0]} instead of {fixed[1]}", f"needs {fixed[0]} sweeps to reach a gap of 0.1%")
assert all(10 <= float(v) <= 40 for _, v in runs)
P.says("$\\rho$ ends between 10 and 40")

# --------------------------------------------------------------------------------------------------------------------- the questions
near(0.05 * 400 / (0.2 + 0.05), 80)
P.says("$80 = 0.05 \\cdot 400 / (m_1 + 0.05)$ and finds $m_1 = 0.2$")
near(sweeps(0.05, 40, together=True)[-1][3], 16, 1e-3)
assert min(abs(s[3] - 16) for s in sweeps(0.2, 60, together=True)[20:]) > 5
low = min((spend((a, b)) + 8 * (400 - a - b) + 0.025 * (400 - a - b) ** 2, a, b) for a in np.linspace(50, 75, 251) for b in np.linspace(230, 270, 401))
P.says(f"At $8 and $\\rho = 0.05$ it is {low[0]:,.0f}, better than $g(8) = 2{{,}}400$")
near(low[0], 2844.4, 0.1)
P.done()
