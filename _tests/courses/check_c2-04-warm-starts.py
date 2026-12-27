"""Numbers of the session on warm starts. The small site is solved here by pivots on dictionaries of fractions, a method of its own next to the matrices of
the page and the determinants of the lab; the statements are tested on random programs, the counts of the large model with HiGHS."""
import contextlib
import io
import itertools
import json
import re
from fractions import Fraction as F

import highspy
import numpy as np
import scipy.sparse as sp
from meridia import again, lp, mini, whole
from page_numbers import Page, near
from scipy.sparse.linalg import splu

P = Page("large-scale-optimization/04-warm-starts")


# ---------------------------------------------------------------- dictionaries of fractions
class Dictionary:
    """each basic variable, and z, as a constant plus a coefficient for each nonbasic variable"""

    def __init__(self, value, rows):
        self.order = list(value) + [f"s_{i + 1}" for i in range(len(rows))]
        self.z = [F(0), {x: F(v) for x, v in value.items()}]
        self.left = {f"s_{i + 1}": [F(b), {x: -F(a.get(x, 0)) for x in value}] for i, (a, b) in enumerate(rows)}

    def copy(self):
        d = Dictionary({}, [])
        d.order, d.z, d.left = list(self.order), [self.z[0], dict(self.z[1])], {k: [v[0], dict(v[1])] for k, v in self.left.items()}
        return d

    def express(self, start, terms):
        """start + sum of coefficient times any variable, in terms of the nonbasic variables"""
        q = [F(start), {n: F(0) for n in self.z[1]}]
        for x, a in terms.items():
            q0, qs = self.left[x] if x in self.left else (F(0), {x: F(1)})
            q[0] += F(a) * q0
            for n, v in qs.items():
                q[1][n] += F(a) * v
        return q

    def add(self, a, b):
        """one more row a @ x <= b with a slack of its own, which is basic"""
        name = f"s_{sum(n[0] == 's' for n in self.order) + 1}"
        self.left[name] = self.express(b, {x: -F(v) for x, v in a.items()})
        self.order.append(name)
        return name

    def pivot(self, leave, enter):
        q0, qs = self.left.pop(leave)
        e = qs[enter]
        new = [-q0 / e, {n: -v / e for n, v in qs.items() if n != enter} | {leave: 1 / e}]
        put = lambda q: [q[0] + q[1][enter] * new[0], {n: q[1].get(n, F(0)) + q[1][enter] * new[1][n] for n in new[1]}]
        self.z, self.left = put(self.z), {k: put(v) for k, v in self.left.items()} | {enter: new}

    def primal_ok(self):
        return all(v[0] >= 0 for v in self.left.values())

    def dual_ok(self):
        return all(v <= 0 for v in self.z[1].values())

    def ratios(self, leave):
        return {n: -self.z[1][n] / v for n, v in self.left[leave][1].items() if v > 0}

    def step(self):
        """one pivot of the method that can start: (leaves, enters, ratio); None at the optimum, ValueError if neither can start"""
        if self.primal_ok():
            enter = max(self.z[1], key=lambda n: (self.z[1][n], -self.order.index(n)))
            if self.z[1][enter] <= 0:
                return None
            ratio = {k: v[0] / -v[1][enter] for k, v in self.left.items() if v[1][enter] < 0}
            leave = min(ratio, key=lambda n: (ratio[n], self.order.index(n)))
            out = (leave, enter, ratio[leave])
        elif self.dual_ok():
            leave = min(self.left, key=lambda n: self.left[n][0])
            ratio = self.ratios(leave)
            if not ratio:
                raise ArithmeticError("infeasible: " + leave)
            enter = min(ratio, key=lambda n: (ratio[n], self.order.index(n)))
            out = (leave, enter, ratio[enter])
        else:
            raise ValueError("neither method can start")
        self.pivot(leave, enter)
        return out

    def run(self):
        """to the optimum; the list of the corners (x_1, x_2) after each pivot"""
        way = []
        while self.step():
            way.append(self.at())
        return way

    def at(self, names=("x_1", "x_2")):
        return tuple(float(self.left[n][0]) if n in self.left else 0.0 for n in names)

    def y(self, k):
        return [float(-self.z[1].get(f"s_{i + 1}", 0)) for i in range(k)]


num = lambda v: ("\\tfrac%d%d" % (v.numerator, v.denominator)) if v.denominator != 1 else f"{v.numerator:,}"


def tex(q):
    """constant and terms as on the page: -20 - s_1 + s_2"""
    out = ("-" if q[0] < 0 else "") + num(abs(q[0])) if q[0] else ""
    for n in sorted(q[1]):
        v = q[1][n]
        if v:
            out += (" - " if v < 0 else " + " if out else "") + ("" if abs(v) == 1 else num(abs(v)) + (" " if v.denominator != 1 else "")) + n
    return out


