"""Numbers of session 11: each is computed here from the statement of the problem, then looked for on the page.
Minima come from a search that knows no derivatives and from the zero of the slope; second derivatives also from differences of the function."""
import json
import re

import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import brentq, minimize_scalar

P = Page("energy-optimization/11-convexity")
m3 = lambda v, d=3: f"{0 if abs(v) < 0.5 * 10**-d else v * (1 + 1e-12):.{d}f}".replace("-", "−")      # as the tables and the lab write a number (2.0625 is 2.063)


def lowest(f, a, b):
    return minimize_scalar(f, bounds=(a, b), method="bounded", options=dict(xatol=1e-10))


def hessian(f, x, h=1e-3):
    """second derivatives of f at x, from differences of f"""
    x, n = np.array(x, float), len(x)
    e = np.eye(n) * h
    return np.array([[(f(x + e[i] + e[j]) - f(x + e[i] - e[j]) - f(x - e[i] + e[j]) + f(x - e[i] - e[j])) / (4 * h * h) for j in range(n)] for i in range(n)])


# the cable: 5 for the trench, 2 A for the metal, 18 / A for the losses
C = lambda A: 5 + 2 * A + 18 / A
slope, bend = (lambda A: 2 - 18 / A**2), (lambda A: 36 / A**3)
for A in (0.7, 1, 2, 3, 6, -1.4):
    near((C(A + 1e-5) - C(A - 1e-5)) / 2e-5, slope(A), 1e-6), near((slope(A + 1e-5) - slope(A - 1e-5)) / 2e-5, bend(A), 1e-5 * max(1, abs(bend(A))))
cross = brentq(lambda A: 5 + 2 * A - 18 / A, 0.1, 20)
best = lowest(C, 0.1, 100)
near(cross, 2, 1e-9), near(5 + 2 * cross, 9, 1e-9), near(best.x, 3, 1e-5), near(best.fun, 17, 1e-9), near(slope(3), 0)
near(2 * (3 - 2), 2), near(18 / 2 - 18 / 3, 3), near(C(2), 18)
P.says("At ${A = 2}$ the trench and the metal together cost 9, and so do the losses", "the metal costs 2 more and the losses cost 3 less, so the total falls from 18 to 17")
near(brentq(lambda A: 16 + 2 * A - 18 / A, 0.1, 20), 1, 1e-9), near(lowest(lambda A: C(A) + 11, 0.1, 100).x, 3, 1e-5)
P.says("with a trench of 16 they would cross at ${A = 1}$", "At ${A = 3}$ the slopes 2 and ${-2}$ cancel. The cost is ${5 + 6 + 6 = 17}$")
near(-18 / 3**2, -2), near(2 * 3, 18 / 3)
P.says("${2A = 18/A}$ at ${A = 3}$")

# the second design, and a search that always moves downhill
AL = lambda A: 12 + 0.3 * A + 30 / A
both = lambda A: np.minimum(C(A), AL(A))
near(lowest(AL, 1, 40).x, 10, 1e-4), near(AL(10), 18)
A = 12.0
while (new := min((A - 1e-3, A + 1e-3), key=both)) and both(new) < both(A):
    A = new
near(A, 10, 2e-3)
P.says("${12 + 0.3A + 30/A}$", "where copper costs 17, and at ${A = 10}$, where aluminum costs 18. A search that starts at 12 and always moves downhill ends at 10")
hump = brentq(lambda A: C(A) - AL(A), 3, 9)
assert both(hump) > 17 + (18 - 17) * (hump - 3) / 7 and round(both(hump), 1) == 19.2          # above the chord between the valleys
P.says("rises to 19.2 between them")
near(C(1), 25), near(C(9), 25)
assert all(C(a) <= 25 for a in np.linspace(1, 9, 200))

