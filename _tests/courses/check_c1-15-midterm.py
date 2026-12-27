"""Practice midterm of the first course: every number of the statements and of the solutions, computed from the data of each problem and, where there is a
second way, by a solver. The optimum, the prices and the multipliers are shown to be the only ones."""
import itertools
import re
from fractions import Fraction as F

import cvxpy as cp
import numpy as np
from page_numbers import Page, near

P = Page("energy-optimization/15-midterm")
exam, solutions = P.raw.split("{#solutions}")


def part(name, text=P.raw):
    return re.search(r"\{#%s\}(.*?)(?=\n#{2,3} |\n<details|\Z)" % name, text, re.S).group(1)


# ---- the frame: points and minutes of the problems and of their parts, in the exam and in the solutions
heads = re.findall(r'\.cx-prob data-kind="[a-z]+" data-min="(\d+)" data-points="(\d+)"( data-level="grad")? data-after="([\d, ]+)"\}\s*### .*?\{#(p-[a-z]+)\}', P.raw)
near(len(heads), 6)
near(sum(int(p) for m, p, g, a, i in heads if not g), 100)
near(sum(int(m) for m in re.findall(r'\{\.cx-seg data-min="(\d+)"', P.raw)), 75)
for m, p, g, a, i in heads:
    parts = [int(x) for x in re.findall(r"\((\d+) points\)", part(i, exam))] or [5] * 4
    near(sum(parts), int(p))
folds = re.split(r"<details", solutions)[1:]
near(len(folds), 6)
for (m, p, g, a, i), fold in zip(heads, folds):
    assert "<small>%s points</small>" % p in fold
    steps = [(int(t), [int(x) for x in re.findall(r"\((\d+)\)", line)]) for t, line in re.findall(r"\n\*(\d+) points: (.*?)\*\n", fold, re.S)]
    near(sum(t for t, _ in steps), int(p))
    for t, given in steps:
        near(sum(given), t)
grad = [h for h in heads if h[2]][0]
near(int(grad[1]), 2 * 5)                                     # it replaces two of the four short questions
near(int(grad[0]), int(heads[0][0]) / 2)
P.says(f"the same {grad[1]} points and the same {grad[0]} minutes")


# ---- problem 1
def hour(load, plants):
    cost = 0
    for cap, c in sorted(plants, key=lambda q: q[1]):
        p = min(cap, load)
        load -= p
        cost += c * p
    assert load == 0
    return cost


before, after = [(80, 25), (60, 70)], [(80, 30), (60, 70)]
near(hour(100, before) / 100, 34)
new = hour(100, after) / 100
for plants in (before, after):
    near(hour(101, plants) - hour(100, plants), 70)
    near(hour(100, plants) - hour(99, plants), 70)
P.says("80 MW at \\$25/MWh, its second plant 60 MW at \\$70/MWh, and a megawatt-hour costs \\$34 on average", f"(80 · 30 + 20 · 70) / 100 = \\${new:.0f}/MWh", "still costs \\$70", f"rises by 0.8 · 5 = \\${new - 34:.0f}")

real = 1.07 / 1.02 - 1
nominal = (1 + real) * 1.04 - 1
P.says(f"1.07 / 1.02 − 1 = {100*real:.1f}%", f"{1 + real:.3f} · 1.04 − 1 = {100*nominal:.1f}%")
value = lambda r, n=15: sum((1 + r) ** -k for k in range(1, n + 1))
assert value(nominal) < value(0.07)                           # the fixed payments lose
fixed_real = lambda inflation: sum((1 + inflation) ** k / ((1 + real) * (1 + inflation)) ** k for k in range(1, 16))
near(fixed_real(0.02), fixed_real(0.04), 1e-9)                # the payments that follow inflation do not

near((200_000 - 80_000) / (60 - 20), 3_000)
h = (200_000 - 80_000) / (80 - 20)
P.says("At 3,000 hours a year they cost the same", f"costs \\${200_000 - 80_000:,} a year more", "saves 80 − 20 = \\$60", f"120,000 / 60 = {h:,.0f} hours", f"needed for {h:,.0f} to 3,000 hours")
for hours in (h - 100, h + 100, 2_900):                       # A is cheaper only below the new breakeven
    assert (80_000 + 80 * hours < 200_000 + 20 * hours) == (hours < h)