SITE = {"x_1": 50, "x_2": 40}
ROWS = [({"x_1": 1, "x_2": 1}, 120), ({"x_1": 2, "x_2": 1}, 200)]
old = Dictionary(SITE, ROWS)
assert old.run() == [(100, 0), (80, 40)]                                                              # 2 pivots for the old model
P.says("$z$ = 5,600 - 30s_1 - 10s_2".replace("$z$", "z"), "x_1 &= 80 + s_1 - s_2 \\\\", "x_2 &= 40 - 2s_1 + s_2 \\\\", "z &= " + tex(old.z))
assert (tex(old.z), tex(old.left["x_1"]), tex(old.left["x_2"])) == ("5,600 - 30s_1 - 10s_2", "80 + s_1 - s_2", "40 - 2s_1 + s_2")


def after(row, limit, start=old):
    d = start.copy()
    return d, d.add(row, limit)


def scratch(rows, value=SITE):
    d = Dictionary(value, rows)
    return len(d.run()), d


# ---------------------------------------------------------------- the vote and the first example: at most 60 MW of solar
d, s3 = after({"x_1": 1}, 60)
P.says(f"$s_3 = 60 - x_1 = {tex(d.left[s3])}$", f"violates the limit by {-d.left[s3][0]} MW", "Only $s_2$ can raise $s_3$ to zero", f"worth 1,000 less, 50 for each lost megawatt")
near(50 * (80 - 60), 1000)
assert set(d.ratios(s3)) == {"s_2"} and d.dual_ok() and not d.primal_ok()
assert d.step() == ("s_3", "s_2", 10) and d.step() is None
P.says(f"The new row gives $s_2 = {tex(d.left['s_2'])}$", f"$x_1 = {tex(d.left['x_1'])}$, $x_2 = {tex(d.left['x_2'])}$ and $z = {tex(d.z)}$",
       "the plan (60, 60) is feasible", "worth more than 5,400", "The new optimum is 60 MW of each, worth 5,400")
near(lp([-50, -40], [[-1, -1], [-2, -1], [-1, 0]], [-120, -200, -60]).cost, -5400)
P.says("40 for a megawatt of connection, and 10 for a megawatt of the limit, which is the difference between solar and wind", f"because {d.left['s_2'][0]} hectares stay unused")
assert d.y(3) == [40, 0, 10]
assert scratch(ROWS + [({"x_1": 1}, 60)])[0] == 2                                                      # from (0, 0)
limit60 = d

# ---------------------------------------------------------------- the discussion: 3 x1 + 2 x2 <= 300, with either variable entering
d, s3 = after({"x_1": 3, "x_2": 2}, 300)
P.says(f"the new row is $s_3 = {tex(d.left[s3])}$")
r = d.ratios(s3)
P.says(f"The ratios are {r['s_1']} for $s_1$ and {r['s_2']} for $s_2$")
for enter, more, where in (("s_2", "", "at (60, 60)"), ("s_1", "", "at (100, 0), a feasible plan that is not optimal")):
    q = d.copy()
    q.pivot(s3, enter)
    assert q.primal_ok() and q.dual_ok() == (enter == "s_2") and str(tuple(int(v) for v in q.at())) in where
    P.says(f"If ${enter}$ enters, $z = {tex(q.z)}$ {where}")

# ---------------------------------------------------------------- the derivation of the ratio: random dictionaries, every variable that may enter
rng = np.random.default_rng(4)
tested = 0
for _ in range(300):
    n = int(rng.integers(2, 6))
    q = Dictionary({}, [])
    names = [f"x_{j}" for j in range(n)]
    q.order = names + ["r"]
    q.z = [F(int(rng.integers(0, 50))), {x: -F(int(rng.integers(0, 9)), int(rng.integers(1, 4))) for x in names}]
    q.left = {"r": [-F(int(rng.integers(1, 9))), {x: F(int(rng.integers(-5, 6)), int(rng.integers(1, 4))) for x in names}]}
    ratio = q.ratios("r")
    for x in ratio:
        w = q.copy()
        w.pivot("r", x)
        assert w.z[0] == q.z[0] + ratio[x] * q.left["r"][0] and w.z[1]["r"] == -ratio[x]               # line 3
        assert all(w.z[1][j] == q.z[1][j] + ratio[x] * q.left["r"][1][j] for j in names if j != x)
        assert w.dual_ok() == (ratio[x] == min(ratio.values()))                                        # lines 4 and 5
        tested += 1
assert tested > 400

# ---------------------------------------------------------------- the definition of a basis, and the dictionary from the inverse
B = np.array([[1, 1], [2, 1.0]])
inv = np.linalg.inv(B)
near(np.abs(inv - [[-1, 1], [2, -1]]).max(), 0, 1e-12)
near(np.abs(inv @ [120, 200] - [80, 40]).max(), 0, 1e-12)
y = np.array([50, 40]) @ inv
near(np.abs(y - [30, 10]).max(), 0, 1e-12)
P.says("\\begin{pmatrix} 1 & 1 \\\\ 2 & 1 \\end{pmatrix}$ has the inverse $B^{-1} = \\begin{pmatrix} -1 & 1 \\\\ 2 & -1 \\end{pmatrix}",
       "$\\bar x_B = B^{-1}b = (-120 + 200,\\; 240 - 200) = (80, 40)$", "$y^\\top = (50, 40)\\,B^{-1} = (30, 10)$", "so its reduced cost is $0 - 30 = -30$. For $s_2$ it is $-10$")


