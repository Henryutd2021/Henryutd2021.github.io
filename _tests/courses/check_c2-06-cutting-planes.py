"""Numbers of session 6 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The cable, the parabola and the solar plant: a cutting-plane loop of its own, in which the model is minimized by a linear program (the lab crosses the cuts in
pairs), and the least value from a search that knows the function. The operation of the solar plant is solved as a linear program with all optimal dual
solutions. Meridia: the programs of the page are run as they stand there; every printed slope is compared with difference quotients on both sides, and the least
cost with one linear program for all twelve weeks."""
import contextlib
import io
import itertools
import re
from fractions import Fraction

import cvxpy as cp
import numpy as np
from page_numbers import Page, near
from scipy.optimize import linprog, minimize_scalar

import meridia

P = Page("large-scale-optimization/06-cutting-planes")
P.text = re.sub(r"\$\{([^$]*)\}\$", r"$\1$", P.text)          # braces around a whole formula keep it on one line
INF = float("inf")
money = lambda v: f"{v:,.0f}"
two = lambda v: f"{v:.2f}".replace("-", "−")


def lowest(cuts, lo, hi):
    """lowest point of the model, by a linear program in (t, theta), and how far it could move without rising"""
    r = linprog([0, 1], A_ub=[[a, -1] for a, _ in cuts], b_ub=[-b for _, b in cuts], bounds=[(lo, hi), (None, None)], method="highs")
    others = [linprog([s, 0], A_ub=[[a, -1] for a, _ in cuts] + [[0, 1]], b_ub=[-b for _, b in cuts] + [r.fun + 1e-9], bounds=[(lo, hi), (None, None)], method="highs").x[0] for s in (1, -1)]
    return r.x[0], r.fun, others[1] - others[0]


def kelley(f, slope, lo, hi, tol, first=None):
    """rows (t, value, slope, lower bound, best value, next)"""
    log, cuts, best, todo = [], [], INF, list(first or [lo])
    t = todo.pop(0)
    while True:
        v, g = f(t), slope(t)
        best = min(best, v)
        cuts.append((g, v - g * t))
        nxt, low, width = lowest(cuts, lo, hi)
        log.append((t, v, g, low, best, nxt))
        if best - low <= tol:
            return log, cuts
        assert todo or width < 1e-4                            # the next query does not depend on the solver
        t = todo.pop(0) if todo else nxt


# ------------------------------------------------------------------------------------- the cable: vote, Example 6.2, lab, ledger, flawed answer
cable, bend = lambda t: 3 * t + 48 / t, lambda t: 3 - 48 / t ** 2
log, cuts = kelley(cable, bend, 1, 12, 0.01, [1, 12])
assert kelley(cable, bend, 1, 12, 0.01)[0] == log             # started at 1, the method asks at 12 by itself
t, v, g, low, best, _ = (list(c) for c in zip(*log))
near(minimize_scalar(cable, bounds=(1, 12), method="bounded", options={"xatol": 1e-9}).fun, 24, 1e-9), near(cable(4), 24)
assert len(log) == 9 and all(a <= 24 <= b for a, b in zip(low, best))
P.says("At $t = 1$ the program returns 51 with slope $-45$. At $t = 12$ it returns 40 with slope $\\tfrac83$", "how far 40 can be from the least cost between 1 and 12")
near(v[0], 51), near(g[0], -45), near(v[1], 40), near(g[1], 8 / 3)
P.says("the cost is at least $96 - 45t$ and at least $8 + \\tfrac83 t$", f"at $t = {t[2]:.2f}$, and there it is {low[1]:.2f}. The least cost therefore lies between {low[1]:.2f} and 40")
assert [round(b, 6) for _, b in cuts[:4]] == [96, 8, 52, 30]
for i in range(9):
    P.says("<tr><td>" + "</td><td>".join([str(i + 1)] + [two(c[i]) for c in (t, v, g, low, best)]) + "</td></tr>")
