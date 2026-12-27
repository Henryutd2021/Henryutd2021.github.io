"""Readiness check of the second course: every answer, tolerance and named slip, computed here from the statement of the problem with a solver,
by enumeration or on a grid; then the two programs of the page are run, the function with the page's own solution and with the usual wrong versions."""
import itertools
import json
import os
import re

import cell
import numpy as np
from page_numbers import SITE, Page, near
from scipy.optimize import linprog

P = Page("large-scale-optimization/readiness")


def plain(text):
    """a formula in one piece: without the braces and the gaps that say where it may break on a phone"""
    return re.sub(r"\{((?:[^{}$]|\{[^{}$]*\})* (?:[=<+-]|\\[a-z]+) (?:[^{}$]|\{[^{}$]*\})*)\}", r"\1", text).replace("$ $", " ")


P.text = plain(P.text)


def problem(name):
    """the text of one problem"""
    return re.search(r"\{#%s\}(.*?)(?=\n#{2,3} |\Z)" % name, P.raw, re.S).group(1)


def check(name, value, right=(), wrong=()):
    """the page's answer is the computed value; its tolerance takes the variants in right and refuses the slips in wrong"""
    P.answers(name, [value])
    a, tol = map(float, re.search(r'data-answer="([^"]+)" data-tol="([^"]+)"', problem(name)).groups())
    for v in right:
        assert abs(v - a) <= tol, "#%s refuses %r" % (name, v)
    for v in wrong:
        assert abs(v - a) > tol, "#%s accepts the slip %r" % (name, v)
    near.count += len(right) + len(wrong)


def solve(sense, c, M, rows, r):
    """max or min c z subject to M z (<= or >=) r, z >= 0: status, optimal point, optimal value, multipliers of the rows"""
    s, k = (1 if sense == "min" else -1), (1 if rows == "<=" else -1)
    res = linprog(s * np.asarray(c, float), A_ub=k * np.asarray(M, float), b_ub=k * np.asarray(r, float), method="highs")
    return (res.status, res.x, s * res.fun, np.abs(res.ineqlin.marginals)) if res.status == 0 else (res.status, None, None, None)


# ---- the frame: fourteen problems, 60 minutes
minutes = [int(m) for m in re.findall(r'\.cx-prob [^}]*data-min="(\d+)"', P.raw)]
near(len(minutes), 14)
near(sum(minutes), 60)
P.says("Fourteen short problems", "about 60 minutes")
near(P.raw.count("**Review** before session"), 13); near(P.raw.count("**Review** before problem set 1"), 1)

# ---- the program of the first four problems
c, A, b = np.array([50, 30]), np.array([[1, 1], [3, 1]]), np.array([8, 12])
P.says("1 MWh of electricity and 3 MWh of heat for $50", "1 MWh of each for $30", "at least 8 MWh of electricity", "12 MWh of heat",
       r"\min\quad & 50x_1 + 30x_2", r"& x_1 + x_2 \ge 8", r"& 3x_1 + x_2 \ge 12")
status, x, cost, y = solve("min", c, A, ">=", b)
near(np.abs(x - [2, 6]).max(), 0)
near(cost, 280)
near(np.abs(y - [20, 10]).max(), 0)

# the dual: the four options are read from the page and solved
options = re.findall(r"^\d\. (.*)$", plain(problem("q-dual")), re.M)
found, value = [], []
for text in options:
    sense = re.search(r"\\(max|min)\\ 8y_1 \+ 12y_2\$", text).group(1)
    rows = re.findall(r"(\d*)y_1 \+ (\d*)y_2 \\(le|ge) (\d+)", text)
    M, r = np.array([[int(p or 1), int(q or 1)] for p, q, _, _ in rows]), np.array([int(v) for *_, v in rows])
    kind = "<=" if {k for *_, k, _ in rows} == {"le"} else ">="
    found.append(sense == "max" and kind == "<=" and (M == A.T).all() and (r == c).all())
    value.append(solve(sense, b, M, kind, r))