def basis_of(c, A, b, basis):
    """basic solution, multipliers and reduced costs of formula (4.4)"""
    B = A[:, basis]
    y = np.linalg.solve(B.T, c[basis])
    return np.linalg.solve(B, b), y, c - y @ A


def optimal_basis(c, A, b):
    """by comparing all bases, never by a simplex method: the primal and dual feasible ones"""
    for basis in itertools.combinations(range(A.shape[1]), A.shape[0]):
        if abs(np.linalg.det(A[:, basis])) > 1e-9:
            x, y, r = basis_of(c, A, b, list(basis))
            if x.min() > -1e-9 and r.max() < 1e-9:
                return list(basis)


# lines 1 to 6 of the dictionary, and Proposition 4.4 with (a) to (d) and its bounds, on random programs max c'x, A x = b, x >= 0
done = moved = 0
while done < 150:
    m, n = int(rng.integers(1, 4)), int(rng.integers(2, 5))
    A = np.hstack([rng.integers(-1, 6, (m, n)), np.eye(m)])
    b, c = rng.integers(1, 20, m).astype(float), np.append(rng.integers(-3, 9, n), np.zeros(m)).astype(float)
    basis = optimal_basis(c, A, b)
    if basis is None:
        continue                                                                                       # unbounded
    done += 1
    N = [j for j in range(n + m) if j not in basis]
    xB, y, red = basis_of(c, A, b, basis)
    x = np.zeros(n + m)
    x[N] = rng.uniform(-3, 3, n)
    x[basis] = np.linalg.solve(A[:, basis], b - A[:, N] @ x[N])                                        # any point with A x = b
    near(np.abs(x[basis] - (xB - np.linalg.solve(A[:, basis], A[:, N]) @ x[N])).max(), 0, 1e-8)
    near(c @ x, y @ b + red[N] @ x[N], 1e-7)
    b2, c2 = b + rng.integers(-15, 16, m), c + np.append(rng.integers(-6, 7, n), np.zeros(m))
    assert basis_of(c, A, b2, basis)[2].max() < 1e-9 and basis_of(c2, A, b, basis)[0].min() > -1e-9    # (a), (d)
    s = lp(-c, np.vstack([A, -A]), np.append(b2, -b2))
    if s.status == "optimal":
        assert -s.cost <= y @ b2 + 1e-7                                                                # the bound of (a)
        moved += -s.cost < y @ b2 - 1e-7
    ak, ck = rng.integers(-1, 6, m).astype(float), float(rng.integers(0, 12))
    xk, _, rk = basis_of(np.append(c, ck), np.hstack([A, ak[:, None]]), b, basis)                      # (c)
    assert xk.min() > -1e-9
    near(rk[-1], ck - y @ ak, 1e-8)
    w, beta = np.append(rng.integers(-3, 6, n), rng.integers(-2, 3, m)).astype(float), float(rng.integers(-5, 20))     # (b), a row that may contain slacks
    A3 = np.block([[A, np.zeros((m, 1))], [w, np.ones((1, 1))]])
    x3, y3, r3 = basis_of(np.append(c, 0), A3, np.append(b, beta), basis + [n + m])
    near(np.abs(y3 - np.append(y, 0)).max(), 0, 1e-8)
    near(np.abs(r3[:-1] - red).max(), 0, 1e-8)
    near(np.linalg.det(A3[:, basis + [n + m]]), np.linalg.det(A[:, basis]), 1e-7)
    near(y3 @ np.append(b, beta), y @ b, 1e-7)
    s = lp(-c, np.vstack([A, -A, -w]), np.concatenate([b, -b, [-beta]]))
    if s.status == "optimal":
        assert -s.cost <= y @ b + 1e-7                                                                 # the bound of (b)
        moved += -s.cost < y @ b - 1e-7
assert moved > 50

# ---------------------------------------------------------------- the five changes
near(np.abs(inv @ [150, 200] - [50, 100]).max(), 0, 1e-12)
near(y_old := float(np.array([30, 10]) @ [150, 200]), 6500)
near(lp([-50, -40], [[-1, -1], [-2, -1]], [-150, -200]).cost, -6500)
P.says("The connection grows from 120 to 150 MW", "$B^{-1}(150, 200) = (50, 100)$", "to (50, 100), worth 6,500", "The new row has the constant $-20$. The dual simplex method takes one pivot, to 5,400")


def new_values(v, start):
    """the same basis with solar worth v: z written anew from the rows of x_1 and x_2"""
    d = start.copy()
    d.z = d.express(0, {"x_1": v, "x_2": 40})
    return d