# the curves of both drawings lie where the functions say
fig1, fig2 = (re.search(r'id="%s">(.*?)</figure>' % i, P.raw, re.S)[1] for i in ("fig-cost", "fig-chords"))
points = lambda svg, cls: [tuple(map(float, q.split())) for q in re.search(r'class="ln %s" d="M([^"]+)"' % cls, svg)[1].split("L")]
x1, y1 = (lambda A: 40 + 59 * A), (lambda c: 262 - 7.8 * c)
for cls, f in (("ink thick", C), ("s4", lambda A: 18 / A), ("s1", lambda A: 5 + 2 * A)):
    for x, y in points(fig1, cls):
        near(y, y1(f((x - 40) / 59)), 0.9 if x < 110 else 0.1)                                   # the curves are steep near the axis
near(float(re.search(r'>1</text>.*?x="([\d.]+)"[^>]*>2</text>', fig1, re.S)[1]), x1(2), 0.5)
copper, either = fig2.split("</svg>")[:2]
for svg, f in ((copper, C), (either, both)):
    for x, y in points(svg, "ink thick"):
        near(y, 196 - 11.6 * (f((x - 34) / 19.2) - 14), 2.5 if x < 70 else 0.2)

# the vote on g, and the Hessians from differences and from the matrices of the page
g, p = (lambda v: v[0] ** 2 + 3 * v[0] * v[1] + v[1] ** 2), (lambda v: v[0] ** 2 + v[0] * v[1] + v[1] ** 2)
near(g((3, 1)), 19), near(g((1, 3)), 19), near(g((2, 2)), 20), near(g((1.7, -1.7)), -(1.7**2))
P.says("The function is 19 at both points and 20 at $(2, 2)$ between them", "the function is ${x^2 - 3x^2 + x^2 = -x^2}$")
for f, H, low, high in ((p, [[2, 1], [1, 2]], 1, 3), (g, [[2, 3], [3, 2]], -1, 5)):
    near(np.abs(hessian(f, (0.3, -1.1)) - H).max(), 0, 1e-6)
    values, vectors = np.linalg.eigh(np.array(H))
    near(values[0], low, 1e-9), near(values[1], high, 1e-9)
    near(abs(vectors[0, 0] + vectors[1, 0]), 0, 1e-9), near(abs(vectors[0, 1] - vectors[1, 1]), 0, 1e-9)          # (1, -1) and (1, 1)
P.says("${2 + 1 = 3}$ and ${2 - 1 = 1}$ for $p$, and ${2 + 3 = 5}$ and ${2 - 3 = -1}$ for $g$")
rng = np.random.default_rng(11)
# the second derivative in a direction d is d' H d, also for a function that is not quadratic
for f in (p, g, lambda v: np.exp(v[0] / 3) * v[1] ** 2 + v[0] ** 4 / 50):
    for _ in range(20):
        x, d = rng.uniform(-2, 2, 2), rng.uniform(-1, 1, 2)
        near((f(x + 1e-3 * d) - 2 * f(x) + f(x - 1e-3 * d)) / 1e-6, d @ hessian(f, x) @ d, 1e-4)
P.says("the second derivative of ${f(x + t\\,d)}$ at ${t = 0}$ is")
for x, y in rng.uniform(-5, 5, (50, 2)):
    near(p((x, y)), ((x + y) ** 2 + x**2 + y**2) / 2, 1e-9), near(x * x + 2 * x * y + y * y, (x + y) ** 2, 1e-9)
W = lambda x: x**2 - x**4
near((W(1e-3) - 2 * W(0) + W(-1e-3)) / 1e-6, 2, 1e-4)
assert W(50) < -6e6
for c, kind in ((1, "convex"), (2, "convex"), (3, "not convex")):
    a, b = 2 - c, 2 + c
    near(np.abs(np.linalg.eigvalsh([[2, c], [c, 2]]) - [a, b]).max(), 0, 1e-9)
    P.says("eigenvalues " + ("[-1. 5.]" if a < 0 else f"[{a}. {b}.]") + f" for c = {c} {kind}: f = {1 - c + 1} at (1, -1)")

# Newton's method: a step from the definition, the runs of the page, and the tests of the algorithm
jump = lambda A: A - slope(A) / bend(A)


