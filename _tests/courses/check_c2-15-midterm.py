"""Practice midterm of the second course: every number of the statements and of the solutions, computed from the data of each problem by hand formulas in
exact fractions and a second time by a solver. Every optimum, every vector of multipliers and every certificate is shown to be the only one."""
import itertools
import re
from fractions import Fraction as F

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("large-scale-optimization/15-midterm")
exam, solutions = P.raw.split("{#solutions}")


def part(name, text=P.raw):
    return re.search(r"\{#%s\}(.*?)(?=\n#{2,3} |\n<details|\Z)" % name, text, re.S).group(1)


def drawing(name):
    return re.search(r'id="%s">(.*?)</svg>' % name, P.raw, re.S).group(1)


def only(expression, constraints, want, tol=1e-6):
    """the expression takes this value everywhere on the set"""
    for sense in (cp.Minimize, cp.Maximize):
        near(cp.Problem(sense(expression), constraints).solve(solver=cp.HIGHS), want, tol)


def numbers(name):
    """every number of the statement of a problem, in order; indices, points and the number of the problem left out"""
    text = re.sub(r"^.*?\n", "", part(name, exam)).split("\n:::")[0]
    text = re.sub(r"\((\d+) points( each)?\)|[xyszu]_\d|\\(theta|pi|sigma|lambda)_\d|\^\d|Laundry \d|laundry \d", " ", text.replace("{,}", ","))
    text = re.sub(r"\\tfrac\{(\d+)\}\{?(\d)\}?|\\tfrac(\d)(\d)", lambda m: " %s %s " % (m[1] or m[3], m[2] or m[4]), text)
    return [float(v.replace(",", "")) for v in re.findall(r"\d[\d,]*\d(?:\.\d+)?|\d(?:\.\d+)?", text)]


# ---- the frame: points and minutes of the problems and of their parts, in the exam and in the solutions
heads = re.findall(r'\.cx-prob data-kind="([a-z]+)" data-min="(\d+)" data-points="(\d+)" data-after="([\d, ]+)"\}\s*### .*?\{#(p-[a-z]+)\}', P.raw)
near(len(heads), 5)
blueprint = [(12, "1, 6, 7, 8, 9, 10, 11, 12"), (14, "2, 3, 5"), (14, "3, 4, 10"), (15, "6, 7, 8"), (15, "9, 11, 12")]
assert [(int(m), after) for _, m, _, after, _ in heads] == blueprint
near(sum(int(p) for _, _, p, _, _ in heads), 100)
near(sum(int(m) for m in re.findall(r'\{\.cx-seg data-min="(\d+)"', P.raw)), 75)
folds = re.split(r"<details", solutions)[1:]
near(len(folds), 5)
for (_, _, p, _, name), fold in zip(heads, folds):
    text = part(name, exam)
    parts = 3 * [int(x) for x in re.findall(r"\((\d+) points each\)", text)] + [int(x) for x in re.findall(r"\((\d+) points\)", text)]
    near(sum(parts), int(p))
    assert "<small>%s points</small>" % p in fold
    steps = re.findall(r"\n\*(\d+) points( for each model)?: (.*?)\*\n", fold, re.S)
    given = []
    for total, each, line in steps:
        near(sum(int(x) for x in re.findall(r"\((\d+)\)", line)), int(total))
        given += [int(total)] * (3 if each else 1)
    assert given == parts, (name, given, parts)               # the same points for the same part, in the same order

# ---- problem 1
assert numbers("p-models") == [300, 15, 8000, 200]
P.says("up to nine geothermal wells", "nine yes-or-no decisions and nine sizes", "Forty dairies", "40 separate linear programs", "each of the seven days", "seven limits involve all dairies")
P.says("power of 15 pumps", "only 15 variables", "at 8,000 junctions, both now and after a break in any one of 200 pipes", f"8,000 · 201 = {8000 * (200 + 1):,} limits")

# ---- problem 2: the set Y of part (c) from its inequalities, then both right-hand sides by the rays and points and by the program itself
AT, c = [(F(1), F(-5)), (F(1), F(-2))], [F(3), F(6)]
rows = [(a, r) for a, r in zip(AT, c)] + [((F(-1), F(0)), F(0)), ((F(0), F(-1)), F(0))]