d = new_values(90, old)
assert d.primal_ok() and not d.dual_ok()
P.says(f"The formula becomes $z = {tex(d.z)}$")
assert d.step() == ("x_2", "s_1", 20) and d.step() is None and d.z[0] == 9000 and d.at() == (100, 0)
P.says("The primal simplex method takes one pivot, to 9,000", "3. The value of solar rises from 50 to 90")
value_first = d.copy()
third = Dictionary(SITE | {"x_3": 64}, [({"x_1": 1, "x_2": 1, "x_3": 1}, 120), ({"x_1": 2, "x_2": 1, "x_3": 3}, 200)])
third.pivot("s_2", "x_1")
third.pivot("s_1", "x_2")
assert third.z[1]["x_3"] == 64 - 30 - 3 * 10 == 4 and third.step()[1] == "x_3" and third.step() is None and third.z[0] == 5760
P.says("worth 64 and takes 1 MW of connection and 3 hectares", "$64 - 30 - 3 \\cdot 10 = 4$. The primal simplex method takes one pivot, to 5,760")
both = new_values(90, old)
s3 = both.add({"x_1": 1}, 60)
assert both.left[s3][0] == -20 and both.z[1]["s_1"] == 10
try:
    both.step()
    raise AssertionError("a method started")
except ValueError:
    pass
q = new_values(90, limit60)
assert q.step() is None and q.z[0] == 7800                                                             # the limit first: 1 pivot, then none
s3 = value_first.add({"x_1": 1}, 60)
assert 1 + len(value_first.run()) == 3 and value_first.z[0] == 7800                                    # the value first: 1, then 2
P.says("A constant is $-20$ and a coefficient is $+10$, so neither method can start. With the limit first, one dual pivot is needed and the new value needs none; the optimum is worth 7,800. With the value first, three pivots are needed.")

# ---------------------------------------------------------------- three rounds, from the old basis and from (0, 0)
answers = [({"x_1": 5, "x_2": 3}, 510), ({"x_1": 3, "x_2": 2}, 312), ({"x_1": 4, "x_2": 3}, 430)]
d, rows, warm, cold, walks = old.copy(), list(ROWS), [], [], []
for k, ((a, b), name) in enumerate(zip(answers, ("$5x_1 + 3x_2 \\le 510$", "$3x_1 + 2x_2 \\le 312$", "$4x_1 + 3x_2 \\le 430$"))):
    before = d.z[0]
    s = d.add(a, b)
    rows.append((a, b))
    gap, r, line = -d.left[s][0], d.ratios(s), tex(d.left[s])
    assert gap > 0
    P.says(f"The slack of {name} is ${s} = {line}$. The ratios are {r[sorted(r)[0]]} and {r[sorted(r)[1]]}, so ${min(r, key=r.get)}$ enters")
    leave, enter, t = d.step()
    assert leave == s and enter == min(r, key=r.get) and d.step() is None
    x1, x2 = (int(v) for v in d.at())
    P.says(f"({x1}, {x2}), worth ${int(before):,} - {t} \\cdot {gap} = {int(d.z[0]):,}$")
    warm.append(1)
    fresh, e = scratch(rows)
    assert e.z[0] == d.z[0]
    cold.append(fresh)
    walks.append(Dictionary(SITE, rows).run())
    P.says(f"{1:5}{fresh:10}      ({x1}, {x2})")
rounds = d
assert cold == [3, 4, 5] and scratch(ROWS)[0] == 2
P.says("needs 2 pivots for the old model, then 3, 4 and 5", f"The three rounds cost {sum(warm)} pivots from the old basis and {sum(cold)} from scratch",
       "one in each round of [Example 4.4](#ex-rounds){.cx-ref}, against 3, 4 and 5 from $(0, 0)$")

# the figure: every dot stands on its corner, in the plane of solar power and unused connection
fig = P.raw[P.raw.index('id="fig-walks"'):P.raw.index("</figure>", P.raw.index('id="fig-walks"'))]
x0, w, y0, h = (float(v) for v in re.search(r'class="bg" x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', fig).groups() + re.search(r'class="bg" x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)"', fig).groups())
tick = {t: float(x) for x, t in re.findall(r'<text class="tx soft" x="([\d.]+)" y="[\d.]+" text-anchor="middle">(\d+)</text>', fig)}
high = {t: float(v) - 5 for v, t in re.findall(r'<text class="tx soft" x="[\d.]+" y="([\d.]+)" text-anchor="end">(\d+)</text>', fig)}
to_x = lambda px: 70 + 30 * (px - tick["70"]) / (tick["100"] - tick["70"])
to_s = lambda py: 20 * (high["0"] - py) / (high["0"] - high["20"])
dots = [(to_x(float(a)), to_s(float(b)), c) for c, a, b in re.findall(r'<circle class="dt ([^"]+)" cx="([\d.]+)" cy="([\d.]+)"', fig)]
free = lambda p: (p[0], 120 - p[0] - p[1])
want = [free(p) for p in walks[-1][:-1]] + [(80, 0), (75, 0), (72, 0), free(walks[-1][-1])]
assert len(dots) == len(want) == 8
for (a, b, _), (c, e) in zip(dots, want):
    near(a, c, 0.02)
    near(b, e, 0.02)
