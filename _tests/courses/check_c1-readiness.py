"""Readiness check of the first course: every answer, tolerance and named slip, computed here from the statement of the problem; then the
two programs of the page are run, the function with the page's own solution and with the usual wrong versions of it."""
import itertools
import json
import re

import cell
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/readiness")


def plain(text):
    """without the braces that keep a formula, or a piece of one, on one line of a phone"""
    return re.sub(r"\{((?:[^{}$]|\{[^{}$]*\})* (?:[=<+-]|\\[a-z]+) (?:[^{}$]|\{[^{}$]*\})*)\}", r"\1", text)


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


# ---- the frame: twelve problems, 40 minutes
minutes = [int(m) for m in re.findall(r'\.cx-prob [^}]*data-min="(\d+)"', P.raw)]
near(len(minutes), 12)
near(sum(minutes), 40)
P.says("Twelve short problems", "about 40 minutes")
near(P.raw.count("**Review** before session"), 12)

# ---- linear algebra
x, y = np.linalg.solve([[1, 1], [30, 45]], [120, 4350])
check("q-two-equations", x, wrong=[y])
P.says(f"so $-15x = {4350 - 45*120:,}$ and $x = {x:.0f}$. Then $y = {y:.0f}$", f"${x:.0f} + {y:.0f} = 120$ and ${30*x:,.0f} + {45*y:,.0f} = 4,350$", f"If you found {y:.0f},")

A, v = np.array([[1, 1], [0.8, 0.5]]), np.array([60, 50])
check("q-matrix-vector", (A @ v)[1], wrong=[(A @ v)[0], (A.T @ v)[1], (A @ v[::-1])[1]])
P.says(f"$60 + 50 = {(A @ v)[0]:.0f}$ MWh", f"$0.8 \\cdot 60 + 0.5 \\cdot 50 = {(A @ v)[1]:.0f}$ tonnes", f"The answer {(A.T @ v)[1]:.0f} comes from the second column")

singular = [a for a in np.arange(-20, 20.5, 0.5) if abs(np.linalg.det([[1, 2], [3, a]])) < 1e-12]
near(len(singular), 1)
check("q-singular", singular[0], wrong=[-singular[0], 3 / 2, 2 / 3, 10 / 4])
rank = lambda rhs: np.linalg.matrix_rank([[1, 2, 8], [3, singular[0], rhs]])       # 2: no solution; 1: a line of solutions
near(rank(10), 2)
near(rank(3 * 8), 1)
P.says(f"Three times the first equation is $3x + {singular[0]:.0f}y = {3*8}$", f"would have to be {3*8} and 10 at once", f"With {3*8} in place of 10")

left = np.array([[1, 1], [2, 1], [1, 3]]) @ [40, 30]
slack = np.array([80, 110, 120]) - left
near((slack == 0).sum(), 1)
check("q-inequalities", 1 + int(np.flatnonzero(slack == 0)[0]), wrong=[1, 3])
assert slack[0] > 0 > slack[2]
P.says("The left sides are %d, %d and %d" % tuple(left))

# ---- calculus: the sums term by term, slopes from differences, the minimum from a grid
u, w = [2, 5, 1], [3, 4, 6]
total, before = 0, 0
for i in (1, 2, 3):
    total += u[i - 1] * w[i - 1]
    before += w[i - 1] if i < 3 else 0
P.answers("q-sum", [total, min(5, 10 - before)])
P.says("Let $a = (%d, %d, %d)$ and $x = (%d, %d, %d)$, so that $a_2 = %d$ and $x_2 = %d$" % (*u, *w, u[1], w[1]))
P.says(f"= {total}$. The answer {sum(u)*sum(w)} multiplies the sum of the $a_i$ by the sum of the $x_i$", f"the sum is $3 + 4 = {before}$. Then $10 - {before} = {10 - before}$ is smaller than 5, and the minimum is {min(5, 10 - before)}")
P.says(f"The answer ${min(5, 10 - sum(w))}$ counts $x_3$ too")