def meet(p, q):
    (a, b), r = p
    (d, e), s = q
    det = a * e - b * d
    return None if det == 0 else ((r * e - b * s) / det, (a * s - r * d) / det)


inside = lambda y, rows: all(a[0] * y[0] + a[1] * y[1] <= r for a, r in rows)
points = {y for y in (meet(p, q) for p, q in itertools.combinations(rows, 2)) if y and inside(y, rows)}
assert points == {(0, 0), (3, 0), (8, 1)}
cone = [(a, F(0)) for a, _ in rows]
slice_ = ((F(1), F(1)), F(1))                                 # directions with components that add up to 1
rays = {y for y in (meet(p, slice_) for p in cone) if y and inside(y, cone)}
assert rays == {(0, 1), (F(2, 3), F(1, 3))}
P.says("$Y$ has the extreme points $(0, 0)$, $(3, 0)$, $(8, 1)$ and the extreme rays $(0, 1)$, $(2, 1)$")


assert numbers("p-value") == [0, 0, 0, 0, 0, 0, 3, 0, 8, 1, 0, 1, 2, 1, 10, 35, 10, 15]
P.says("the extreme points $y^1, \\dots, y^K$ and the extreme rays $r^1, \\dots, r^L$", "with $\\alpha, \\beta \\ge 0$ and $\\sum_k \\alpha_k = 1$", "contains no line, because $y \\ge 0$", "because $\\beta_\\ell \\ge 0$ and $b^\\top r^\\ell \\le 0$")
P.says("are nonnegative and add up to 1", "It is finite, and line 1 gives $v(b) = \\max_k\\, b^\\top y^k$", "The ray satisfies $r^\\ell \\ge 0$, $A^\\top r^\\ell \\le 0$ and $b^\\top r^\\ell > 0$", "and $\\pi \\ge 0$ do not contain $x$")
P.says("for $b = (10, -35)$ and for $b = (10, -15)$", "For $b = (10, -35)$ they give", "For $b = (10, -15)$ the ray", "**Check.** For $b = (10, -15)$", "An answer of 65", "the value 45 (2)", "Line 4 fails", "conditions (2), line 4 (1)", "gets 4 of them")


def value(b):
    if any(b[0] * r[0] + b[1] * r[1] > 0 for r in ((0, 1), (2, 1))):
        return None
    return max(b[0] * y[0] + b[1] * y[1] for y in points)


for b, want in (((10, -35), 45), ((10, -15), None)):
    assert value(b) == want
    x = cp.Variable(2, nonneg=True)
    pr = cp.Problem(cp.Minimize(np.array([3, 6]) @ x), [np.array([[1, 1], [-5, -2]]) @ x >= np.array(b)])
    pr.solve(solver=cp.HIGHS)
    if want is None:
        assert pr.status in ("infeasible", "infeasible_or_unbounded")
    else:
        near(pr.value, want)
P.says("they give −35 and 20 − 35 = −15", f"The extreme points give 0, {10*3} and {10*8} − 35 = {10*8 - 35}, so $v(b) = 45$", f"the ray $(2, 1)$ gives 20 − 15 = {2*10 - 15} > 0", f"alone would give {10*8 - 15}")
near(max(10 * y[0] - 15 * y[1] for y in points), 65)
rng = np.random.default_rng(15)                               # the statement of (a) and (b) on random programs with two rows
seen = [0, 0]
for _ in range(60):
    A2 = rng.integers(-4, 5, (2, 3)).astype(float)
    c2 = rng.integers(1, 9, 3).astype(float)
    b2 = rng.integers(-6, 9, 2).astype(float)
    lines = [(tuple(F(int(v)) for v in A2[:, j]), F(int(c2[j]))) for j in range(3)] + rows[2:]
    corner2 = {y for y in (meet(p, q) for p, q in itertools.combinations(lines, 2)) if y and inside(y, lines)}
    cone2 = [(a, F(0)) for a, _ in lines]
    rays2 = {y for y in (meet(p, slice_) for p in cone2 if any(p[0])) if y and inside(y, cone2)}
    x = cp.Variable(3, nonneg=True)
    pr = cp.Problem(cp.Minimize(c2 @ x), [A2 @ x >= b2])
    pr.solve(solver=cp.HIGHS)
    dot = lambda y: float(b2[0] * y[0] + b2[1] * y[1])
    if any(dot(r) > 0 for r in rays2):
        assert pr.status != "optimal"
        seen[0] += 1
    else:
        near(pr.value, max(dot(y) for y in corner2), 1e-6)
        seen[1] += 1