P.says(f"The oracle returns {v[2]:.2f} there, with slope ${g[2]:.2f}$")
assert t[3] > t[2] and v[3] < best[2]                         # the question of the discussion has the answer: to the right, and better
P.says(f"The cuts $96 - 45t$ and $8 + {g[1]:.2f}t$ cross at $t = {t[2]:.2f}$, at a height of {low[1]:.2f}. This is the first useful lower bound. The best value is 40")
P.says(f"At $t = {t[2]:.2f}$ the oracle returns {v[2]:.2f}, far above the model. The new cut $52 - {-g[2]:.2f}t$ crosses $8 + {g[1]:.2f}t$ at $t = {t[3]:.2f}$. The lower bound is {low[2]:.2f}")
P.says(f"At $t = {t[3]:.2f}$ it returns {v[3]:.2f} with slope ${g[3]:.2f}$. The cut $30 - {-g[3]:.2f}t$ moves the lowest point to $t = {t[4]:.2f}$ and the lower bound to {low[3]:.2f}")
P.says(f"At $t = {t[4]:.2f}$ it returns {v[4]:.2f}, no better than {v[3]:.2f}. The best value stays the same, but the lower bound rises to {low[4]:.2f}")
P.says(f"queries {t[5]:.2f}, {t[6]:.2f}, {t[7]:.2f} and {t[8]:.2f}. After nine queries the least cost lies between {low[8]:.3f} and {best[8]:.3f}", "Nine queries to a hidden cost")
P.says("costs $3t$ a year for the metal and $48/t$ for its losses", "The sum is least at $t = 4$, where it is 24")
P.says(f"a lower bound: {', '.join(f'{x:.2f}' for x in low[1:5])}. The best value returned is an upper bound: {best[8]:.3f} after nine queries")
P.says(f"The two cuts cross at $t = {t[2]:.2f}$, where the model has the value {low[1]:.2f}", f"at least {low[1]:.2f} and at most 40", f"The model is lowest at $t = {t[2]:.2f}$, so the minimum of $f$ is near $t = {t[2]:.2f}$",
       f"At $t = {t[2]:.2f}$ the function has the value {v[2]:.2f}, and its minimum is 24 at $t = 4$")
P.says(f"As long as the model claims {low[1]:.2f} at {t[2]:.2f}, nobody can exclude a cost of {low[1]:.2f}. The answer {v[2]:.2f} removes this claim")
gap6, model6 = best[5] - low[5], lambda x: max(a * x + b for a, b in cuts[:6])
left = [x for x in np.arange(1, 12, 1e-4) if model6(x) <= best[5]]
P.says(f"After six queries the gap is {gap6:.2f}, a quarter of a percent of the cost", f"anywhere between {left[0]:.2f} and {left[-1]:.2f}")
near(100 * gap6 / 24, 0.25, 0.02)

# ------------------------------------------------------------------------------------- Example 6.1 and its figure: the least cost of a load as a linear program
def supply(d):
    r = linprog([20, 50], A_eq=[[1, 1]], b_eq=[d], bounds=[(0, 60), (0, 80)], method="highs")
    return r.fun if r.status == 0 else INF


C = {d: supply(d) for d in range(0, 141)}
fits = lambda s, at: all(C[d] >= C[at] + s * (d - at) - 1e-6 for d in C)
assert [s for s in range(0, 100) if fits(s, 30)] == [20] and [s for s in range(0, 100) if fits(s, 100)] == [50] and [s for s in range(0, 100) if fits(s, 60)] == list(range(20, 51))
assert [s for s in range(0, 100) if fits(s, 140)] == list(range(50, 100)) and fits(1e6, 140) and supply(140.1) == INF
near(C[60], 1200), near(C[140], 5200)
P.says("Plant A produces up to 60 MW at $20/MWh, and plant B up to 80 MW at $50/MWh", "$\\partial C(d) = \\{20\\}$", "$\\partial C(d) = \\{50\\}$", "$\\partial C(60) = [20, 50]$", "$\\partial C(140) = [50, \\infty)$",
       f"The price 35 gives the cut ${money(C[60])} + 35(d - 60)$. At 100 MW it gives ${money(C[60] + 35 * 40)}, while the true cost is ${money(C[100])}")