def run(A, within, tested=True):
    path = [A]
    while abs(slope(A)) > within and len(path) < 200:
        s = jump(A) - A
        while tested and A + s <= 0:
            s /= 2
        A += s
        path.append(A)
    return path


for A in rng.uniform(0.1, 9, 100):
    near(jump(A), 1.5 * A - A**3 / 18, 1e-9), near(jump(A), A * (27 - A * A) / 18, 1e-9)
    assert (jump(A) > 0) == (A < 27**0.5)
    model = lambda v: C(A) + slope(A) * (v - A) + bend(A) * (v - A) ** 2 / 2
    near(lowest(model, jump(A) - 5, jump(A) + 6).x, jump(A), 1e-3)                           # the lowest point of the parabola
near(27**0.5, 5.196, 5e-4), near(slope(1), -16), near(bend(1), 36), near(16 / 36, 0.444, 5e-4)
P.says("${A_k < \\sqrt{27} \\approx 5.20}$", "The slope is ${2 - 18 = -16}$ and the second derivative 36. The step is ${16/36 = 0.444}$, so ${A_1 = 1.444}$")
one = run(1, 1e-4)
near(len(one) - 1, 6)
for k, A in enumerate(one):
    P.says(f"| {k} | {m3(A)} | {m3(slope(A))} | {m3(C(A))} | {3 - A:.5f} |")
near((3 - one[4]) ** 2 / 2, 0.0044, 5e-5), near((3 - one[5]) ** 2 / 2, 0.00001, 5e-6), near(3 - one[4], 0.0941, 5e-5)
P.says("${0.0941^2/2 = 0.0044}$ and ${0.0044^2/2 = 0.00001}$")
row = lambda name, path, words: P.says(f"<tr><td>{name}</td><td>" + ", ".join(m3(a) for a in path[1:]) + f"</td><td>{words}")
row("1", run(1, 1e-3), "reaches"), row("4", run(4, 1e-3), "passes 3 once"), row("6", run(6, 1e-3, False), "stops"), row("6.5", run(6.5, 1e-3, False), "leaves")
row("6, with the domain test", run(6, 1e-3), "reaches")
near(run(6, 1e-3, False)[-1], -3)
near(slope(-3), 0), near(jump(6), -3)
P.says(f"From 4 the method moves to ${{{1.5 * 4:.0f} - {4**3 / 18:.3f} = {jump(4):.3f}}}$, and from 6 to ${{{1.5 * 6:.0f} - {6**3 / 18:.0f} = {jump(6):.0f}}}$")
assert all(a <= 3 + 1e-12 for a in run(4, 1e-3)[1:])
for start in (1, 6, 100):
    P.says(f"3.0000 from {start}: {len(run(start, 1e-4)) - 1} steps")
P.says("3.0000 from SciPy, cost 17.00 k$ per year")

# the solar park: hour by hour and with the average hour
YEAR = load("island_2025")
grid = np.arange(0.5, 12, 0.0005)
parks = {}
for kind in ("solar", "wind"):
    out = YEAR[kind]
    near(len(out), 8760)
    every, mean = sum(125 * o * o for o in out) / 8760, 125 * (sum(out) / 8760) ** 2
    cost = lambda A, K: 5 + 2 * A + K / A
    a, b = (grid[np.argmin(cost(grid, K))] for K in (every, mean))
    near(a, (every / 2) ** 0.5, 1e-3), near(b, (mean / 2) ** 0.5, 1e-3)
    parks[kind] = dict(K=every, flat=mean, a=(every / 2) ** 0.5, b=(mean / 2) ** 0.5, cost=lambda A, K=every: cost(A, K), ratio=every / mean, mean=out.mean())
s, w = parks["solar"], parks["wind"]
P.says(f"area {s['a']:.2f} from every hour losses {s['K']:.2f} / A real cost {s['cost'](s['a']):.2f} k$ per year",
       f"area {s['b']:.2f} from the average hour losses {s['flat']:.2f} / A real cost {s['cost'](s['b']):.2f} k$ per year",
       f"Is the average output of {100 * s['mean']:.0f}% good enough", f"here {s['ratio']:.1f} times as large", f"a cable that is {100 * (1 - s['b'] / s['a']):.0f}% too thin")