assert min(seen) > 5

# ---- problem 3, the permit: a certificate, the only one with the multiplier 1 for the permit, and the smallest permit
G, h = np.array([[1, 1], [-3, -1], [0, -1]]), np.array([50, -100, -20])
y = cp.Variable(3, nonneg=True)
farkas = [G.T @ y == 0, y[1] == 1]
for i, want in enumerate((3, 1, 2)):
    only(y[i], farkas, want)
near(3 * 50 - 100 - 2 * 20, 10)
x = cp.Variable(2, nonneg=True)
pr = cp.Problem(cp.Minimize(0), [G @ x >= h])
pr.solve(solver=cp.HIGHS)
assert pr.status in ("infeasible", "infeasible_or_unbounded")
permit = 3 * x[0] + x[1]
load = [x[0] + x[1] >= 50, x[1] <= 20]
least = cp.Problem(cp.Minimize(permit), load).solve(solver=cp.HIGHS)
near(least, 110)
only(x[0], load + [permit <= least], 30), only(x[1], load + [permit <= least], 20)
assert numbers("p-permit") == [50, 3, 1, 50, 3, 100, 20, 0, 1, 40, 50, 2, 11, 2, 9, 290, 10, 20, 13, 3, 2, 3, 1, 3, 7, 3, 1, 3, 2, 3, 6]
P.says("$x_1 + x_2 \\ge 50$, $-3x_1 - x_2 \\ge -100$ and $-x_2 \\ge -20$", "satisfies the cut $x_1 + x_2 \\le 6$")
P.says("at least 50 MW", "emits 3 kg of nitrogen oxides, and one from gas emits 1 kg", "With the multipliers $(3, 1, 2)$", "3 − 3 = 0 for $x_1$ and 3 − 1 − 2 = 0 for $x_2$", f"The right side is {3*50} − 100 − {2*20} = 10", "$0 \\ge 10$")
P.says(f"$0 \\ge {3*50 - 2*20} - E$", f"no dispatch exists for $E < {least:.0f}$", "the dispatch $(30, 20)$", "30 + 20 = 50 and 3 · 30 + 20 = 110", "10 kg an hour")

# ---- problem 3, the orchard: the dictionary, the cut, the pivot and the best plan
worth, use, have = (F(40), F(50)), [(F(2), F(1)), (F(1), F(2))], (F(11), F(9))
for s1, s2 in itertools.product((F(0), F(1), F(5, 2)), repeat=2):
    x1, x2 = F(13, 3) - F(2, 3) * s1 + F(1, 3) * s2, F(7, 3) + F(1, 3) * s1 - F(2, 3) * s2
    assert 2 * x1 + x2 + s1 == 11 and x1 + 2 * x2 + s2 == 9
    assert 40 * x1 + 50 * x2 == 290 - 10 * s1 - 20 * s2
    s3 = 6 - x1 - x2
    assert s3 == F(-2, 3) + F(1, 3) * s1 + F(1, 3) * s2
    assert s1 == 2 + 3 * s3 - s2 and x1 == 3 - 2 * s3 + s2 and x2 == 3 + s3 - s2     # the new dictionary, the same points
    assert 40 * x1 + 50 * x2 == 270 - 30 * s3 - 10 * s2