sx, sy = lambda d: 70 + 480 * d / 140, lambda c: 250 - (250 - 19.9) * c / 5200
fig = re.search(r'id="fig-step">(.*?)</svg>', P.raw, re.S).group(1)
paths = [[float(n) for n in re.findall(r"[\d.]+", d)] for d in re.findall(r'<path class="[^"]*(?:cx dash|ink)" d="([^"]+)"', fig)]
line = lambda s, a, b: [sx(a), sy(1200 + s * (a - 60)), sx(b), sy(1200 + s * (b - 60))]
for got, want in zip(paths, [line(20, 60, 140), line(35, 60 - 1200 / 35, 140), line(50, 36, 60), [sx(0), sy(0), sx(60), sy(1200), sx(140), sy(5200)]]):
    assert np.allclose(got, want, atol=0.11), (got, want)
assert len(paths) == 4
P.says("slopes {:.0f}, {:.0f}, {:.0f}</text>".format(*sorted((p[1] - p[3]) / (p[2] - p[0]) * 480 / 140 * 5200 / 230.1 for p in paths[:3])))          # the label of the three dashed lines, from the lines as drawn

# ------------------------------------------------------------------------------------- the solar plant: vote and Example 6.3
HOURS, SHARE = (100, 120), (0.8, 0.2)
W = np.array([[1, 1, 1, 0, 0, 0], [0, 0, 0, 1, 1, 1], [-1, 0, 0, 0, 0, 0], [0, -1, 0, 0, 0, 0], [0, 0, -1, 0, 0, 0], [0, 0, 0, -1, 0, 0], [0, 0, 0, 0, -1, 0], [0, 0, 0, 0, 0, -1.0]])   # solar, A, B at noon; in the evening
T, h, q = np.array([0, 0, SHARE[0], 0, 0, SHARE[1], 0, 0]), np.array([100, 120, 0, -60, -80, 0, -60, -80.0]), np.array([0, 20, 50, 0, 20, 50.0])


def dual(x, weight=None, top=None):
    """largest value of the dual at plan x; with weight: the smallest weight'pi over all optimal dual solutions (minus infinity if there is none)"""
    if weight is None:
        r = linprog(-(h - T * x), A_ub=W.T, b_ub=q, method="highs")
        return -r.fun
    r = linprog(weight, A_ub=np.vstack([W.T, -(h - T * x)]), b_ub=np.r_[q, -(top - 1e-7)], method="highs")
    return -INF if r.status == 3 else r.fun


def Q(x):
    r = linprog(q, A_ub=-W, b_ub=-(h - T * x), method="highs")
    near(r.fun, dual(x), 1e-6)                               # strong duality
    return r.fun


def slopes(x):
    """smallest and largest slope of Q at x over all optimal dual solutions"""
    top = Q(x)
    return dual(x, -T, top), -dual(x, T, top)


ends = {x: slopes(x) for x in (0, 50, 80, 100, 200)}
prices = {x: (dual(x, np.eye(8)[0], Q(x)), -dual(x, -np.eye(8)[0], Q(x))) for x in (50, 80, 200)}
near(ends[80][0], -26, 1e-4), near(ends[80][1], -26, 1e-4)
assert P.raw.count('#v-more data-answer="C"') == 1 and 0.8 * 20 + 0.2 * 50 == 26 and (20 + 50, (20 + 50) / 2) == (70, 35)
P.says("A solar plant has 80 MW. The last megawatt of load is served at $20/MWh at noon and at $50/MWh in the evening. One more megawatt of solar gives 0.8 MWh at noon and 0.2 MWh in the evening",
       "By $70, the sum of both prices", "By $35, the average of both prices", "By $26, the prices weighted by the output", "At noon 0.8 MWh replace energy at $20, and in the evening 0.2 MWh replace energy at $50, which gives $16 + 10 = 26$")