inside = (560 - 500) * 4
P.says("between 420 and 560 GJ", f"The first {560-500} GJ", f"60 · 4 = \\${inside}", f"the other {600-560} GJ", f"between \\$0 and \\${40*4}", f"between \\${inside} and \\${100*4}", "a limit of 600 GJ", f"100 · 4 = {100*4} is more than 380")
assert inside < 380 < 400

# ---- problem 2: the model of the solution with invented loads; the cheap block is used first, and with falling prices the program cheats
def ice(extra, D=(12, 25, 30, 18, 22, 28), price=(60, 45, 80, 95, 70, 50)):
    a, b, y, I = (cp.Variable(6, nonneg=True) for _ in range(4))
    con = [a + b == 0.06 * y, a + b <= 2.4, a <= 1.5, I <= 90, I[5] >= 30] + [I[t] == 0.98 * (I[t - 1] if t else 30) + y[t] - D[t] for t in range(6)]
    pr = cp.Problem(cp.Minimize(np.array(price) @ (a + b) + extra * cp.sum(b)), con)
    pr.solve(solver=cp.HIGHS)
    assert pr.status == "optimal"
    return a.value, b.value


a, b = ice(20)
assert max(b) > 0.1 and all(a[t] > 1.5 - 1e-6 for t in range(6) if b[t] > 1e-6)
a, b = ice(-20)
assert any(b[t] > 1e-6 and a[t] < 1.5 - 1e-6 for t in range(6))
near(0.6 * 4, 2.4)
P.says("0.6 MW", "a_t + b_t \\le 2.4", "0.98\\, I_{t-1}", "2% melts", "a_t + b_t = 0.06\\, y_t", "I_t \\le 90", "I_6 \\ge 30", "$I_0 = 30$")

# ---- problem 3
c, A, rhs = (60, 50), [(2, 1), (0, 1), (2, 3)], [90, 30, 130]


def corners(rhs):
    rows = [(F(p), F(q), F(r)) for (p, q), r in zip(A, rhs)] + [(F(-1), F(0), F(0)), (F(0), F(-1), F(0))]
    out = {}
    for (p, q, r), (u, v, w) in itertools.combinations(rows, 2):
        d = p * v - q * u
        if d:
            x = ((r * v - q * w) / d, (p * w - r * u) / d)
            if all(k * x[0] + l * x[1] <= m for k, l, m in rows):
                out[x] = c[0] * x[0] + c[1] * x[1]
    return out


K = corners(rhs)
assert K == {(0, 0): 0, (45, 0): 2700, (35, 20): 3100, (20, 30): 2700, (0, 30): 1500}
P.says("$(35, 20)$ with \\$3,100 a week", "\\$0 at $(0, 0)$, \\$2,700 at $(45, 0)$, \\$3,100 at $(35, 20)$, \\$2,700 at $(20, 30)$ and \\$1,500 at $(0, 30)$")
x = cp.Variable(2, nonneg=True)
lp = cp.Problem(cp.Maximize(np.array(c) @ x), [np.array(A) @ x <= rhs])
near(lp.solve(solver=cp.HIGHS), 3100, 1e-6)
y = cp.Variable(3, nonneg=True)
dual = [np.array(A).T @ y >= np.array(c)]
near(cp.Problem(cp.Minimize(np.array(rhs) @ y), dual).solve(solver=cp.HIGHS), 3100, 1e-6)
for i, want in enumerate((20, 0, 10)):                        # the only dual solution
    for sense in (cp.Minimize, cp.Maximize):
        near(cp.Problem(sense(y[i]), dual + [np.array(rhs) @ y <= 3100]).solve(solver=cp.HIGHS), want, 1e-5)