near(F(10) / F(1, 3), 30), near(F(20) / F(1, 3), 60)
near(F(13, 3) + F(7, 3), F(20, 3)), near(F(11 + 9, 3), F(20, 3))
near(290 - 30 * F(2, 3), 270), near(40 * 3 + 50 * 3, 270)
P.says("2x_1 + x_2 \\le 11", "x_1 + 2x_2 \\le 9", "A heater protects 40 trees, a fan 50", "z &= 290 - 10s_1 - 20s_2", "x_1 &= \\tfrac{13}{3} - \\tfrac23 s_1 + \\tfrac13 s_2", "x_2 &= \\tfrac73 + \\tfrac13 s_1 - \\tfrac23 s_2")
P.says("$x_1 + x_2 \\le \\tfrac{20}{3}$", "13/3 + 7/3 = 20/3", "s_3 = 6 - x_1 - x_2 = -\\tfrac23 + \\tfrac13 s_1 + \\tfrac13 s_2", "10 / (1/3) = 30 for $s_1$ and 20 / (1/3) = 60 for $s_2$", "$s_1 = 2 + 3s_3 - s_2$")
P.says("z &= 270 - 30s_3 - 10s_2", "x_1 &= 3 - 2s_3 + s_2", "x_2 &= 3 + s_3 - s_2", "s_1 &= 2 + 3s_3 - s_2", "3 heaters and 3 fans and protects 270 trees", "30 · 2/3 = 20, from 290 to 270", "40 · 3 + 50 · 3 = 270")
M, r = np.array([[2, 1], [1, 2]]), np.array([11, 9])
for extra, z, plan, price in (([], 290, (13 / 3, 7 / 3), (10, 20)), ([(1, 1, 6)], 270, (3, 3), (0, 10, 30))):
    A3 = np.vstack([M] + [e[:2] for e in extra])
    b3 = np.append(r, [e[2] for e in extra])
    near(cp.Problem(cp.Maximize(np.array([40, 50]) @ x), [A3 @ x <= b3]).solve(solver=cp.HIGHS), z)
    for i in (0, 1):
        only(x[i], [A3 @ x <= b3, np.array([40, 50]) @ x >= z], plan[i], 1e-5)
    u = cp.Variable(len(b3), nonneg=True)
    for i, want in enumerate(price):
        only(u[i], [A3.T @ u >= np.array([40, 50]), b3 @ u <= z], want, 1e-5)
whole = [(i, j) for i in range(12) for j in range(12) if 2 * i + j <= 11 and i + 2 * j <= 9]
assert all(i + j <= 6 for i, j in whole)
ranked = sorted((40 * i + 50 * j for i, j in whole), reverse=True)
assert ranked[0] == 270 > ranked[1]
draw = drawing("fig-exam-cut")
circles = [(k, float(p), float(q)) for k, p, q in re.findall(r'<circle class="dt ([a-z ]+)" cx="([\d.]+)" cy="([\d.]+)"', draw)]
assert len(circles) == len(whole) + 1
(x0, y0) = max(((p, q) for _, p, q in circles), key=lambda v: v[1] - v[0])          # the plan (0, 0)
best = [(p, q) for k, p, q in circles if k == "cx"][0]
unit = (best[0] - x0) / 3
at = lambda u, v: (x0 + unit * float(u), y0 - unit * float(v))
want = [at(i, j) for i, j in whole] + [at(F(13, 3), F(7, 3))]
for u, v in want:
    assert any(abs(u - p) < 0.11 and abs(v - q) < 0.11 for _, p, q in circles)
ring = [(p, q) for k, p, q in circles if "ring" in k][0]
near(ring[0], at(F(13, 3), 0)[0], 0.11), near(ring[1], at(0, F(7, 3))[1], 0.11)
triangle = [float(v) for v in re.search(r'<path class="fl warn" d="([^"]+)"', draw).group(1).replace("M", " ").replace("L", " ").replace("Z", " ").split()]
for (u, v), k in zip(((5, 1), (F(13, 3), F(7, 3)), (3, 3)), (0, 2, 4)):
    near(triangle[k], at(u, v)[0], 0.11), near(triangle[k + 1], at(u, v)[1], 0.11)

# ---- problem 4: both hours, both cuts, the two masters
q, K, D, price = np.array([20, 80]), 45, (75, 115), 40
W = np.array([[1, 1], [-1, 0], [0, -1]])


def hour(d, res):
    pr = cp.Problem(cp.Minimize(q @ x), [W @ x >= np.array([d, -res, -K])])
    pr.solve(solver=cp.HIGHS)
    return pr.value if pr.status == "optimal" else None