near(sum(found), 1)
right = found.index(True) + 1
check("q-dual", right, wrong=[k for k in (1, 2, 3, 4) if k != right])
near(value[right - 1][2], cost)
P.says(f"the largest such bound: program {right}.")
near(value[0][2], 360)                                                                      # program 1: above the cost of a plan, so no bound
assert value[0][2] > c @ [2, 6]
assert value[1][0] == 3                                                                     # program 2: unbounded
near(value[2][2], cost)                                                                     # program 3: its smallest value is the optimal cost
P.says(f"its optimal value of {value[0][2]:.0f} is not a bound: the plan $(2, 6)$ costs {c @ [2, 6]}", "Program 2 is unbounded", "The values of program 3 are at or above the optimal cost")

# a bound from multipliers
good, bad = np.array([15, 10]), np.array([10, 18])
P.says("$y = (15, 10)$ and $y = (10, 18)$")
assert (A.T @ good <= c).all() and not (A.T @ bad <= c).all()
check("q-bound", b @ good, wrong=[b @ bad, cost, 15 + 10])
rng = np.random.default_rng(1)
plans = [z for z in rng.uniform(0, 15, (20000, 2)) if (A @ z >= b).all()]
assert min(c @ z for z in plans) >= b @ good and c @ [2, 6] < b @ bad
P.says("$%dx_1 + %dx_2 \\ge 15 \\cdot 8 + 10 \\cdot 12 = %d$" % (*(A.T @ good), b @ good), "$%dx_1 + %dx_2 \\ge %d$" % (*(A.T @ bad), b @ bad),
       "$%d \\le 50$ and $%d \\le 30$" % tuple(A.T @ good), f"The coefficient {(A.T @ bad)[0]} exceeds the cost of 50", f"costs ${cost:.0f}, less than {b @ bad}")

# dual values from complementary slackness: one more row, and the multiplier is the only possible one
A3, b3 = np.vstack([A, [1, 0]]), np.append(b, 1)
_, x3, cost3, y3 = solve("min", c, A3, ">=", b3)
near(np.abs(x3 - [2, 6]).max(), 0)
face = dict(A_ub=A3.T, b_ub=c, A_eq=b3[None].astype(float), b_eq=[cost3], method="highs")
low, high = linprog([1, 0, 0], **face).fun, -linprog([-1, 0, 0], **face).fun
near(low, high, 1e-6)
swapped = np.linalg.solve(A, c)
check("q-slackness", low, wrong=[y3[1], swapped[0], c[0], cost / 8])
P.says(f"Hence $y_2 = {y3[1]:.0f}$ and $y_1 = {y3[0]:.0f}$", f"$8 \\cdot {y3[0]:.0f} + 12 \\cdot {y3[1]:.0f} + 1 \\cdot 0 = {b3 @ y3:.0f}$", f"The answer ${swapped[0]:.0f}$ comes from the rows of the matrix")
near(y3[2], 0)

# the range of a dual value: the cost as a function of the electricity demand
least = lambda need: solve("min", c, A, ">=", [need, 12])[2]
check("q-range", least(18), wrong=[cost + 10 * y[0], cost, 18 * 20, least(12)])
grid = np.arange(0.5, 24, 0.5)
slope = np.array([(least(t + 0.01) - least(t - 0.01)) / 0.02 for t in grid])
inside = (grid > 4) & (grid < 12)
assert np.allclose(slope[inside], y[0]) and not np.isclose(slope[(grid < 4) | (grid > 12)], y[0]).any()
near(slope[-1], 30, 1e-6)
for need in (4, 7, 12):
    near(np.abs(solve("min", c, A, ">=", [need, 12])[1] - [(12 - need) / 2, (3 * need - 12) / 2]).max(), 0, 1e-9)
P.says(f"only for $4 \\le b \\le 12$. At $b = 12$ the cost is $280 + 4 \\cdot 20 = {least(12):.0f}$", f"${least(12):.0f} + {18 - 12} \\cdot 30 = {least(18):.0f}$", f"The answer {cost + 10 * y[0]:.0f} uses the multiplier of 20 for all {18 - 8} additional")
near(18 * y[0] + 12 * y[1], cost + 10 * y[0])                                                # the slip is the bound of the old dual point
assert (A.T @ y <= c + 1e-9).all() and 18 * y[0] + 12 * y[1] < least(18)

