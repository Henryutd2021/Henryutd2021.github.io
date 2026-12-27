"""Numbers of session 6: each is computed here from the statement of the problem, then looked for on the page. The dictionaries come from solving the
equations for a chosen set of basic variables (exact fractions), not from pivots; the optima and prices come from HiGHS."""
import contextlib
import io
import re
from fractions import Fraction as F
from itertools import combinations
from math import comb

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/06-simplex")
P.text = re.sub(r"\$\{((?:[^{}$]|\{[^{}$]*\})*)\}\$", r"$\1$", P.text)      # ${...}$: braces that only keep a formula in one line
TEX = {"x1": "x_1", "x2": "x_2", "s1": "s_1", "s2": "s_2", "s3": "s_3", "z": "z"}


class Program:
    """maximize c x subject to A x <= b, x >= 0"""

    def __init__(self, c, A, b):
        self.c, self.A, self.b = c, A, b
        self.n, self.m = len(c), len(b)
        self.names = [f"x{j+1}" for j in range(self.n)] + [f"s{i+1}" for i in range(self.m)]

    def dictionary(self, basic):
        """{name: (constant, {nonbasic: coefficient})} for these basic variables, by Gauss-Jordan elimination of A x + s = b; None if impossible"""
        free = [v for v in self.names if v not in basic]
        col = lambda v: [F(row[int(v[1:]) - 1]) if v[0] == "x" else F(int(int(v[1:]) - 1 == i)) for i, row in enumerate(self.A)]
        M = [[col(v)[i] for v in basic] + [col(v)[i] for v in free] + [F(self.b[i])] for i in range(self.m)]
        for j in range(self.m):
            p = next((i for i in range(j, self.m) if M[i][j]), None)
            if p is None:
                return None
            M[j], M[p] = M[p], M[j]
            M[j] = [v / M[j][j] for v in M[j]]
            M = [r if i == j else [a - r[j] * q for a, q in zip(r, M[j])] for i, r in enumerate(M)]
        D = {v: (M[j][-1], {w: -M[j][self.m + k] for k, w in enumerate(free)}) for j, v in enumerate(basic)}
        cost = lambda v: F(self.c[int(v[1:]) - 1]) if v[0] == "x" else F(0)
        D["z"] = (sum(cost(v) * D[v][0] for v in basic), {w: cost(w) + sum(cost(v) * D[v][1][w] for v in basic) for w in free})
        return D

    def ratios(self, D, enter):
        return {v: r[0] / -r[1][enter] if r[1][enter] < 0 else None for v, r in D.items() if v != "z"}

    def highs(self):
        x = cp.Variable(self.n, nonneg=True)
        rows = [np.array(a, float) @ x <= float(b) for a, b in zip(self.A, self.b)]
        q = cp.Problem(cp.Maximize(np.array(self.c, float) @ x), rows)
        q.solve(solver=cp.HIGHS)
        return q.status, q.value, x.value, [None if r.dual_value is None else float(r.dual_value) for r in rows]


def num(v):
    v = F(v)
    return f"{v:,}" if v.denominator == 1 else rf"\tfrac{v.numerator}{v.denominator} "


def line(D, v, amp=""):
    """a row of a dictionary as the page writes it: s_1 = 20 - \\tfrac12 x_1 + \\tfrac12 s_3"""
    c, terms = D[v]
    out = f"{TEX[v]} {amp}= {c:,}"
    for w in sorted(terms, key=lambda w: (w[0] == "s", w)):
        k = terms[w]
        if k:
            out += f" {'-' if k < 0 else '+'} {'' if abs(k) == 1 else num(abs(k))}{TEX[w]}"
    return out


def says_rows(D, *names):
    P.says(*[line(D, v) for v in names])