total = lambda x: 30 * x + Q(x)
grid = {x: total(x) for x in range(0, 201)}
assert min(grid, key=grid.get) == 50 and sum(c < grid[50] + 1e-6 for c in grid.values()) == 1
slog, scuts = kelley(total, lambda x: 30 + ends[round(float(x), 4)][1], 0, 200, 1e-4, [0, 200])
assert [round(r[0], 4) for r in slog] == [0, 200, 80, 50] and [round(r[1], 3) for r in slog] == [7400, 8200, 6520, 6400] and [round(r[2], 3) for r in slog] == [-20, 20, 4, 4] and [round(r[3], 3) for r in slog] == [3400, 5800, 6400, 6400]
assert ends[0][0] == -INF                                                                              # at the border of the plans larger multipliers are optimal too; the prices give the strongest cut
near(ends[0][1], -50, 1e-3), near(ends[200][0], ends[200][1], 1e-3), near(30 + ends[50][0], -20, 1e-3), near(30 + ends[50][1], 4, 1e-3), near(prices[50][0], 20, 1e-3), near(prices[50][1], 50, 1e-3)
near(prices[80][0], 20, 1e-3), near(prices[80][1], 20, 1e-3), near(prices[200][0], 0, 1e-3), near(prices[200][1], 0, 1e-3)
P.says("A solar plant of $x$ megawatts, at most 200, costs $30 per megawatt for two hours: a noon hour with 100 MW of load and an evening hour with 120 MW. It produces up to $0.8x$ at noon and $0.2x$ in the evening",
       "$-(0.8\\lambda_1 + 0.2\\lambda_2)$", f"The total cost is {money(grid[0])} with slope $30 - 50 = -20$. The cut $7,400 - 20x$ is lowest at 200",
       f"The prices are 0 and 50. The total cost is {money(grid[200])} with slope 20. The cuts cross at 80, and the lower bound is {money(slog[1][3])}",
       f"The prices are 20 and 50. The total cost is {money(grid[80])} with slope 4. The cut $6,200 + 4x$ crosses $7,400 - 20x$ at 50, and the lower bound is {money(slog[2][3])}", f"The total cost is {money(grid[50])}. The bounds are equal after four queries, and 50 MW is optimal")
assert [round(b) for _, b in scuts[:3]] == [7400, 4200, 6200]
P.says("At 50 MW, solar leaves 60 MW of the noon load, which is exactly plant A's limit. The noon price can be any number from 20 to 50, and the slope of the total cost any number from $-20$ to 4")
near(100 - 0.8 * 50, 60)
at50, G2, b2 = set(), np.vstack([W.T, -np.eye(8)]), np.r_[q, np.zeros(8)]                               # the extreme points of the dual set that are optimal at 50 MW, by enumeration
for S in itertools.combinations(range(14), 8):
    M = G2[list(S)]
    if abs(np.linalg.det(M)) > 1e-9:
        v0 = np.linalg.solve(M, b2[list(S)])
        if np.all(G2 @ v0 <= b2 + 1e-9) and (h - 50 * T) @ v0 > Q(50) - 1e-6:
            at50.add(round(float(30 - T @ v0), 6))
assert at50 == {-20, 4}
P.says("At 50 MW in [Example 6.3](#ex-solar){.cx-ref} that is one of the two ends, $-20$ or 4")

# ------------------------------------------------------------------------------------- the exercises by hand
F = lambda t: max(18 - 3 * t, 10 + t, 3 * t - 2)
side = lambda t, e: (F(t + e) - F(t)) / e
sub = {t: (side(t, -1e-6), side(t, 1e-6)) for t in (2, 4, 6)}
P.answers("p-kinks", [sub[2][0], sub[6][1], min(12 + 1 * (t - 2) for t in np.linspace(0, 10, 101))])
near(sub[2][1], 1, 1e-5), near(sub[4][0], 1, 1e-5), near(sub[4][1], 1, 1e-5), near(sub[6][0], 1, 1e-5), near(min(F(t) for t in np.linspace(0, 10, 1001)), F(2)), near(F(2), 12), near(F(6), 16)
P.says("$F(t) = \\max\\{{18 - 3t},\\ {10 + t},\\ {3t - 2}\\}$", "$\\partial F(2) = [-3, 1]$", "$\\partial F(4) = \\{1\\}$", "$\\partial F(6) = [1, 3]$", "$F(t) \\ge F(2) = 12$", "and returns the slope 1", "the bound is 10")
par, pslope = lambda t: t ** 2 / 2 - 6 * t + 40, lambda t: t - 6
plog, pcuts = kelley(par, pslope, 0, 16, 1e-7)
assert [round(r[0], 6) for r in plog] == [0, 16, 8, 4, 6] and [round(r[1], 6) for r in plog] == [40, 72, 24, 24, 22] and [round(r[2], 6) for r in plog] == [-6, 10, 2, -2, 0] and [round(r[3], 6) for r in plog] == [-56, -8, 16, 20, 22]
assert [round(b, 6) for _, b in pcuts[:4]] == [40, -88, 8, 32] and [k + 1 for k in range(1, 5) if plog[k][4] >= plog[k - 1][4]] == [2, 4]
P.answers("p-rounds", [plog[3][0], plog[3][3], min(par(t) for t in np.linspace(0, 16, 1601))])
P.says("$f(t) = \\tfrac12 t^2 - 6t + 40$ on $0 \\le t \\le 16$", "The cut $40 - 6t$ is lowest at $t = 16$, with $-56$", "The cut $-88 + 10t$ crosses the first at $t = 8$, at $-8$. The best value stays at 40", "The cut $8 + 2t$ crosses $40 - 6t$ at $t = 4$, at 16",
       "The cut $32 - 2t$ crosses $8 + 2t$ at $t = 6$, at 20. The best value stays at 24", "value 22, slope 0", "does not improve in queries 2 and 4")