f = lambda a, b: a**2 + 2*a*b + 3*b**2
turn = np.linspace(0, 2 * np.pi, 3_600_001)
best = turn[f(1 + 1e-5 * np.cos(turn), 1 + 1e-5 * np.sin(turn)).argmax()]                    # the steepest of all directions
assert np.cos(best) > 0
g = [(f(1 + 1e-4, 1) - f(1 - 1e-4, 1)) / 2e-4, (f(1, 1 + 1e-4) - f(1, 1 - 1e-4)) / 2e-4]
near(np.tan(best), g[1] / g[0], 1e-3)
check("q-gradient", g[1] / g[0], wrong=[g[0] / g[1], 6 / 2, 1])
P.says(f"the gradient is $({g[0]:.0f}, {g[1]:.0f})$", f"in the direction $(1, {g[1]/g[0]:.0f})$", f"If you found {6/2:.0f}, the term $2xy$ is missing")

q = lambda t: 2 * t**2 - 12 * t + 25
t = np.linspace(-50, 50, 1_000_001)
low = t[q(t).argmin()]
check("q-minimum", q(t).min(), wrong=[low, q(-low), q(0), q(12 / 2)])                        # 12/2: the zero of 2t - 12, with the factor forgotten
P.says(f"is zero at $x = {low:.0f}$, and $f({low:.0f}) = {2*low**2:.0f} - {12*low:.0f} + 25 = {q(low):.0f}$", f"The answer {low:.0f} is where the minimum lies", f"The answer {q(12/2):.0f} comes from forgetting the factor 2 when $x^2$ is differentiated: the slope then seems to be zero at $x = {12/2:.0f}$")
near((q(1.001) - 2 * q(1) + q(0.999)) / 1e-6, 4, 1e-6)
P.says("The second derivative is 4,")

value = sum(0.9**n for n in range(1, 11))
early, endless = sum(0.9**n for n in range(10)), sum(0.9**n for n in range(1, 2000))
near(round(0.9**10, 4), 0.3487)
check("q-series", value, right=[9 * (1 - 0.3487), 5.87], wrong=[early, endless, 10])
P.says(rf"$0.9^{{10}} \approx {0.9**10:.4f}$", f"9 \\cdot {1 - 0.9**10:.4f} \\approx {value:.2f}", f"The answer {early:.2f} starts the sum at $n = 0$", f"The answer {endless:.0f} is the value of payments that never end")

# ---- quantities
energy = 0.4 * 1.5
check("q-units", energy * 50, wrong=[400 * 1.5 * 50, 0.4 * 50, 0.4 * 0.9 * 50, 0.4 * 90 * 50])
P.says(f"0.4 MW × 1.5 h = {energy:.1f} MWh", f"{energy:.1f} MWh × $50/MWh = ${energy*50:.0f}", f"The answer {0.4*50:.0f} leaves out the time", f"{400*1.5*50:,.0f} comes from reading 400 kW as 400 MW")

bought, price = np.array([50, 30, 20]), np.array([20, 50, 90])
bill = bought @ price
check("q-average", bill / bought.sum(), wrong=[price.mean(), bill / 3])
P.says(f"= {bill:,}$ dollars for {bought.sum()} MWh, so the average is ${bill/bought.sum():.0f}/MWh", f"${price.mean():.2f}/MWh, treats", "the shares %.1f, %.1f and %.1f" % tuple(bought / bought.sum()))
near((bought / bought.sum()) @ price, bill / bought.sum(), 1e-12)                            # the same sum with shares as weights

# ---- Python: the program of the page is run as it stands
code = lambda name: re.findall(r"```\{\.python\}\n(.*?)\n```", problem(name), re.S)
printed = json.loads(cell.run(code("q-read")[0], {}))
assert printed["error"] is None
ns = {}
exec(code("q-read")[0].replace("print(", "str("), ns)
over = ns["demand"] - 480
check("q-read", float(printed["text"]), wrong=[over.sum(), (over > 0).sum(), over.max()])
P.says("$(%d, %d, %d)$" % tuple(over), "$(%d, %d, %d)$" % tuple(ns["over"]), f"The answer {over.sum()} adds")

# ---- Python: the function. The day of the last line, by hand; then the cell with every version of the function
day = [80, 120, 160, 100]
hours = [40 * h if h <= 100 else 40 * 100 + 60 * (h - 100) for h in day]
check("q-write", sum(hours), wrong=[40 * 100 + 60 * (sum(day) - 100), 40 * sum(day), 60 * sum(day)])
start, solution = code("q-write")
head = start[start.index("def day_cost"):start.index("# The test.")]                  # the unfinished function of the cell
P.says("A day with %d, %d, %d and %d MWh" % tuple(day), "The usual slip is to charge $60 for all 150 MWh")