# one simplex pivot: the objective along the edge on which the first slack stays zero
f, G, h = np.array([6, 5]), np.array([[2, 1], [1, 3]]), np.array([10, 15])
ratio = h / G[:, 0]
r = ratio.argmin()
edge = lambda row, t: f @ [(h[row] - G[row, 1] * t) / G[row, 0], t]
gain = [edge(row, 1) - edge(row, 0) for row in (0, 1)]
check("q-pivot", gain[r], wrong=[f[1], f[1] + f[0] * G[0, 1] / G[0, 0], gain[1], -3])
P.says(f"at $10/2 = {ratio[0]:.0f}$, the second at $15/1 = {ratio[1]:.0f}$", rf"$x_1 = {ratio[0]:.0f} - \tfrac12 x_2 - \tfrac12 s_1$", f"${edge(0, 0):.0f} + {gain[0]:.0f}x_2 - 3s_1$",
       f"The answer {f[1]} is the old coefficient", f"The answer ${gain[1]:.0f}$ comes from the second row", f"which costs {f[1] - gain[0]:.0f}")
near(f @ [(h[0] - 1) / 2, 0] - edge(0, 0), -3)                                               # one unit of the slack lowers the objective by 3
assert G[0] @ [ratio[1], 0] > h[0]

# ---- convexity: the middle of every segment between two sample points
inset = lambda p: p[0]**2 + p[1]**2 >= 1
pairs = rng.uniform(-3, 3, (40000, 2, 2))
hole = any(inset(p) and inset(q) and not inset((p + q) / 2) for p, q in pairs)
bends = lambda fun, low, high, n: any(fun((p + q) / 2) > (fun(p) + fun(q)) / 2 + 1e-9 for p, q in rng.uniform(low, high, (20000, 2, n)))
upper, lower = lambda t: max(2 * t[0] - 1, 4 - t[0]), lambda t: min(2 * t[0] - 1, 4 - t[0])
fails = [hole, bends(lambda p: p[0] * p[1], 0, 5, 2), bends(upper, -9, 9, 1), bends(lower, -9, 9, 1)]
near(sum(fails), 3)
convex = fails.index(False) + 1
check("q-convex", convex, wrong=[k for k in (1, 2, 3, 4) if k != convex])
P.says(f"is convex: number {convex}.", r"1. The set of all points with $x^2 + y^2 \ge 1$", "2. The function $xy$ for", r"3. The function $\max(2x - 1,\; 4 - x)$", r"4. The function $\min(2x - 1,\; 4 - x)$")
assert inset((1, 0)) and inset((-1, 0)) and not inset((0, 0))
P.says("is 0 at $(2, 0)$ and at $(0, 2)$, but 1 at $(1, 1)$", f"The minimum is ${lower([0])}$ at $x = 0$ and {lower([4])} at $x = 4$, but {lower([2])} at $x = 2$")

# the KKT conditions: the multipliers as rates of change of the least cost, by enumeration of the first output
steps = np.linspace(-20, 20, 4_000_001)
def least_quadratic(limit, load=12.0):
    p = steps[steps <= limit + 1e-12]
    v = p**2 + 3 * (load - p)**2
    return p[v.argmin()], v.min()
first, _ = least_quadratic(6)
mu = (least_quadratic(6 - 0.01)[1] - least_quadratic(6 + 0.01)[1]) / 0.02
lam = (least_quadratic(6, 12.01)[1] - least_quadratic(6, 11.99)[1]) / 0.02
free = least_quadratic(20)[0]
near(first, 6, 1e-6)
near(free, 9, 1e-4)
check("q-kkt", mu, wrong=[lam, 0, 2 * free, 6])
P.says("the plan $(%.0f, %.0f)$, which violates it" % (free, 12 - free), "$x = (%.0f, %.0f)$" % (first, 12 - first), f"$\\lambda = {lam:.0f}$ and $\\mu = {lam:.0f} - {2*first:.0f} = {mu:.0f}$", f"The answer {lam:.0f} is the multiplier of the load")