mean = lambda a, b: 2 * a * b / (a + b)                                                                 # two cuts of the cable cross at the harmonic mean of their points, so 1/t is halved like an interval
for k in range(2, 9):
    side_l, side_r = max(x for x in t[:k] if x < 4), min(x for x in t[:k] if x > 4)
    near(t[k], mean(side_l, side_r), 1e-6)
share = Fraction(Fraction(1, 4) - Fraction(1, 12), 1 - Fraction(1, 12))                                 # where 1/4 lies between 1/12 and 1: halving never gets there exactly
assert share == Fraction(2, 11) and share.denominator % 2 == 1
P.says("with the cable the bounds approach each other but never meet exactly")
assert [k + 1 for k in range(1, 9) if v[k] >= best[k - 1]] == [5, 7, 8]
P.says("three of the nine bring no better value")
wrong = lambda x: grid[0] + (30 - ends[0][1]) * x
P.answers("p-sign", [wrong(100), grid[100]])
P.says("The function returns $30 + 50 = 80$ at $x = 0$ instead of $30 - 50 = -20$", "The cut $7,400 + 80x$ is lowest at $x = 0$", f"at least $7,400 + 8,000 = {money(wrong(100))}$ dollars. The plan costs $3,000 + 3,600 = {money(grid[100])}$", "Both bounds are $7,400")
near(Q(100), 3600, 1e-6)

# the bound on the number of queries: points of [1, 12] that are more than eps / (2 G) apart
G, eps = 45, 0.1
gaps = round(11 * 2 * G / eps)
P.answers("p-stops", [gaps + 1])
assert max(abs(bend(x)) for x in np.linspace(1, 12, 1101)) == G and gaps == 9900                      # 9,900 gaps longer than 1/900 do not fit into 11, so at most 9,900 points
need = len(kelley(cable, bend, 1, 12, eps, [1, 12])[0])
P.says("with $\\varepsilon = 0.1$ and $G = 45$ on $[1, 12]$", "the distance is $0.1/90$, and $11 \\cdot 90 / 0.1 = 9,900$", "at most 9,900 points", "9,901 are allowed", "The method needs six")
assert need == 6


# ------------------------------------------------------------------------------------- Meridia: the programs of the page
cells = re.findall(r"::: \{\.cx-py[^\n]*\n```\{\.python\}\n(.*?)```\n\n```\{\.cx-out\}\n(.*?)```", P.raw, re.S)
names = {}
for cell, shown in cells:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(cell, "cell", "exec"), names)
    said = re.sub(r"\[chart: .*\n", "", out.getvalue())                                                # what chart prints where no picture can be drawn
    assert said.rstrip() == shown.rstrip(), (said, shown)
assert len(cells) == 3
m, year, wlog, j = names["m"], names["year"], names["log"], names["j"]
start = np.array([12, 0, 0, 1, 0, 0, 8, 1, 18, 1, 0.0])
P.says("12, 0, 0, 1, 0, 0, 8, 1, 18, 1, 0.", "Sixty solved weeks", "Five queries, each with twelve weeks")
assert (len(m.regions), len(m.blocks), 5 * len(m.blocks)) == (3, 12, 60) and m.x_names[j] == "wind Plains"