assert walks[-1] == [(100, 0), (90, 20), (84, 30), (76, 42), (70, 50)]
for p in walks[-1]:
    assert f">({p[0]:.0f}, {p[1]:.0f})</text>" in fig
lines = [[tuple(float(v) for v in q.split()) for q in re.sub("[MZ]", "", dd).split("L")] for dd in re.findall(r'<path class="ln s[234][^"]*" d="([^"]+)"', fig)]
assert len(lines) == 5
for (a, b), pts in zip(rows, lines):                                                                   # connection, land, rows 1 to 3
    for px, py in pts:
        x1, x2 = to_x(px), 120 - to_x(px) - to_s(py)
        near(a["x_1"] * x1 + a["x_2"] * x2, b, 0.1)

# ---------------------------------------------------------------- the functions of the page against the dictionaries of fractions
cells = re.findall(r"```python\n(.*?)```", P.raw, re.S)
page = {}
with contextlib.redirect_stdout(io.StringIO()) as out:
    exec(cells[0], page)
    exec(cells[1], page)
simplex, add_row = page["simplex"], page["add_row"]
for value_, A_, b_, word in (([50.0, 40, 0, 0], [[1.0, -1, 1, 0], [2, -1, 0, 1]], [120.0, 200], "unbounded"), ([-50.0, -40, 0, 0], [[1.0, 1, 1, 0], [2, 1, 0, 1]], [120.0, -200], "infeasible")):
    try:
        simplex(np.array(value_), np.array(A_), np.array(b_), [2, 3])
        raise RuntimeError("the function returned")
    except AssertionError as err:
        assert str(err) == word
P.says(out.getvalue().split("\n")[0])


def fourth(a, b):
    """a fourth row after the three rounds: pivots from the old basis and from (0, 0), by both programs"""
    d = rounds.copy()
    d.add(a, b)
    way = d.run()
    fresh, e = scratch(rows + [(a, b)])
    m = add_row(*page["model"], [a.get("x_1", 0), a.get("x_2", 0)], b)
    n = len(m[0])
    _, x, k = simplex(*m, page["basis"] + [n - 1])
    assert (len(way), fresh) == (k, simplex(*m, range(2, n))[2]) and e.z[0] == d.z[0]
    near(np.abs(x[:2] - d.at()).max(), 0, 1e-8)
    return len(way), fresh, d, way


w, f, d, way = fourth({"x_1": 1}, 40)
assert (w, f, d.at(), d.z[0]) == (1, 2, (40, 80), 5200)
P.says("Add the row `([1, 0], 40)` as a fourth answer. It allows 40 MW of solar, 30 less than the last plan")
near(rounds.at()[0] - 40, 30)

# ---------------------------------------------------------------- the master problem of the second cell, and what the questions say about its counts
table = re.findall(r"^ +([\d.]+) +([\d.]+) +(\d+) to (\d+)$", P.raw, re.M)
assert [t[2:] for t in table] == [("1", "10"), ("11", "20"), ("21", "30"), ("31", "40")]
few, many = [float(t[0]) for t in table], [float(t[1]) for t in table]
assert 1.5 < min(few) and max(few) < 4.5 and round(many[0]) == 4 and round(many[-1]) == 18 and many == sorted(many)
P.says("a new row takes two to four iterations on average, while the count from scratch grows from 4 to 18")

# ---------------------------------------------------------------- the model of Meridia: its size, its basis, and the iterations after four changes
five = dict(regions=5, weeks=4)
m = mini(**five)
c, A, b, ub = whole(m)
simple = dict(solver="simplex", presolve="off")
P.says(f"has {A.shape[0]:,} rows and {A.shape[1]:,} columns. Its dictionary would hold {A.shape[0] * A.shape[1] / 1e6:.0f} million numbers", f"# {A.shape[0]:,} rows")
s = lp(c, A, b, ub, **simple)
status = s.highs.getBasis()
basic = highspy.HighsBasisStatus.kBasic
cols = [j for j, v in enumerate(status.col_status) if v == basic]
slack = [i for i, v in enumerate(status.row_status) if v == basic]
Bm = sp.hstack([A.tocsc()[:, cols], sp.identity(A.shape[0], format="csc")[:, slack]], format="csc")
Bm.eliminate_zeros()
assert Bm.shape == (A.shape[0],) * 2
rest = Bm.tocsr()                                                                                      # rows and columns with a single entry first: they add nothing to the factors
while len(line := np.flatnonzero(np.diff(rest.indptr) == 1)) or len(np.flatnonzero(np.diff(rest.tocsc().indptr) == 1)):
    one = rest if len(line) else rest.T.tocsr()                                                        # the columns by the same step on the transposed matrix
    line = np.flatnonzero(np.diff(one.indptr) == 1)
    other = one.indices[one.indptr[line]]
    assert len(set(other)) == len(line)
    one = one[np.setdiff1d(np.arange(one.shape[0]), line)][:, np.setdiff1d(np.arange(one.shape[1]), other)]
    rest = one if one.shape[0] == 0 or len(np.flatnonzero(np.diff(rest.indptr) == 1)) else one.T.tocsr()