by_hand = lambda d, res: None if res + K < d else (20 * min(d, res) + 80 * max(0, d - res))
near(hour(75, 50), 3000), near(by_hand(75, 50), 3000), near(50 * 20 + 25 * 80, 3000)
only(x[0], [W @ x >= np.array([75, -50, -K]), q @ x <= 3000], 50), only(x[1], [W @ x >= np.array([75, -50, -K]), q @ x <= 3000], 25)
pi = cp.Variable(3, nonneg=True)
for i, want in enumerate((80, 60, 0)):
    only(pi[i], [W.T @ pi <= q, np.array([75, -50, -45]) @ pi >= 3000], want, 1e-5)
near(80 * 75 - 60 * 50 - 0 * 45, 3000)
cut = lambda res: 80 * 75 - 60 * res
for res in range(50, 121):
    assert cut(res) <= by_hand(75, res) + 1e-9
    assert (by_hand(115, res) is None) == (115 - res - 45 > 0) == (res < 70)
near(cut(50), by_hand(75, 50))
assert hour(115, 50) is None and hour(115, 70) is not None
rays4 = [r for r in itertools.product((0, 1), repeat=3) if any(r) and all(W.T @ np.array(r) <= 0)]     # the certificate is the only extreme ray with a positive value
assert [r for r in rays4 if 115 * r[0] - 50 * r[1] - 45 * r[2] > 0] == [(1, 1, 1)]
near(115 - 50 - 45, 20)
total = {res: price * res + by_hand(75, res) + by_hand(115, res) for res in range(70, 121)}
near(total[85], 9000), near(price * 50, 2000)
near(hour(75, 85) + hour(115, 85) + 40 * 85, 9000)
master = lambda res: price * res + max(0, cut(res))
near(min(range(70, 121), key=master), 100), near(master(100), 4000)
assert sum(abs(master(v) - 4000) < 1e-9 for v in range(70, 121)) == 1
res, th = cp.Variable(), cp.Variable(2, nonneg=True)
con = [res >= 70, res <= 120, th[0] >= 6000 - 60 * res]
near(cp.Problem(cp.Minimize(price * res + cp.sum(th)), con).solve(solver=cp.HIGHS), 4000)
only(res, con + [price * res + cp.sum(th) <= 4000], 100, 1e-5)
near(cp.Problem(cp.Minimize(price * res + cp.sum(th) + cp.square(res - 85)), con).solve(solver=cp.CLARABEL), 4200, 1e-3)
near(res.value, 95, 1e-3)
near(-20 + 2 * (95 - 85), 0), near(master(95) + 10 ** 2, 4200)
assert min(total.values()) >= 4200                            # both numbers lie below the least cost; only one of them is proven to
assert numbers("p-steam") == [50, 120, price, q[0], K, q[1], *D, q[0], q[1], K, 0, price, 50, 120, 0, 50, 50, 50, 85, 9000, 100, 4000, 85, 85, 4200]
P.says("The pipe delivers 50 MW and the old boilers the other 25 MW", "so $(80, 60, 0)$ is feasible for the dual at every $x$", "its value $6{,}000 - 60x$ is at most", "At $x = 50$ the two are equal", "At $x = 50$ the sum of the three rows", "the ray $(1, 1, 1)$", "The plan $x = 50$ cannot be operated", "The plan $x = 85$ can, so \\$9,000 is the upper bound")
P.says("Up to 100 MW the estimate is $\\theta_1 = 6{,}000 - 60x$", "The lower bound is \\$4,000", "The \\$4,200 includes", "moves to 100 MW", "points: $x = 95$ (2)", "At $x = 85$ the first gives", "asks for 85 ≥ 70")
P.says("the gap in dollars before any cut", "Which of the two values proves a lower bound on the least cost", "why does the other one prove nothing")
P.says("between 50 and 120, for \\$40 per megawatt", "\\$20/MWh", "produce up to 45 MW at \\$80/MWh", "$D = 75$ MW in the first and $D = 115$ MW in the second", "$x = 85$ costs \\$9,000", "to $x = 100$, and its value is \\$4,000", "$(x - 85)^2$", "Its value is \\$4,200")
P.says(f"50 · 20 + 25 · 80 = \\${50*20 + 25*80:,}", "so $\\pi_1 = 80$", "$\\pi_2$ = 80 − 20 = 60", "$\\pi_3 = 0$", "80 − 60 ≤ 20, 80 − 0 ≤ 80, and none is negative", "80 · 75 − 60 · 50 − 0 · 45 = 3,000", "\\theta_1 \\ge 80 \\cdot 75 - 60x = 6{,}000 - 60x", "$\\pi_1 - \\pi_2 \\le 20$, $\\pi_1 - \\pi_3 \\le 80$")
P.says("$0 \\ge 115 - 50 - 45 = 20$", "$0 \\ge 70 - x$, or $x \\ge 70$", f"40 · 50 = \\${40*50:,}", f"The gap is \\${9000 - 2000:,}", f"2,000 + 3,000 = \\${2000 + 3000:,}", "60 − 40 = \\$20", "$-20 + 2(x - 85)$ vanishes at $x = 95$", f"a penalty of \\${(95 - 85)**2}", f"$\\theta_1 \\ge {cut(85)}$", f"75 · 20 = \\${75*20:,}")
draw = drawing("fig-exam-first-hour")
path = lambda cls: [float(v) for v in re.search(r'<path class="%s" d="([^"]+)"' % cls, draw).group(1).replace("M", " ").replace("L", " ").replace("Z", " ").split()]
true, dashed, strip = path("ln cx thick"), path("ln ink dash"), path("fl warn")
sx, sy = (true[2] - true[0]) / 25, (true[3] - true[1]) / 1500
X, Y = lambda v: true[0] + sx * (v - 50), lambda v: true[1] + sy * (3000 - v)
for u, v, px, py in zip((50, 75, 120), (by_hand(75, 50), by_hand(75, 75), by_hand(75, 120)), true[::2], true[1::2]):
    near(px, X(u), 0.11), near(py, Y(v), 0.11)