c1, A, rhs, ub = meridia.whole(m)                                                                       # one linear program for all weeks, with the plan fixed except for the wind in the Plains
fixed = [i for i in range(len(start)) if i != j]
z = cp.Variable(len(c1), nonneg=True)
has = np.isfinite(ub)
rows = [A @ z >= rhs, z[has] <= ub[has], z[fixed] == start[fixed]]
p = cp.Problem(cp.Minimize(c1 @ z), rows)
p.solve(solver=cp.HIGHS)
assert wlog[-1, 3] <= p.value + 1e-3 and wlog[-1, 4] >= p.value - 1e-3 and wlog[-1, 4] - wlog[-1, 3] <= 1
for k in (1, 3, 5):                                                                                     # the yearly cost of single plans from the same program
    q1 = cp.Problem(cp.Minimize(c1 @ z), rows + [z[j] == wlog[k, 0]])
    q1.solve(solver=cp.HIGHS)
    near(q1.value, wlog[k, 1], 0.02)
for w, cost, slope, *_ in wlog:                                                                         # each slope is the only one at its trial point, so the whole log is free of the solver's choice
    e = 1e-5
    if w > 0:
        near((cost - year(w - e)[0]) / e, slope, 0.02)
    near((year(w + e)[0] - cost) / e, slope, 0.02)
    assert abs(slope) > 0.5
assert np.all(np.diff(wlog[:, 3]) >= -1e-6)

kinks = names["kinks"][names["kinks"] < 30]                                                             # the largest distance is at a kink of the model: other points have none larger
fine = np.sort(np.r_[np.linspace(0, 30, 601), kinks - 1e-4, kinks + 1e-4])
true, five = np.array([year(w)[0] for w in fine]), wlog[:5]
model = np.max([v0 + s0 * (fine - w0) for w0, v0, s0, *_ in five], axis=0)
assert np.all(model <= true + 1e-6)
share, exact = 100 * (true - model) / true, 100 * names["gap"] / names["true"]
assert exact.max() >= share.max() and exact.max() - share.max() < 0.01 and names["gap"].max() >= (true - model).max()
pairs = [((v0 - s0 * w0) - (v1 - s1 * w1)) / (s1 - s0) for (w0, v0, s0, *_), (w1, v1, s1, *_) in itertools.combinations(five, 2)]
assert min(abs(names["grid"][exact.argmax()] - w) for w in pairs) < 1e-6 and exact.argmax() == names["gap"].argmax()
P.says(f"The model is at most {np.ceil(10 * exact.max()) / 10:.1f}% below the cost")   # a bound is rounded up

# the last exercise: slopes in all capacities, and one full gigawatt of gas
code = re.search(r"### \[Exercise 6\.4\].*?::: cx-sol\n```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(compile(code, "exercise", "exec"), names)
s, cost5, evaluate = names["slopes"], names["cost"], names["evaluate"]
one = names["x"]                                                                                        # the plan with one more gigawatt of gas in the Capital
P.answers("p-slopes", [-s.min(), evaluate(one)[0] - cost5])
order = np.argsort(s)
assert m.x_names[order[0]] == "wind Plains" and sorted(m.x_names[i] for i in order[1:4]) == sorted(f"gas {r}" for r in m.regions) and s[order[4]] > -90
assert all(f"{s[i]:.1f}" == "-100.0" for i in order[1:4])
P.says(f"with a slope of ${s.min():.1f}$ million dollars per gigawatt", "Gas in each of the three regions follows with $-100.0$", f"The cost rises by {evaluate(one)[0] - cost5:.1f} million dollars, although the slope is $-100.0$")
base = one.copy()
base[0] -= 1
for i in order[:4]:                                                                                     # these slopes are derivatives, not one choice among many
    d = np.eye(len(s))[i] * 1e-5
    near((evaluate(base + d)[0] - cost5) / 1e-5, s[i], 0.02)
    if base[i] > 1e-4:
        near((cost5 - evaluate(base - d)[0]) / 1e-5, s[i], 0.02)
short = sum(np.maximum(0, meridia.lp(b.q, b.W, b.h - b.T @ base).x[[k for k, u in enumerate(b.q) if u > 0.9 * b.q.max()]]).sum() for b in m.blocks)
assert short > 0                                                                                        # some load is not served with this plan
P.says("in some hours load is not served")
P.done()