# ---- integers: the relaxation with the solver, the plans one by one
size, price, need = np.array([50, 40, 30]), np.array([400, 360, 300]), 70
res = linprog(price, A_ub=-size[None], b_ub=[-need], bounds=[(0, 1)] * 3, method="highs")
bound, plan = res.fun, price @ [1, 0, 1]
plans = {u: price @ u for u in itertools.product((0, 1), repeat=3) if size @ u >= need}
best = min(plans, key=plans.get)
assert (1, 0, 1) in plans and best == (0, 1, 1)
gap = 100 * (plan - bound) / plan
check("q-gap", gap, right=[17, 17.14, 17.2], wrong=[100 * (plan - bound) / bound, 100 * (plan - plans[best]) / plan, gap / 100])
P.says("from the three generators costs $%d, $%d and $%d" % tuple(price / size), f"$400 + 180 = {bound:.0f}$", f"The plan costs ${plan}, and its gap is ${plan - bound:.0f}/{plan} = {gap:.1f}\\%$", f"more than ${plan - bound:.0f} cheaper",
       f"the third generator together cost ${plans[best]}", f"The answer {100 * (plan - plans[best]) / plan:.1f} measures", f"The answer {100 * (plan - bound) / bound:.1f} divides by the bound")
near(np.abs(res.x - [1, 0.5, 0]).max(), 0)

# the smallest M: every point of the box is allowed when u is 0, on a grid of whole numbers
box = [(i, j) for i in range(0, 71) for j in range(10, 91)]
valid = lambda M: all(i - j <= 20 + M for i, j in box)
smallest = next(M for M in range(0, 200) if valid(M))
largest = max(i - j for i, j in box)
check("q-big-m", smallest, wrong=[largest, 70 - 20, 70, 20])
P.says(f"which is $70 - 10 = {largest}$. So $20 + M \\ge {largest}$, and $M = {smallest}$", f"The answer {largest} forgets the 20", f"The answer {70 - 20} forgets that $x_2$ is at least 10")

# ---- linear algebra
lowest = lambda M: np.linalg.eigvalsh(M).min()
convex_up_to = lambda rows: max(a for a in np.arange(0, 1001) / 100 if lowest(rows(a)) >= -1e-9)
top = convex_up_to(lambda a: [[2, a], [a, 8]])
check("q-hessian", top, wrong=[convex_up_to(lambda a: [[1, a], [a, 4]]), 8**0.5, 16])
for a in (0, 1.5, 4, 5):                                                                    # the Hessian by differences; the sum and the product of its eigenvalues
    q, e = (lambda u, v: u * u + a * u * v + 4 * v * v), 1e-3
    H = [[(q(1 + e, 1) - 2 * q(1, 1) + q(1 - e, 1)) / e**2, (q(1 + e, 1 + e) - q(1 + e, 1) - q(1, 1 + e) + q(1, 1)) / e**2],
         [0, (q(1, 1 + e) - 2 * q(1, 1) + q(1, 1 - e)) / e**2]]
    H[1][0] = H[0][1]
    near(np.abs(np.array(H) - [[2, a], [a, 8]]).max(), 0, 1e-6)
    near(np.linalg.eigvalsh(H).sum(), 10, 1e-5)
    near(np.linalg.eigvalsh(H).prod(), 16 - a * a, 1e-4)
near(max(abs(u * u + 4 * u * v + 4 * v * v - (u + 2 * v)**2) for u, v in rng.uniform(-5, 5, (100, 2))), 0, 1e-9)
P.says("rows $(2, a)$ and $(a, 8)$", "Their sum is 10", "the determinant, $16 - a^2$", f"the largest value is {top:.0f}", "$(x + 2y)^2$", "The answer 2 comes from a matrix with the rows $(1, a)$ and $(a, 4)$")

n, m = 3000, 1000
factor, one = 2 * n**3 / 3, 2 * n**2
again, once = m * (factor + one), factor + m * one
check("q-factor", again / once, right=[m * factor / once], wrong=[m, once / again, factor / one])
sci = lambda v: r"%.1f \cdot 10^{%d}" % (v / 10**int(np.log10(v)), int(np.log10(v)))
P.says("$" + r"\tfrac23 \cdot 3,000^3 = " + sci(factor) + "$", r"$2 \cdot 3,000^2 = 1.8 \cdot 10^7$", "about $" + sci(again) + "$", "$" + sci(factor) + r" + 1,000 \cdot 1.8 \cdot 10^7 = " + sci(once) + "$", f"by a factor of {again/once:.0f}.")
near(one, 1.8e7)
near(m * one, factor)                                                                       # here the right-hand sides take as many operations as the factorization