assert rest.shape[0] == rest.shape[1] < 200                                                            # what is left, by three rules for the order of the columns
for order in ("COLAMD", "MMD_ATA", "MMD_AT_PLUS_A"):
    lu = splu(rest.tocsc(), permc_spec=order)
    both_factors = Bm.nnz - rest.nnz + lu.L.nnz + lu.U.nnz - rest.shape[0]                             # the ones on the diagonal of L are not stored
    assert Bm.nnz <= both_factors < 1.01 * Bm.nnz
near(Bm.nnz, 14_700, 200)
P.says("At the optimum of Meridia, $B$ has about 14,700 nonzero entries, and the factors have hardly more")
co2 = np.concatenate([0 * m.cx] + [k.co2 for k in m.blocks])
share = {}
for cap in (28, 20):
    s = lp(c, A, b, ub, **simple)
    share[cap] = again(s, rows=([-co2], [-cap])).iterations / lp(c, whole(m, cap=cap)[1], np.append(b, -cap), ub, **simple).iterations
P.says(f"a cap of 20 million tonnes takes {share[20]:.0%} instead of {share[28]:.0%}", f"{share[28]:4.0%} a cap of 28 Mt of CO2")
dear = whole(mini(**five, gas_price=45))[0]
count = {}
for method in (1, 4):
    s = lp(c, A, b, ub, **simple)
    s.highs.setOptionValue("simplex_strategy", method)
    count[method] = again(s, c=dear).iterations
assert 4 < count[1] / count[4] < 5
P.says("needs more than four times as many iterations as the primal method")

# ---------------------------------------------------------------- the audit and the entry of the table
P.says("so it violates the limit by 20", "which is still $5,600 - 30s_1 - 10s_2$", "The new optimum is $(60, 60)$, worth 5,400, with the multipliers $(40, 0, 10)$",
       "one from the old basis, two from $(0, 0)$", "The new optimum after one pivot, (60, 60)", "It falls from 5,600 to 5,400")

# ---------------------------------------------------------------- exercise: 4 x1 + 3 x2 <= 410
d, s3 = after({"x_1": 4, "x_2": 3}, 410)
r, line = d.ratios(s3), tex(d.left[s3])
P.says(f"= {line}$", f"The ratios are $30/2 = {r['s_1']}$ for $s_1$ and $10/1 = {r['s_2']}$ for $s_2$, so $s_2$ enters")
gap = float(d.left[s3][0])
q = d.copy()
q.pivot(s3, "s_1")
s1 = tex(q.left["s_1"])
wrong = tex(q.z)
assert q.primal_ok() and not q.dual_ok() and q.at() == (95, 10)
d.step()
assert d.step() is None and d.at() == (50, 70)
P.says(f"with $s_2 = {tex(d.left['s_2'])}$. Then $x_1 = {tex(d.left['x_1'])}$, $x_2 = {tex(d.left['x_2'])}$ and $z = {tex(d.z)}$", "The plan is (50, 70), worth 5,300, and the multipliers are $(10, 0, 10)$",
       "the ratio times the violation, $10 \\cdot 30$", f"With $s_1 = {s1}$ the formula becomes $z = {wrong}$. The plan (95, 10) is feasible")
assert d.y(3) == [10, 0, 10]
P.answers("p-cut", [gap, float(d.z[0]), d.y(3)[2]])