# ------------------------------------------------------------------ the plant
plant = Program([30, 40], [[1, 1], [1, 0], [1, 2]], [100, 70, 160])
P.says(r"z = 30x_1 + 40x_2", r"x_1 + x_2 \le 100", r"x_1 \le 70", r"x_1 + 2x_2 \le 160", r"\$30/MWh", r"\$40/MWh", "The turbine produces at most 100 MW, and the export line to the grid carries at most 70 MW", "takes two of its 160 units, and a megawatt sold to the grid takes one")
d0, d1, d2 = (plant.dictionary(b) for b in (["s1", "s2", "s3"], ["s1", "s2", "x2"], ["x1", "s2", "x2"]))
P.says(*[line(d0, v, "&") for v in ("z", "s1", "s2", "s3")])
assert plant.ratios(d0, "x2") == {"s1": 100, "s2": None, "s3": 80} and plant.ratios(d1, "x1") == {"s1": 40, "s2": 70, "x2": 160}
P.says("The ratios are 100 for the turbine, none for the export line and 80 for cooling", "$100 - x_2$, $70$ and $160 - 2x_2$")
says_rows(d1, "x2", "s1", "s2", "z")
near(30 - F(1, 2) * 40, d1["z"][1]["x1"])
P.says(r"$30 - \tfrac12 \cdot 40 = 10$", r"The new corner is $(0, 80)$ and earns \$3,200 per hour")
P.says(r"the turbine answers $20 / \tfrac12 = 40$, the export line $70$, and the row of $x_2$ answers $80 / \tfrac12 = 160$")
says_rows(d2, "x1", "s2", "x2", "z")
P.says(r"sells 40 MW to the grid and 60 MW to the factory and earns \$3,600 per hour", "the export line has 30 MW left")

# all corners, their values and the drawing (2.9 units to a megawatt, origin at (180, 280))
corners = {}
for basic in combinations(plant.names, 3):
    D = plant.dictionary(list(basic))
    if D and all(r[0] >= 0 for v, r in D.items() if v != "z"):
        corners[tuple(D[v][0] if v in D else F(0) for v in ("x1", "x2"))] = (D["z"][0], [v for v in plant.names if v not in basic])
assert sorted(corners) == [(0, 0), (0, 80), (40, 60), (70, 0), (70, 30)]
for (x, y), (z, zero) in corners.items():
    P.says(f"({x}, {y}), z = {z:,}</text>")
P.says('d="M' + "L".join(f"{180 + 2.9*x:g} {280 - 2.9*y:g}" for x, y in ((0, 0), (0, 80), (40, 60), (70, 30), (70, 0))) + 'Z"')
assert max(corners.values())[0] == 3600 and [corners[c][1] for c in ((0, 80), (40, 60))] == [["x1", "s3"], ["s1", "s3"]]
status, best, x, price = plant.highs()
near(best, 3600, 1e-6), near(x[0], 40, 1e-6), near(x[1], 60, 1e-6)

# the row of z as an identity: at the plan of the page and at many others
row = lambda x, y: 3600 - 20*(100 - x - y) - 10*(160 - x - 2*y)
rng = np.random.default_rng(1)
for x, y in rng.uniform(-100, 300, (200, 2)):
    near(row(x, y), 30*x + 40*y, 1e-8)
P.says("At the plan $(50, 50)$ it gives $3,600 - 0 - 100 = 3,500$", r"$30 \cdot 50 + 40 \cdot 50$")
near(100 - 50 - 50, 0), near(10*(160 - 50 - 100), 100), near(30*50 + 40*50, 3500)

# the table behind the lab
P.says("<td>0 + 30x<sub>1</sub> + 40x<sub>2</sub></td><td>x<sub>2</sub></td><td>turbine 100, export none, cooling 80</td>",
       "<td>3,200 + 10x<sub>1</sub> − 20s<sub>3</sub></td><td>x<sub>1</sub></td><td>turbine 40, export 70, row of x<sub>2</sub> 160</td>",
       "<td>(40, 60)</td><td>3,600 − 20s<sub>1</sub> − 10s<sub>3</sub></td>")

# ------------------------------------------------------------------ special cases
tie = Program(plant.c, plant.A, [80, 70, 160])
t0, t1, t2 = (tie.dictionary(b) for b in (["s1", "s2", "s3"], ["s1", "s2", "x2"], ["x1", "s2", "x2"]))
assert tie.ratios(t0, "x2") == {"s1": 80, "s2": None, "s3": 80} and tie.ratios(t1, "x1")["s1"] == 0
assert [t1["x2"][0], t2["x2"][0], t2["x1"][0]] == [80, 80, 0] and min(t1["z"][1].values()) < 0 < max(t1["z"][1].values()) and max(t2["z"][1].values()) < 0
P.says("The turbine and cooling both answer 80", "the turbine answers 0")
says_rows(t1, "z", "s1"), says_rows(t2, "z")
near(tie.highs()[1], 3200, 1e-6)
assert Program(plant.c, [[1, 0]], [70]).highs()[0] == "unbounded"