# ---- probability
demand, chance = np.array([40, 60, 80]), np.array([0.25, 0.5, 0.25])
each = 400 * np.maximum(demand - 50, 0)
mean = 400 * (chance @ demand - 50)
near(chance.sum(), 1)
check("q-expected", chance @ each, wrong=[mean, each.mean(), each.sum(), chance @ (demand - 50) * 400])
P.says("costs $%d, $%s or $%s" % (each[0], f"{each[1]:,}", f"{each[2]:,}"), rf"$0.25 \cdot 0 + 0.5 \cdot {each[1]:,} + 0.25 \cdot {each[2]:,} = {chance @ each:,.0f}$ dollars", f"The answer {mean:,.0f} is the cost at the mean demand of {chance @ demand:.0f} MW", "costs three times as much")
near(each[2] / each[1], 3)

# ---- Python: the program of the page is run as it stands
code = lambda name: re.findall(r"```\{\.python\}\n(.*?)\n```", problem(name), re.S)
printed = json.loads(cell.run(code("q-read")[0], {}))
assert printed["error"] is None
ns = {}
exec(code("q-read")[0].replace("print(", "str("), ns)
left, costs, ok = ns["X"] @ ns["A"].T, ns["X"] @ ns["c"], ns["ok"]
check("q-read", float(printed["text"]), wrong=[costs.min(), costs.max(), costs[ok].max(), costs[ok].argmin()])
P.says("$(%d, %d)$, $(%d, %d)$ and $(%d, %d)$" % tuple(left.ravel()), f"because ${left[1, 0]} < {ns['b'][0]}$", "`[%s, %s, %s]`" % tuple(ok), "$(%d, %d, %d)$" % tuple(costs), f"the smallest one with `True` is {costs[ok].min()}", f"The answer {costs.min()} is the cost of the plan that violates")
assert costs.argmin() == 1 and not ok[1]

# ---- Python: the function. The value of the last line, by hand; then the cell with every version of the function
three = [60 - 4 * 5 - 2 * 4, 30 + 5 + 4, 10 + 3 * 5 + 2 * 4]
check("q-write", max(three), wrong=[three[0], three[2], sum(three), 60 + max(v - k for v, k in zip(three, (60, 30, 10)))])
start, solution = code("q-write")
head = start[start.index("def model"):start.index("# The test.")]                    # the unfinished function of the cell


def run(function):
    r = json.loads(cell.run(start.replace(head, function + "\n\n\n"), {}))
    assert r["error"] is None, (function, r["error"])
    return r["text"].strip()


def body(*lines):
    return "def model(x, a, B):\n    " + "\n    ".join(lines)


loop = ["for k in range(len(a)):", "    value = a[k] + B[k] @ x"]
right = f"The function is right.\nFor the three functions it returns {max(three)} at x = [5, 4]."
shown = re.search(r"```\{\.cx-out\}\n(.*?)\n```", P.raw, re.S).group(1)
assert json.loads(cell.run(start, {}))["text"].strip() == shown.strip()              # the unfinished function: no exception, and the page's output
ns = {}
cell.run(start, ns)
for (a, B), point, value, hint in ns["tests"]:                                       # the values named in the hints
    values = [k + sum(s * u for s, u in zip(row, point)) for k, row in zip(a, B)]
    near(value, max(values))
    said = [int(v) for v in re.findall(r"\d+", hint)]
    assert said == values or (max(values) < 0 and said == [0]), (hint, values)