for u, v, px, py in zip((50, 100, 120), (cut(50), cut(100), 0), dashed[::2], dashed[1::2]):
    near(px, X(u), 0.11), near(py, Y(v), 0.11)
near(strip[0], X(50), 0.11), near(strip[2], X(70), 0.11)

# ---- problem 5 (a): the smallest constant, the plans that a smaller one loses, the relaxation
allowed = lambda p, on, big: p >= 40 - big * (1 - on)
grid = [F(k, 2) for k in range(10, 121)]                      # 5 to 60 bar
real = [(p, on) for p in grid for on in (0, 1) if on == 0 or p >= 40]
assert all(allowed(p, on, 35) for p, on in real) and not all(allowed(p, on, F(69, 2)) for p, on in real)
lost = [(p, on) for p, on in real if not allowed(p, on, 20)]
assert all(on == 0 for _, on in lost) and min(lost)[0] == 5 and max(lost)[0] == F(39, 2)
for big, want in ((35, 0.8), (350, 0.98)):
    near(1 - 7 / big, want)
    u = cp.Variable()
    near(cp.Problem(cp.Maximize(u), [33 >= 40 - big * (1 - u), u >= 0, u <= 1]).solve(solver=cp.HIGHS), want)
P.says("the lowest pressure of 5 bar", "With $M = 20$ the model requires 20 bar", "At $p = 33$ the relaxation", "With $M = 35$ this gives", "points: 35 with the reason", "The answer 40 is valid", "gets 1 of the first 2 points")
P.says("$p \\ge 40 - M(1 - u)$", "between 5 and 60 bar", "$p \\ge 40 - M$", "So $M = 35$ is the smallest", "between 5 and 20 bar", "$M(1 - u) \\ge 7$", "$u \\le 0.8$; with $M = 350$ it gives $u \\le 0.98$")

# ---- problem 5 (b): the answers, the dual function, the step, and the least cost by trying both states
gain = lambda lam: (max(0, 100 * (lam - 20) - 1500), max(0, 80 * (lam - 40)))
g = lambda lam: 120 * lam - sum(gain(lam))
near(gain(38)[0], 300), near(gain(38)[1], 0), near(g(38), 4260), near(38 + 0.2 * (120 - 100), 42), near(g(42), 4180)
least = min(on * 1500 + 20 * 100 * on + 40 * (120 - 100 * on) for on in (0, 1) if 0 <= 120 - 100 * on <= 80)
assert g(42) < g(38) < least == 4300
P.says("\\$1,500", "$\\lambda = 38$ \\$/MWh", "step size of 0.2", "the value \\$4,180", "100 · (38 − 20) − 1,500 = \\$300", "38 · 120 − 300 = \\$4,260", "120 − 100 = 20 MW", "38 + 0.2 · 20 = \\$42/MWh", "the highest one, \\$4,260")