# the ledger: prices, and the range in which one more megawatt of turbine earns 20
near(price[0], 20, 1e-6), near(price[1], 0, 1e-6), near(price[2], 10, 1e-6)
assert d2["z"][1] == {"s1": -20, "s3": -10}
value = lambda turbine, cooling=160: Program(plant.c, plant.A, [turbine, 70, cooling]).highs()[1]
for a, b, slope in ((80, 81, 20), (100, 101, 20), (114, 115, 20)):
    near(value(b) - value(a), slope, 1e-6)
assert value(80) - value(79) > 20.5 and value(116) - value(115) < 19.5
near(value(100, 161) - value(100), 10, 1e-6)
stays = lambda more: all(D[0] + D[1]["s1"] * -more >= 0 for v, D in d2.items() if v != "z")      # the last dictionary with s1 = -more in place of 0
assert d2["z"][0] + d2["z"][1]["s1"] * -1 == 3620 and stays(15) and stays(-20) and not stays(F(151, 10)) and not stays(F(-201, 10))
P.says("in the last dictionary: 20", r"acts like $s_1 = -1$ in the last row, so it earns \$20 per hour", "while the turbine has between 80 and 115 MW", r"one more unit of cooling earns \$10")

# error analysis
P.says("because its reduced cost of 40 is the largest", "$160/2 = 80$ for cooling", r"The corner $(0, 80)$ earns \$3,200 per hour", "The ratios are 40, 70 and 160",
       r"The corner $(40, 60)$ earns \$3,600 per hour", r"$(70, 30)$ and $(70, 0)$, earn \$3,300 and \$2,100 per hour", r"$3,600 - 20 \cdot 0 - 10 \cdot 30 = 3,300$")
near(100 - 70 - 30, 0), near(160 - 70 - 60, 30), near(row(70, 30), 3300)

# ------------------------------------------------------------------ exercises
heat = Program([20, 50], [[1, 2], [1, 0], [0, 1]], [80, 50, 30])
h0, h1, h2 = (heat.dictionary(b) for b in (["s1", "s2", "s3"], ["s1", "s2", "x2"], ["x1", "s2", "x2"]))
assert heat.ratios(h0, "x2") == {"s1": 40, "s2": None, "s3": 30} and heat.ratios(h1, "x1") == {"s1": 20, "s2": 50, "x2": None}
status, best, x, price = heat.highs()
P.answers("p-heat", [h1["z"][0], best, price[0]])
near(h2["z"][0], best, 1e-6), near(x[0], 20, 1e-6), near(x[1], 30, 1e-6)
says_rows(h1, "x2", "s1", "s2", "z"), says_rows(h2, "x1", "z")
P.says("the ratios 40, none and 30", "the ratios 20, 50 and none", "20 MW of heat and 30 MW of electricity", r"earn \$1,900 per hour", "fuel row answers 40 and the generator 30")

steam = Program([50, 80], [[1, 1], [-1, 1], [1, 0]], [70, 30, 60])
q0, q1, q2, wrong = (steam.dictionary(b) for b in (["s1", "s2", "s3"], ["s1", "x2", "s3"], ["x1", "x2", "s3"], ["s1", "x1", "s3"]))
assert steam.ratios(q0, "x2") == {"s1": 70, "s2": 30, "s3": None} and steam.ratios(q1, "x1") == {"s1": 20, "x2": None, "s3": 60}
P.says(*[line(q1, v, "&") for v in ("z", "s1", "x2", "s3")])
P.answers("p-negative", [steam.ratios(q1, "x1")["s1"], steam.highs()[1]])
assert wrong["x1"][0] == -30 and wrong["z"][0] == -1500
P.says("would set $x_1 = -30$", "fall from 2,400 to $-1,500$", "The correct ratios are 20, none and 60", r"The plan $(20, 50)$ is optimal and earns \$5,000 per hour")
says_rows(q2, "x1", "x2", "z")
near(q2["z"][0], 5000), near(q2["x1"][0], 20), near(q2["x2"][0], 50)