chart = json.loads(re.search(r'class="cx-chart">(.*?)</script>', P.raw, re.S)[1])
for name, K in (("Losses of every hour", s["K"]), ("Losses of the average hour", s["flat"])):
    near(np.abs(np.array(chart["series"][name]) - [5 + 2 * A + K / A for A in chart["x"]]).max(), 0, 1e-3)
near(np.abs(np.array([q[0] for q in chart["marks"]]) - [s["a"], s["b"]]).max(), 0, 1e-3)

# the answer of the assistant
P.says("Newton's method from ${A = 1}$ gives " + ", ".join(m3(a) for a in one[1:6]), "from every start of $\\sqrt{27}$ or more, the first full step leaves it")
# without the two lines that halve a step: from 6 one step and the end, from 100 one step and then a parabola without a lowest point
free = run(6, 1e-4, False)
near(len(free) - 1, 1), near(free[-1], -3, 1e-9), near(jump(100), 150 - 1e6 / 18, 1e-6)
assert abs(slope(jump(100))) > 1e-4 and bend(jump(100)) <= 0
P.says("the program reports ${-3.0000}$ from 6 after one step. From 100 it stops with the message that the parabola has no lowest point")

# the exercises
q = lambda v, c=-4.0: 2 * v[0] ** 2 + c * v[0] * v[1] + 5 * v[1] ** 2 - 4 * v[0] - 8 * v[1]
H = lambda c: np.array([[4, c], [c, 10]], float)
near(np.abs(hessian(q, (1, 2)) - H(-4)).max(), 0, 1e-5)
at = np.linalg.solve(H(-4), [4, 8])
near(np.abs(at - [3, 2]).max(), 0, 1e-9)
assert all(q(at) <= q(at + d) + 1e-12 for d in rng.normal(size=(200, 2)) * 3)
largest = brentq(lambda c: np.linalg.eigvalsh(H(c))[0], 0, 20)
P.answers("p-classify", [q(at), np.linalg.eigvalsh(H(-4))[0], largest])
near(np.linalg.eigvalsh(H(-4))[1], 12, 1e-9), near(np.linalg.det(H(-4)), 24, 1e-9), near(np.linalg.det(H(-8)), -24, 1e-9)
P.says("so ${y = 2}$ and ${x = 3}$. There ${q = 18 - 24 + 20 - 12 - 16 = -14}$", f"that is ${{|c| \\le {largest:.2f}}}$", "For ${c = -8}$ the determinant is ${-24}$")

pipe = lambda A: 5 + 2 * A + 18 / A**2
o = lowest(pipe, 0.2, 50)
P.answers("p-pipe", [brentq(lambda A: 5 + 2 * A - 18 / A**2, 0.1, 20), o.x, o.fun])
near(18**(1 / 3), o.x, 1e-5), near(18 / 1.5**2, 8), near(5 + 2 * 1.5, 8)
P.says(f"The steel costs {2 * o.x:.2f} and the pumping {18 / o.x**2:.2f}, so the total is {o.fun:.2f}")
for K, n in zip(rng.uniform(1, 60, 20), rng.uniform(0.3, 5, 20)):
    a = lowest(lambda A: 5 + 2 * A + K / A**n, 0.05, 80).x
    near(2 * a, n * K / a**n, 1e-3)

log = run(5.5, 1e-3, False)
near(len(log) - 1, 7)
for k, A in enumerate(log):
    P.says(f"| {k} | {m3(A)} | {m3(slope(A))} | {m3(C(A))} |")
fixed = run(5.5, 1e-3)
P.answers("p-converged", fixed[1:3])
near(bend(-3), -4 / 3), near(C(-3), -7)
assert bend(log[1]) < 0 and round(C(log[1])) == -15
P.says("${36/(-27) = -4/3}$", f"The full step is ${{{jump(5.5):.3f} - 5.5 = {jump(5.5) - 5.5:.3f}}}$", f"${{5.5 - {(5.5 - jump(5.5)) / 2:.3f} = {fixed[1]:.3f}}}$",
       f"${{1.5 \\cdot {fixed[1]:.3f} - {fixed[1]:.3f}^3/18 = {fixed[2]:.3f}}}$")