# ---------------------------------------------------------------- exercise: one offer, before and after the limit
offer = {"x_1": 1, "x_2": 1, "x_3": 1}, {"x_1": 2, "x_2": 1, "x_3": 3}
before = Dictionary(SITE | {"x_3": 46}, [(offer[0], 120), (offer[1], 200)])
before.pivot("s_2", "x_1")
before.pivot("s_1", "x_2")
assert before.dual_ok()
now = before.copy()
now.add({"x_1": 1}, 60)
now.pivot("s_3", "s_2")                                                                                # the pivot of Example 4.1: the optimal basis without the offer
assert set(limit60.left) == {"x_1", "x_2", "s_2"} == set(now.left)
B3 = np.linalg.inv(np.array([[1, 1, 0], [2, 1, 1], [1, 0, 0.0]]))
near(np.abs(B3 - [[0, 0, 1], [1, 0, -1], [-1, 1, -1]]).max(), 0, 1e-12)
P.says("\\begin{pmatrix} 0 & 0 & 1 \\\\ 1 & 0 & -1 \\\\ -1 & 1 & -1 \\end{pmatrix}")
y3 = np.array([50, 40, 0]) @ B3
near(np.abs(y3 - [40, 0, 10]).max(), 0, 1e-12)
way = B3 @ [1, 3, 0]
near(np.abs(way - [0, 1, 2]).max(), 0, 1e-12)
r1, r2 = float(before.z[1]["x_3"]), float(now.z[1]["x_3"])
near(r1, 46 - 30 - 3 * 10)
near(r2, 46 - 40)
leave, enter, t = now.step()
assert (leave, enter, t) == ("s_2", "x_3", 10) and now.step() is None and now.at(("x_1", "x_2", "x_3")) == (60, 50, 10) and now.y(3) == [37, 3, 7]
P.answers("p-offer", [r1, r2, float(now.z[0])])
P.says("the reduced cost is $46 - 30 - 3 \\cdot 10 = -14$", "= (40, 0, 10)$. The reduced cost is $46 - 40 - 3 \\cdot 0 = 6$", "$d = (0, 1, 2)$", "The ratios are $60/1$ for $x_2$ and $20/2$ for $s_2$",
       "60 MW of solar, 50 of wind and 10 of the offer, worth $5,400 + 6 \\cdot 10 = 5,460$. The multipliers are now $(37, 3, 7)$")

# ---------------------------------------------------------------- exercise: solar worth 90 and at most 30 MW of wind
d = new_values(90, old)
P.says(f"The formula for the value becomes $z = {tex(d.z)}$")
s3 = d.add({"x_2": 1}, 30)
P.says(f"$s_3 = 30 - x_2 = {tex(d.left[s3])}$")
assert not d.primal_ok() and not d.dual_ok() and [n for n, v in d.left[s3][1].items() if v > 0] == ["s_1"]
d.pivot(s3, "s_1")
assert d.primal_ok() and d.at() == (85, 30) and d.z[0] == 8850
P.says("leads to the plan (85, 30), worth 8,850", f"$s_1 = {tex(d.left['s_1'])}$ gives $z = {tex(d.z)}$", f"$s_3$ enters and $x_2 = {tex(d.left['x_2'])}$ leaves")
assert d.step()[:2] == ("x_2", "s_3") and d.step() is None and d.at() == (100, 0)
P.answers("p-early", [float(d.z[0])])
near(lp([-90, -40], [[-1, -1], [-2, -1], [0, -1]], [-120, -200, -30]).cost, -9000)
v = new_values(90, old)
v.step()
v.add({"x_2": 1}, 30)
assert v.step() is None and v.at() == (100, 0)                                                         # value first: 1 pivot in all
u, s3 = after({"x_2": 1}, 30)
first = len(u.run())
u = new_values(90, u)
assert (first, len(u.run()), u.z[0]) == (1, 1, 9000)                                                   # limit first: 2
P.says("One pivot in all. In the other order it takes two: a dual pivot to (85, 30) for the limit, then the primal pivot")