P.says("$y_1 = 20$ and $y_3 = 10$", f"90 · 20 + 130 · 10 = {90*20 + 130*10:,}", "2y_1 + 2y_3 \\ge 60", "y_1 + y_2 + 3y_3 \\ge 50", "90y_1 + 30y_2 + 130y_3")
# the pivot: both dictionaries describe the same points
P.says("90 / 2 = 45", "130 / 2 = 65", "z &= 2{,}700 + 20x_2 - 30s_1", "x_1 &= 45 - \\tfrac12 x_2 - \\tfrac12 s_1", "s_2 &= 30 - x_2", "s_3 &= 40 - 2x_2 + s_1")
for x2, s1 in itertools.product((0, 7, 30), (0, 5, 40)):
    x1 = 45 - F(x2, 2) - F(s1, 2)
    near(2 * x1 + x2 + s1, 90)
    near(60 * x1 + 50 * x2, 2700 + 20 * x2 - 30 * s1)
    near(130 - 2 * x1 - 3 * x2, 40 - 2 * x2 + s1)
assert 60 > 50 and 45 < 65
# the range of the welding hours
best = lambda b: max(corners([b, 30, 130]).values())
for b in (70, 71, 100, 129):
    near(best(b + 1) - best(b), 20)
assert best(70) - best(69) > 20 and best(131) == best(130)
at = lambda b: max(corners([b, 30, 130]).items(), key=lambda q: q[1])[0]
assert at(70) == (20, 30) and at(130) == (65, 0) and at(91) == (F("35.75"), F("19.5"))
for b in (70, 95, 130):
    assert at(b) == (F(3 * b - 130, 4), F(130 - b, 2))
P.says("$70 \\le b \\le 130$", "$x_2 = 19.5$ and $x_1 = 35.75$", f"0.75 · 60 − 0.5 · 50 = \\${0.75*60 - 0.5*50:.0f}")
# the drawing: the corners stand where they belong
draw = re.search(r'id="fig-exam-region">(.*?)</svg>', P.raw, re.S).group(1)
dots = [(float(p), float(q)) for p, q in re.findall(r'<circle class="dt [a-z]+" cx="([\d.]+)" cy="([\d.]+)"', draw)]
(x0, y0), (x45, _) = dots[0], dots[1]
unit, up = (x45 - x0) / 45, (y0 - dots[4][1]) / 30
for (p, q), (u, v) in zip(dots, [(0, 0), (45, 0), (35, 20), (20, 30), (0, 30)]):
    near(p, x0 + unit * u, 0.11)
    near(q, y0 - up * v, 0.11)

# ---- problem 4
H = {"1‑2": (0.4, -0.2), "1‑3": (0.6, 0.2), "2‑3": (0.4, 0.8)}
for line, (p, q) in H.items():
    P.says(f"| {line} | {p} | {q} |".replace("-0.2", "−0.2"))
for n in (0, 1):                                              # what enters at bus 1 or 2 leaves at bus 3
    near(H["1‑2"][n] + H["1‑3"][n], 1 - n)
    near(H["2‑3"][n] - H["1‑2"][n], n)
    near(H["1‑3"][n] + H["2‑3"][n], 1)
x12, x13, x23 = 2, 2, 1                                       # reactances with these factors, by the law of the loop
for n, inj in enumerate([(1, 0), (0, 1)]):
    f12, f13, f23 = (H[l][n] for l in ("1‑2", "1‑3", "2‑3"))
    near(x12 * f12 + x23 * f23, x13 * f13)