# four dictionaries, read from the page's own table
table = {m[0]: m[1:] for m in re.findall(r"^\| ([A-D]) \| \$z = (.*?)\$ \| \$(x_2 = .*?)\$ and \$(s_1 = .*?)\$ \|$", P.raw, re.M)}
assert sorted(table) == list("ABCD")


def terms(s):
    s = s.split("=")[-1].replace(" ", "")
    k = {v: float({"": 1, "+": 1, "-": -1}.get(a, a)) for a, v in re.findall(r"([+-]?\d*)([xs]_\d)", s)}
    return float(re.match(r"-?\d+", s).group()), k


verdict = {}
for who, rows in table.items():
    (z, cost), *rest = map(terms, rows)
    up = [v for v, k in cost.items() if k > 0]
    if min(c for c, _ in rest) < 0:
        verdict[who] = "no plan"
    elif not up:
        verdict[who] = "optimal"
    else:
        ratio = [c / -k[up[0]] for c, k in rest if k.get(up[0], 0) < 0]
        verdict[who] = "unbounded" if not ratio else "degenerate" if min(ratio) == 0 else "step"
assert verdict == {"A": "optimal", "B": "unbounded", "C": "degenerate", "D": "no plan"}, verdict
P.says("A is optimal with the value 90", "the constants 6 and 4", "B is unbounded: $x_1$ has the reduced cost 5", "with the ratios 5 and 0", "$z$ stays at 60", "because $s_1 = -4$", "no feasible plan earns more than 120")