both = "The two functions have the values 2 and 4 there."
for function, message in [
        (solution, right),
        (body("return max(a + B @ x)"), right),
        (body("return max(a[k] + sum(B[k] * x) for k in range(len(a)))"), right),
        (body("best = -np.inf", *loop, "    if value > best:", "        best = value", "return best"), right),
        (body("return 0.0"), "At x = [0, 0] it returns 0.0, it should be 4.\n" + both),
        (body("return np.min(a + B @ x)"), "At x = [0, 0] it returns 2, it should be 4.\n" + both),
        (body("return np.sum(a + B @ x)"), "At x = [0, 0] it returns 6, it should be 4.\n" + both),
        (body("return np.max(B @ x)"), "At x = [0, 0] it returns 0, it should be 4.\n" + both),
        (body("return np.argmax(a + B @ x)"), "It returns the position of the largest value, not the value."),
        (body("return a + B @ x"), "It returns all values. Return only the largest."),
        (body("return [a[k] + B[k] @ x for k in range(len(a))]"), "It returns all values. Return only the largest."),
        (body("print(np.max(a + B @ x))"), "it returns None, it should be 4.\nIt returns nothing. Its last line has to be a return."),
        (body("best = 0", *loop, "    if value > best:", "        best = value", "return best"), "At x = [-3, -3] it returns 0, it should be -2.\nBoth values are negative. Do not start at 0."),
        (body("return max(a[k] + B[k] @ x for k in range(len(x)))"), "At x = [10, 10] it returns 50, it should be 60.\nThe functions have the values 0, 50 and 60."),
        (body(*loop, "    return value"), "At x = [0, 0] it returns 2, it should be 4.\n" + both),
        (body(*loop, "return value"), "At x = [2, 3] it returns 9, it should be 14.\nThe two functions have the values 14 and 9 there."),
        (body("return np.max(a + B * x)"), "At x = [2, 3] it returns 10, it should be 14.\nB * x works entry by entry. B @ x gives one sum for each row."),
        (body("return np.max(a + B.T @ x)"), "At x = [2, 3] it returns 11, it should be 14.\nThe slopes of a function are a row of B, not a column."),
        (body("return np.max(a + x @ B)"), "The slopes of a function are a row of B, not a column."),
        (body("return np.max(a) + np.max(B @ x)"), "At x = [2, 3] it returns 16, it should be 14.\nAdd each intercept to its own term, then take the maximum.")]:
    said = run(function)
    assert message in said, (function, said)
    near.count += 1

# ---- the table of results: every number of right answers has one row; one or two hours for each missed skill
rows = [tuple(map(int, r)) for r in re.findall(r"^\| (\d+)\\ to\\ (\d+) \|", P.raw, re.M)]
assert sorted(n for low, high in rows for n in range(low, high + 1)) == list(range(15)), rows
P.says("takes one or two hours to review", f"up to {2*(14 - rows[0][0])} hours", f"{14 - rows[1][1]} to {2*(14 - rows[1][0])} hours")
low, high = map(int, re.search(r"duality first\. \| (\d+)\\ to\\ (\d+)\\ hours", P.raw).groups())                 # new material takes longer than a review
assert low >= 14 - rows[2][1] and high >= 2 * (14 - rows[2][0])
# an area is weak if half of its problems or more are missed: in the third row there are always two or more, in the second there can be one
areas = [n for n in (part.count("::: {.cx-prob") for part in P.raw.split("\n## ")) if n]
near(sum(areas), 14)
weak = {}
for missed in itertools.product(*[range(n + 1) for n in areas]):
    weak.setdefault(sum(areas) - sum(missed), []).append(sum(2 * m >= n for m, n in zip(missed, areas)))
assert all(min(weak[r]) >= 2 for r in range(rows[2][0], rows[2][1] + 1)) and all(1 in weak[r] for r in range(rows[1][0], rows[1][1] + 1))
P.says("More than one area is weak.", "One weak area does not keep you out of the course")

# ---- the sessions of the first course: every link has the title and the number of the session list
with open(os.path.join(SITE, "learn", "courses", "energy-optimization", "_sessions.yml"), encoding="utf8") as g:
    sessions = {i: (int(n), title) for n, i, title in re.findall(r'^- n: (\d+)\n  id: "([^"]+)"\n  title: "([^"]+)"', g.read(), re.M)}
links = re.findall(r"\[([^\]]+)\]\(\.\./energy-optimization/([\w-]+)\.html\), session (\d+) of the first course", P.raw)
near(len(links), 9)
for title, file, number in links:
    assert sessions[file] == (int(number), title), (title, file, number, sessions[file])
    near.count += 1

P.done()