# ---------------------------------------------------------------- exercise: how deep may a row cut? the code of the solution, run as it stands
code = re.search(r"\{#p-deep\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
with contextlib.redirect_stdout(io.StringIO()) as out:
    exec(code, page)
printed = [re.findall(r"-?\d+\.?\d*", ln) for ln in out.getvalue().strip().split("\n")]
both, reached = {}, []
for u, ln in zip((45, 35, 25, 10), printed):
    w, f, d, way = fourth({"x_2": 1}, u)
    both[u] = (w, f, way)
    x1, x2, z = *d.at(), float(d.z[0])
    assert [int(ln[0]), int(ln[1]), int(ln[2])] == [u, w, f]
    near(float(ln[3]), x1, 0.006)
    near(float(ln[5]), z, 0.06)
    P.says(f"| {u} | {w} | {f} | ({round(x1, 2):g}, {x2:g}) | {z:,.1f} |")
    reached.append([k for k, (a, b) in enumerate(rows) if abs(a["x_1"] * x1 + a["x_2"] * x2 - b) < 1e-9])
assert reached == [[4], [3], [2], [1]]                                                                 # the optimum leaves the rows of the operator one after the other and ends on the land
P.says("This deep cut moves it past the operator's three rows, and each of them can cost the dual simplex method a pivot")
P.answers("p-deep", [both[35][0], both[10][0], both[10][1]])
x1, x2 = both[35][2][0]
near(4 * x1 + 3 * x2, 430)
near(x1, 81.25)
near(3 * x1 + 2 * x2, 313.75)
P.says("to (81.25, 35). There $3x_1 + 2x_2 = 313.75$, which is more than 312", "the row $x_2 \\le 35$ takes two pivots", "with 2 pivots instead of 3")

# ---------------------------------------------------------------- exercise: no variable can enter
d = old.copy()
s3 = d.add({"x_1": -1, "x_2": -1}, -130)
P.says(f"$s_3 = x_1 + x_2 - 130 = {tex(d.left[s3])}$")
try:
    d.step()
    raise AssertionError("a pivot was found")
except ArithmeticError:
    pass
A3, b3 = np.array([[1, 1, 1, 0, 0], [2, 1, 0, 1, 0], [-1, -1, 0, 0, 1.0]]), np.array([120, 200, -130.0])
rho = np.linalg.solve(A3[:, [0, 1, 4]].T, [0, 0, 1])
near(np.abs(rho - [1, 0, 1]).max(), 0, 1e-12)
assert (rho @ A3).min() > -1e-12 and lp(np.zeros(2), [[-1, -1], [-2, -1], [1, 1]], [-120, -200, 130]).status == "infeasible"
near(rho @ b3, -10)
P.says("In (a) $\\rho = (1, 0, 1)$", "add up to $0 \\le -10$")
certified = 0
for _ in range(400):                                                                                   # (b) and (c) on random programs that start dual feasible
    m, n = int(rng.integers(2, 5)), int(rng.integers(1, 4))
    A0, b0 = rng.integers(-4, 5, (m, n)).astype(float), rng.integers(-9, 10, m).astype(float)
    q = Dictionary({f"x_{j + 1}": -int(rng.integers(0, 5)) for j in range(n)}, [({f"x_{j + 1}": int(A0[i, j]) for j in range(n)}, int(b0[i])) for i in range(m)])
    try:
        for _ in range(60):
            if q.step() is None:
                break
    except ArithmeticError as err:
        full, names = np.hstack([A0, np.eye(m)]), [f"x_{j + 1}" for j in range(n)] + [f"s_{i + 1}" for i in range(m)]
        # the leaving row is still in the dictionary: its basis, and the row of the inverse that belongs to it
        leave = str(err).split(": ")[1]
        basis = [names.index(k) for k in q.left]
        rho = np.linalg.solve(full[:, basis].T, [float(k == leave) for k in q.left])
        assert (rho @ full).min() > -1e-9 and rho.min() > -1e-9 and rho @ b0 < -1e-9
        near(rho @ b0, float(q.left[leave][0]), 1e-8)
        assert lp(np.zeros(n), -A0, -b0).status == "infeasible"
        certified += 1
assert certified > 40

# ---------------------------------------------------------------- the questions: what HiGHS counts for the first example
small = lambda rows: ([[-a.get("x_1", 0), -a.get("x_2", 0)] for a, _ in rows], [-b for _, b in rows])
s = lp([-50, -40], *small(ROWS), presolve="off")
w = again(s, rows=([[-1.0, 0]], [-60.0]))
f = lp([-50, -40], *small(ROWS + [({"x_1": 1}, 60)]), presolve="off")
near(w.cost, -5400)
P.says(f"HiGHS reports {w.iterations} iteration from the old basis and {f.iterations} from scratch, without presolve; by hand the second count is 2")

# the rule of the smallest index in both choices ends every run, also with many ratios of zero
for _ in range(300):
    m, n = int(rng.integers(2, 6)), int(rng.integers(2, 5))
    q = Dictionary({f"x_{j + 1}": -int(rng.integers(0, 2)) for j in range(n)}, [({f"x_{j + 1}": int(rng.integers(-2, 3)) for j in range(n)}, int(rng.integers(-3, 4))) for _ in range(m)])
    for k in range(400):
        low = [v for v in q.order if v in q.left and q.left[v][0] < 0]
        if not low:
            break
        r = q.ratios(low[0])
        if not r:
            break
        q.pivot(low[0], min(r, key=lambda v: (r[v], q.order.index(v))))
    else:
        raise AssertionError("the method runs in a circle")
P.says("among all basic variables with a negative value, and among all variables with the smallest ratio, take the one with the smallest index")
# the smallest number of a row in place of the smallest index of a variable does not do: on this program the method then runs in a circle of 12 bases
ends = []
for by_index in (True, False):
    q = Dictionary({f"x_{j + 1}": 0 for j in range(5)}, [({f"x_{j + 1}": v for j, v in enumerate(a)}, b) for a, b in (
        ([2, -2, 3, 0, -2], -1), ([1, 0, 2, 0, -2], -3), ([1, 2, 0, -1, 1], -1), ([0, 3, 3, 3, 0], 2))])
    place, seen = list(q.left), []                                                                     # the basic variable of each row
    while place not in seen:
        seen.append(list(place))
        low = [v for v in place if q.left[v][0] < 0]
        leave = min(low, key=q.order.index) if by_index else low[0]
        r = q.ratios(leave)
        if not r:
            break
        place[place.index(leave)] = enter = min(r, key=lambda v: (r[v], q.order.index(v)))
        q.pivot(leave, enter)
    ends.append((len(seen), seen.index(place)))
assert ends == [(8, 7), (18, 6)]                                                                       # 7 pivots to the proof that no plan exists; back at the basis of step 6 after step 18
P.done()