# the code of the page: thirty lines for the three functions; then the program of the exercise with the old rules, with the solution's two lines, and by position
cells = re.findall(r"^```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)
lines = [s for code in cells[:2] for f in re.findall(r"^def .*\n(?: .*\n)+", code, re.M) for s in f.rstrip().split("\n")]
P.says("The method in thirty lines")
near(len(lines), 30)
space = {}


def run(code):
    with contextlib.redirect_stdout(io.StringIO()):
        exec(code, space)


run(cells[0]), run(cells[1])
c, A, b = np.array([4, 3, -9, -2]), np.array([[-7, -3, 7, 2], [2, 1, -3, -1], [0, 1, 0, 0]]), np.array([0, 0, 1])
P.says("4x_1 + 3x_2 - 9x_3 - 2x_4", r"{-7x_1} - 3x_2 + 7x_3 + 2x_4 \le 0", r"2x_1 + x_2 - 3x_3 - x_4 \le 0", r"x_2 \le 1")


def path(limit):
    """the sets of basic variables that the method visits, and its result"""
    m, n = A.shape
    nonbasic, basic, seen, rule = list(range(n)), list(range(n, n + m)), [], space["pivot"]

    def spy(D, r, k):
        seen.append(tuple(sorted(basic)))
        nonbasic[k-1], basic[r-1] = basic[r-1], nonbasic[k-1]
        return rule(D, r, k)
    space["pivot"] = spy
    out = space["simplex"](c, A, b, limit)
    space["pivot"] = rule
    return seen, out


def choose(**new):
    """the page's second cell with other lines for k and r"""
    code = cells[1]
    for name, old in (("k", r"k = 1 \+ np\.argmax.*"), ("r", r"r = min\(rows.*")):
        if name in new:
            code, n = re.subn("^( +)" + old + "$", lambda m: "\n".join(m[1] + s for s in new[name]), code, flags=re.M)
            assert n == 1, (name, n)
    run(code)


seen, (status, x, z) = path(1000)
assert status == "stopped" and x is None and len(z) == 1001 and set(z) == {0.0} and seen[0] == seen[6] and len(set(seen)) == 6
P.says("after six pivots the first dictionary returns", "the limit of 1,000 pivots, still at $z = 0$")
good, k, r = re.search(r"^```\{\.python\}\n(good = .*)\n(k = .*)\n\.\.\.\n(r = .*)\n```", P.raw, re.M).groups()
exact = Program(c.tolist(), A.tolist(), b.tolist()).highs()
# every pair of a rule for k (largest reduced cost, first column, smallest number) and a rule for r (first of the tied rows, smallest number): pivots to the optimum, None for a circle
enter = {"largest": None, "column": ["k = next(k for k in range(1, n + 1) if D[0, k] > 1e-9)"], "number": [good, k]}
pivots = {}
for how, new in enter.items():
    for tie in ("first", "number"):
        choose(**({"k": new} if new else {}), **({"r": [r]} if tie == "number" else {}))
        walk, (status, x, z) = path(1000)
        if status == "stopped":
            assert walk[:7] == seen[:7] and set(z) == {0.0}, (how, tie)     # the same six pivots, over and over
            pivots[how, tie] = None
        else:
            assert status == "optimal" and np.allclose(x, [0, 1, 0, 1]) and abs(z[-1] - 1) < 1e-9 and len(set(walk)) == len(walk), (how, tie)
            pivots[how, tie] = len(z) - 1
assert pivots == {("largest", "first"): None, ("column", "first"): None, ("number", "first"): 6, ("largest", "number"): 3, ("column", "number"): 3, ("number", "number"): 3}, pivots
P.answers("p-bland", [pivots["number", "number"], exact[1]])
P.says("Three pivots now lead to $x_2 = x_4 = 1$ with $z = 1$", "the one for `r` the method ends after three pivots, with the one for `k` after six",
       "With the old line for `r`, however, choosing the first *column* with a positive reduced cost instead of the smallest variable number leads to the same cycle")
run(cells[1])

# the best plans when the grid pays 20
cheap = Program([20, 40], plant.A, plant.b)
g1 = cheap.dictionary(["s1", "s2", "x2"])
assert g1["z"] == (3200, {"x1": 0, "s3": -20})
P.says(r"$z = 3,200 + (20 - \tfrac12 \cdot 40)\,x_1 - 20s_3 = 3,200 - 20s_3$", r"each earns \$3,200 per hour", "from $(0, 80)$ to $(40, 60)$")
near(cheap.highs()[1], 3200, 1e-6)
ends = []
for sense in (cp.Minimize, cp.Maximize):
    v = cp.Variable(2, nonneg=True)
    cp.Problem(sense(v[0]), [np.array(plant.A) @ v <= np.array(plant.b), 20*v[0] + 40*v[1] >= 3200]).solve(solver=cp.HIGHS)
    ends.append(v.value)
near(ends[0][0], 0, 1e-6), near(ends[0][1], 80, 1e-6), near(ends[1][0], 40, 1e-6), near(ends[1][1], 60, 1e-6)

# ------------------------------------------------------------------ questions
rng = np.random.default_rng(6)
status, x, z = space["simplex"](rng.uniform(20, 60, 100), rng.uniform(0, 1, (50, 100)), np.full(50, 100))
assert status == "optimal"
P.says(f"and {len(z)-1} pivots were enough", r"about $2 \cdot 10^{40}$ choices")
near(comb(150, 50) / 1e40, 2, 0.05)
for n in range(1, 9):                                                      # the programs of Klee and Minty in their textbook form
    c = np.array([10.0**(n - j) for j in range(1, n + 1)])
    A = np.array([[2.0 * 10**(i - j) if j < i else float(i == j) for j in range(1, n + 1)] for i in range(1, n + 1)])
    near(len(space["simplex"](c, A, np.array([100.0**(i - 1) for i in range(1, n + 1)]), 5000)[2]) - 1, 2**n - 1)
P.says("takes $2^n - 1$ pivots")
kw = space["simplex"](np.array([30, 0.04]), np.array([[1, 0.001], [1, 0], [1, 0.002]]), np.array([100, 70, 160]))
near(len(kw[2]) - 1, 3), near(kw[1][0], 40, 1e-6), near(kw[1][1], 60000, 1e-4)
near(len(space["simplex"](np.array([30, 40]), np.array(plant.A), np.array(plant.b))[2]) - 1, 2)
P.says("reduced cost 0.04 instead of 40", "three pivots instead of two")
P.done()