stock = {A: w["cost"](A) for A in (1.5, 2.4, 4.0, 6.3)}
P.answers("p-wind", [w["a"], w["b"], min(stock.values())])
assert min(stock, key=stock.get) == 2.4 and 2.4 < w["a"] < 4.0 and stock[4.0] == sorted(stock.values())[1]
P.says(f"The areas are {w['a']:.2f} and {w['b']:.2f}, so the average hour makes the cable {100 * (1 - w['b'] / w['a']):.1f}% too thin", f"only {w['ratio']:.2f} times the square of the average, against {s['ratio']:.2f} for solar",
       f"It falls up to {100 * w['a']:.0f}&nbsp;mm²", f"They cost {stock[2.4]:.2f} and {stock[4.0]:.2f} k$ per year")

for A in rng.uniform(-8, 8, 100):
    near(3 - (1.5 * A - A**3 / 18), (A + 6) * (A - 3) ** 2 / 18, 1e-9), near((A + 6) * (A - 3) ** 2, A**3 - 27 * A + 54, 1e-9)
for A in np.arange(0.05, 5.196, 0.01):
    path = run(A, 1e-9)
    assert abs(path[-1] - 3) < 1e-6 and all(0 < a <= 3 + 1e-12 for a in path[1:]) and all(b >= a - 1e-12 for a, b in zip(path[1:], path[2:]))
for A in rng.uniform(5.2, 500, 200):
    path = run(A, 1e-9)
    assert abs(path[-1] - 3) < 1e-6 and all(0 < b <= a / 2 for a, b in zip(path, path[1:]) if a >= 27**0.5)
P.answers("p-basin", [(one[5] + 6) / 18, 1.5 * 45**0.5 - 45**1.5 / 18])
near(1.5 * 45**0.5 - 45**1.5 / 18, -(45**0.5), 1e-9)
P.says("${\\sqrt{45} = 6.71}$")

# the questions
near(100 * 2 * 0.02 / 9, 0.44, 5e-3), near(100 * (18 / 2 - 18 / 2.02) / 9, 1, 0.02)
P.says("trench and metal together rise by only 0.44%")
F = lambda x: x * x / (1 + x * x)
assert F(2.001) - 2 * F(2) + F(1.999) < 0 and all(F(b) > F(a) for a, b in zip(np.arange(0, 9, 0.1), np.arange(0.1, 9, 0.1)))
R = lambda x: (1 + x * x) ** 0.5
for x in (0.4, 1.3, -2):
    d1, d2 = (R(x + 1e-4) - R(x - 1e-4)) / 2e-4, (R(x + 1e-4) - 2 * R(x) + R(x - 1e-4)) / 1e-8
    near(x - d1 / d2, -(x**3), 1e-4)
loss = hessian(lambda v: v[0] ** 2 / v[1], (1.3, 2.1), 1e-4)
near(np.linalg.det(loss), 0, 1e-5), near(np.linalg.eigvalsh(hessian(lambda v: v[0] * v[1], (1.3, 2.1)))[0], -1, 1e-6), near(np.linalg.eigvalsh(hessian(lambda v: v[0] * v[1], (1.3, 2.1)))[1], 1, 1e-6)
assert np.trace(loss) > 0
P.says("has the eigenvalues 1 and ${-1}$")

# the theorem and the test on random functions: a quadratic without a negative eigenvalue has its minimum where its gradient is zero
for _ in range(50):
    M = rng.normal(size=(3, 3))
    Q, c = M @ M.T + 0.1 * np.eye(3), rng.normal(size=3)
    f = lambda v: v @ Q @ v / 2 + c @ v
    z = np.linalg.solve(Q, -c)
    assert np.linalg.eigvalsh(Q)[0] > 0 and all(f(z) <= f(z + d) for d in rng.normal(size=(50, 3)))
P.done()