# ---- problem 5 (c), (d): the restricted master, its price, both reduced costs, the bound
plans = [(0, 900, 60), (0, 500, 100), (1, 700, 50)]


def restricted(plans):
    w = cp.Variable(len(plans), nonneg=True)
    cost, use = np.array([p[1] for p in plans]), np.array([p[2] for p in plans])
    one = [sum(w[i] for i, p in enumerate(plans) if p[0] == b) == 1 for b in (0, 1)]
    return w, one + [use @ w <= 130], cost @ w


w, con, cost = restricted(plans)
near(cp.Problem(cp.Minimize(cost), con).solve(solver=cp.HIGHS), 1400)
for i, want in enumerate((0.5, 0.5, 1)):
    only(w[i], con + [cost <= 1400], want, 1e-5)
lam, sig = cp.Variable(nonneg=True), cp.Variable(2)
dual = [sig[b] <= f + lam * a for b, f, a in plans]
near(cp.Problem(cp.Maximize(cp.sum(sig) - 130 * lam), dual).solve(solver=cp.HIGHS), 1400)
for what, want in ((lam, 10), (sig[0], 1500), (sig[1], 1200)):
    only(what, dual + [cp.sum(sig) - 130 * lam >= 1400], want, 1e-5)
new = [(0, 640, 80), (1, 900, 25)]
reduced = [f + 10 * a - s for (b, f, a), s in zip(new, (1500, 1200))]
near(reduced[0], -60), near(reduced[1], -50)
near(1400 + sum(reduced), 1290), near(640 + 800 + 900 + 250 - 10 * 130, 1290)
w, con, cost = restricted(plans + new)
later = cp.Problem(cp.Minimize(cost), con).solve(solver=cp.HIGHS)
assert 1290 <= later < 1400
assert numbers("p-prices") == [1, 0, 40, 40, 1, 5, 60, 20, 0, 1, 33, 350, 100, 1500, 20, 80, 40, 120, 38, 0.2, 4180, 130] + [v for _, f, a in plans for v in (f, a)] + [1400, 10, 1500, 1200] + [v for _, f, a in new for v in (f, a)] + [1400]
P.says("At this price laundry 1 answers", "laundry 2 with one for", "above \\$1,400? (4", "so it runs at 100 MW", "Laundry 2 has one plan, with weight 1", "The weights of laundry 1 are ½ and ½", "and the upper bound is \\$1,400", "cannot be above \\$1,400", "at $\\lambda = 10$: 1,440")
P.says("each with a linear program of its own", "State both bounds on the least cost after this round", "and the price is not negative")     # plans of a linear program may be mixed
P.says("at most 130 MWh", "| Laundry 1, first plan | \\$900 | 60 MWh |", "| Laundry 1, second plan | \\$500 | 100 MWh |", "| Laundry 2, first plan | \\$700 | 50 MWh |", "The value of this master is \\$1,400", "$\\lambda = 10$ \\$/MWh", "$\\sigma_1 = 1{,}500$ and $\\sigma_2 = 1{,}200$", "\\$640 and 80 MWh", "\\$900 and 25 MWh")
P.says(f"leaves {130 - 50} MWh", "½ · 60 + ½ · 100 = 80", f"450 + 250 + 700 = \\${450 + 250 + 700:,}", "900 + 600 = 1,500, 500 + 1,000 = 1,500 and 700 + 500 = 1,200", "1,500 + 1,200 − 10 · 130 = 1,400", "640 + 800 = 1,440 and 900 + 250 = 1,150", f"${reduced[0]}$ and ${reduced[1]}$ dollars", "1,400 − 60 − 50 = \\$1,290", "1,440 + 1,150 − 10 · 130 = 1,290")
P.done()