def run(function):
    r = json.loads(cell.run(start.replace(head, function + "\n\n\n"), {}))
    assert r["error"] is None, (function, r["error"])
    return r["text"].strip()


def body(*lines):
    return "def day_cost(demand):\n    " + "\n    ".join(lines)


loop = ["total = 0", "for h in demand:"]
right = f"The function is right.\nA day with 80, 120, 160 and 100 MWh costs ${sum(hours):,}."
shown = re.search(r"```\{\.cx-out\}\n(.*?)\n```", P.raw, re.S).group(1)
assert json.loads(cell.run(start, {}))["text"].strip() == shown.strip()                      # the unfinished function: no exception, and the page's output
for function, message in [
        (solution, right),
        (body("a = np.array(demand)", "return (40*np.minimum(a, 100) + 60*np.maximum(a - 100, 0)).sum()"), right),
        (body(*loop, "    if h <= 100:", "        total += 40*h", "    else:", "        total += 4000 + 60*(h - 100)", "return total"), right),
        (body("return sum(40.0*min(h, 100) + 60.0*max(h - 100, 0) for h in demand)"), right),
        (body("total = 0", "return total"), "is 0, it should be 2000"),
        (body(*loop, "    total += 40*min(h, 100) + 60*max(h - 100, 0)", "print(total)"), "day_cost([50]) is None, it should be 2000.\nIt returns nothing. Its last line has to be: return total"),
        (body(*loop, "    total += 40*min(h, 100) + 60*max(h - 100, 0)"), "day_cost([50]) is None, it should be 2000.\nIt returns nothing. Its last line has to be: return total"),
        (body(*loop, "    total += 40*min(h, 100) + 60*max(h - 100, 0)", "    return total"), "move return out of the loop"),
        (body(*loop, "    total = 40*min(h, 100) + 60*max(h - 100, 0)", "return total"), "add to total, do not replace it"),
        (body("s = sum(demand)", "return 40*min(s, 100) + 60*max(s - 100, 0)"), "Every hour has its own first 100 MWh"),
        (body(*loop, "    total += 60*h if h > 100 else 40*h", "return total"), "day_cost([150]) is 9000, it should be 7000.\n100 MWh cost $40 each, only the other 50 cost $60"),
        (body(*loop, "    total += 40*h + 60*max(h - 100, 0)", "return total"), "day_cost([150]) is 9000"),
        (body(*loop, "    total += 40*min(h, 100)", "return total"), "day_cost([150]) is 4000"),
        (body(*loop, "    total += 40*h", "return total"), "day_cost([150]) is 6000"),
        (body(*loop, "    total += 40*h + 60*(h - 100)", "return total"), "day_cost([50]) is -1000, it should be 2000.\nEach of the 50 MWh costs $40, none costs $60"),
        (body(*loop, "    total += 4000 + 60*(h - 100)", "return total"), "day_cost([50]) is 1000"),
        (body("return [40*min(h, 100) + 60*max(h - 100, 0) for h in demand]"), "Return one number, the total"),
        (body("a = np.array(demand)", "return 40*np.minimum(a, 100) + 60*np.maximum(a - 100, 0)"), "Return one number, the total")]:
    said = run(function)
    assert message in said, (function, said)
    near.count += 1

# ---- the table of results: every number of right answers has one row; one or two hours for each missed skill
rows = [tuple(map(int, r)) for r in re.findall(r"^\| (\d+)\\ to\\ (\d+) \|", P.raw, re.M)]
assert sorted(n for low, high in rows for n in range(low, high + 1)) == list(range(13)), rows
P.says("takes one or two hours to review", f"up to {2*(12 - rows[0][0])} hours", f"{12 - rows[1][1]} to {2*(12 - rows[1][0])} hours")
# an area is weak if half of its problems or more are missed: in the third row there are always two or more, in the second there can be one
areas = [n for n in (part.count("::: {.cx-prob") for part in P.raw.split("\n## ")) if n]
near(sum(areas), 12)
weak = {}
for missed in itertools.product(*[range(n + 1) for n in areas]):
    weak.setdefault(sum(areas) - sum(missed), []).append(sum(2 * m >= n for m, n in zip(missed, areas)))
assert all(min(weak[r]) >= 2 for r in range(rows[2][0], rows[2][1] + 1)) and all(1 in weak[r] for r in range(rows[1][0], rows[1][1] + 1))
P.says("More than one area is weak.", "One weak area does not keep you out of the course")

P.done()