flows = {l: h[0] * 250 for l, h in H.items()}
P.says(f"0.4 · 250 = {flows['1‑2']:.0f} MW", f"0.6 · 250 = {flows['1‑3']:.0f} MW", "exceeds its limit of 110 MW")
G = cp.Variable(2, nonneg=True)
balance, limit = cp.sum(G) >= 250, 0.6 * G[0] + 0.2 * G[1] <= 110
opf = cp.Problem(cp.Minimize(15 * G[0] + 35 * G[1]), [balance, limit, G <= 300])
cost = opf.solve(solver=cp.HIGHS)
near(cost, 5750, 1e-6), near(G.value[0], 150, 1e-6), near(G.value[1], 100, 1e-6)
P.says("$0.4P_1 \\le 60$, so $P_1 \\le 150$", f"150 · 15 + 100 · 35 = \\${cost:,.0f}")
lam3, mu = np.linalg.solve([[1, -0.6], [1, -0.2]], [15, 35])  # both plants run between their limits, so these two equations fix the prices
near(lam3, balance.dual_value, 1e-6), near(mu, limit.dual_value, 1e-6), near(lam3, 45), near(mu, 50)
d1, d2 = np.linalg.solve([[1, 1], [0.6, 0.2]], [1, 0])
near(15 * d1 + 35 * d2, lam3)
pay, get = 250 * lam3, 150 * 15 + 100 * 35
near(pay - get, mu * 110)
P.says("show that the price at bus 3 is \\$45/MWh", f"$\\Delta P_1 = {d1:.1f}$ and $\\Delta P_2 = {d2:.1f}$", f"1.5 · 35 − 0.5 · 15 = \\${lam3:.0f}", f"250 · 45 = \\${pay:,.0f}", f"\\${get:,.0f}. The difference, \\${pay-get:,.0f}", f"$45 - 0.6\\mu = 15$, so the multiplier of the limit is $\\mu$ = \\${mu:.0f}", f"50 · 110 = \\${mu*110:,.0f}", f"45 − 0.2 · 50 = \\${45 - 0.2*mu:.0f}")
flow = {l: h[0] * 150 + h[1] * 100 for l, h in H.items()}
near(sum(flow[l] * d for l, d in (("1‑2", 35 - 15), ("1‑3", 45 - 15), ("2‑3", 45 - 35))), pay - get)

# ---- problem 5
Q, g = np.array([[6, 4], [4, 6]]), np.array([42, 38])
f = lambda v: 0.5 * v @ Q @ v - g @ v
near(f(np.array([1.0, 2.0])), 3 + 8 + 12 - 42 - 76)           # the objective of the statement
eig = np.linalg.eigvalsh(Q)
near(eig[0], 2), near(eig[1], 10)
near((Q @ [1, 1])[0], 10), near((Q @ [1, -1])[0], 2)
free = np.linalg.solve(Q, g)
near(free[0], 5), near(free[1], 3)
v = cp.Variable(2, nonneg=True)
cap = cp.Parameter(value=6)
lim = cp.sum(v) <= cap
qp = cp.Problem(cp.Minimize(0.5 * cp.quad_form(v, Q) - g @ v), [lim])
first = qp.solve(solver=cp.CLARABEL)
near(v.value[0], 4, 1e-4), near(v.value[1], 2, 1e-4), near(lim.dual_value, 10, 1e-4), near(first, f(np.array([4, 2])), 1e-5)
cap.value = 6.5
saving = first - qp.solve(solver=cp.CLARABEL)
assert saving < 10 * 0.5 < 5.20
near(42 - 24 - 8, 10), near(38 - 16 - 12, 10)
P.says("3x^2 + 4xy + 3y^2 - 42x - 38y", "x + y \\le 6 .", "6 + 4 = 10 for the direction $(1, 1)$ and 6 − 4 = 2", "$(5, 3)$. It needs 800 kW", "$x = 4$ and $y = 2$, which means 400 and 200 kW", "42 − 24 − 8 = 10 dollars", f"10 · 0.5 = \\${10*0.5:.2f}", "50 kW more for \\$5.20", "38 − 16 − 12 = 10")

# ---- problem 6: random programs in the form of the problem; the inequality needs y >= 0 and holds for both signs of w
rng = np.random.default_rng(15)
for _ in range(200):
    A6, G6, x6 = rng.normal(size=(3, 4)), rng.normal(size=(2, 4)), rng.uniform(0, 2, 4)
    b6, h6 = A6 @ x6 - rng.uniform(0, 1, 3), G6 @ x6
    y6, w6 = rng.uniform(0, 1, 3), rng.normal(size=2)
    c6 = A6.T @ y6 + G6.T @ w6 + rng.uniform(0, 1, 4)
    assert c6 @ x6 >= b6 @ y6 + h6 @ w6 - 1e-9
near.count += 200
P.says("costs \\$540 a day", "has a value of \\$525", f"at most \\${540-525} a day more", "less than 3%")
assert 15 / 525 < 0.03
P.done()
