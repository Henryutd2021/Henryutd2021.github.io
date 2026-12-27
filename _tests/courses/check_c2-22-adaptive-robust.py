"""Numbers of session 22: each is computed here from the statement of the problem, then looked for on the page.
The operation is a linear program in the flow and the missing loads, the worst case is found by trying every case, and the plan for a
list has one copy of the operation for each case. The programs of the page (dual, products, cuts) are second methods."""
import io
import re
from contextlib import redirect_stdout
from itertools import combinations, product
from math import comb

import numpy as np
import scipy.sparse as sp
from meridia import lp, mini
from page_numbers import Page, near

P = Page("large-scale-optimization/22-adaptive-robust")
inf, price, base, rise, MISS = np.inf, np.array([11., 10]), np.array([50., 40]), np.array([40., 30]), 30
NONE, ONE, TWO, BOTH = (0, 0), (1, 0), (0, 1), (1, 1)
cases = [NONE, ONE, TWO]


def need(z): return base + rise * np.array(z)
def missing(x, d, L=10.): return max(0, d[0] - x[0] - L, d[1] - x[1] - L, d.sum() - sum(x))


def harm(x, z, L=10.):
    """cost of the cheapest operation: flow into region 1 between -L and L, missing loads"""
    return lp([0, MISS, MISS], [[1, 1, 0], [-1, 0, 1]], need(z) - x, ub=[L, inf, inf], lb=[-L, 0, 0]).cost


def plan(known, L=10., shared=False, weight=None):
    """cheapest plan for the known cases, its cost, and whether it is the only one; shared: one operation for all cases;
    weight: the average over the cases in place of the worst"""
    k = max(1, len(known)); n = 3 if shared else 3 * k; A, b = [], []
    for l, z in enumerate(known):
        for i in (0, 1):
            row = np.zeros(3 + n); row[i] = 1; o = 3 + (0 if shared else 3 * l); row[o] = 1 - 2 * i; row[o + 1 + i] = 1; A.append(row); b.append(need(z)[i])
        if weight is None: row = np.zeros(3 + n); row[2] = 1; row[o + 1:o + 3] = -MISS; A.append(row); b.append(0)
    if not known: A, b = [np.zeros(3 + n)], [0]
    if weight is not None: row = np.zeros(3 + n); row[2] = 1; [row.__setitem__(slice(4 + 3 * l, 6 + 3 * l), -MISS * w) for l, w in enumerate(weight)]; A.append(row); b.append(0)
    c = np.r_[price, 1, np.zeros(n)]; ub = np.r_[[inf] * 3, [L, inf, inf] * (n // 3)]; lb = np.r_[[0.] * 3, [-L, 0, 0] * (n // 3)]
    r = lp(c, A, b, ub, lb); B, h = np.vstack([A, -c]), np.r_[b, -r.cost - 1e-7]
    width = max(-lp(-e, B, h, ub, lb).cost - lp(e, B, h, ub, lb).cost for e in np.eye(3 + n)[:2])
    return r.x[:2], r.cost, width < 1e-4


def worst(x, L=10., of=cases): h = [harm(x, z, L) for z in of]; k = int(np.argmax(np.round(h, 6))); return of[k], h[k]


def rounds(L=10., shared=False):
    """the algorithm from an empty list: plan, lower bound, worst case, best upper bound"""
    known, up, out = [], inf, []
    while True:
        x, low, only = plan(known, L, shared); assert only
        z, h = worst(x, L); up = min(up, price @ x + h); out.append((tuple(np.round(x, 6)), low, z, up))
        if up - low < 1e-6 or z in known: return out
        known.append(z)


# the formula for the missing load against the linear program, and the vote
rng = np.random.default_rng(22)
for _ in range(300):
    x, L, z = rng.uniform(0, 110, 2), rng.uniform(0, 30), rng.uniform(0, 1, 2); near(harm(x, z, L), MISS * missing(x, need(z), L), 1e-5)
near(harm([0, 0], ONE), 3900); near(harm([0, 0], TWO), 3600); near(harm([90, 40], ONE), 0); near(harm([90, 40], TWO), 600); near(90 - need(TWO)[0], 40)
P.says("130 MW are missing, against 120 MW for region 2 high", "Region 1 then has 40 MW to spare, but only 10 MW of it can cross the tie-line, so 20 MW are missing")

# the game: three rounds, the table of the lab, the example, what moving second is worth
R = rounds(); assert [r[0] for r in R] == [(0, 0), (80, 50), (80, 60)] and [r[2] for r in R[:2]] == [ONE, TWO]
for r, low, up in zip(R, (0, 1380, 1480), (3900, 1680, 1480)): near(r[1], low, 1e-6); near(r[3], up, 1e-6)
P.says("<td>0, 0</td><td>$0</td><td>region 1 high, 130 MW missing</td><td>$3,900</td>", "<td>80, 50</td><td>$1,380</td><td>region 2 high, 10 MW missing</td><td>$1,680</td>", "<td>80, 60</td><td>$1,480</td><td>no case does harm</td><td>$1,480</td>",
       "the cheapest plan for this case, (80, 50), costs \\$1,380", "The cheapest plan for the two cases is (80, 60) for \\$1,480", "$30 \\cdot 130 = 3{,}900$ dollars", "$880 + 500 = 1{,}380$", "$1{,}380 + 300 = 1{,}680$", "costs $880 + 600 = 1{,}480$",
       "\\$0, \\$1,380, \\$1,480. Above, the best plan in its own worst case: \\$3,900, \\$1,680, \\$1,480", "The bounds are \\$1,380 and \\$1,680")
P.says(f"so a better one saves at most \\${R[1][3] - R[1][1]:,.0f}. Iteration 3 shows the true saving, \\${R[1][3] - R[2][1]:,.0f}", "nothing for $\\Gamma = 0$ and $\\Gamma = 3$")
one = {z: plan([z]) for z in cases}; near(max(v[1] for v in one.values()), 1380, 1e-6); near(plan(cases)[1] - 1380, 100, 1e-5); P.says("The difference of \\$100 is the price of building")
assert all(v[2] for v in one.values()); near(np.abs(one[TWO][0] - [40, 80]).max(), 0, 1e-6); near(one[TWO][1], 1240, 1e-6); near(1240 + worst(one[TWO][0])[1], 2440, 1e-5)      # printed by the first cell

# what the reaction is worth: without recourse one operation serves all cases
for name, S, a, b in (("None", [NONE], 940, 940), ("One of the two", cases, 1680, 1480), ("Both together", cases + [BOTH], 1680, 1680)):
    fixed, free = plan(S, shared=True), plan(S); near(fixed[1], a, 1e-5); near(free[1], b, 1e-5); P.says(f"| {name} | \\${a:,} | \\${b:,} |")
near(np.abs(plan(cases, shared=True)[0] - [80, 80]).max(), 0, 1e-5); assert plan(cases, shared=True)[2]

# many cases, mixtures of the two rises, and the figure of the three curves
near(comb(40, 5), 658008); P.says("there are 658,008 cases"); near(np.abs(need((.5, .5)) - [70, 55]).max(), 0)
grid = [(a / 20, b / 20) for a in range(21) for b in range(21 - a)]
near(max(harm([80, 60], z) for z in grid), 0, 1e-6); near(plan(grid[::7] + cases)[1], 1480, 1e-5)
for x in rng.uniform(0, 110, (40, 2)): near(max(harm(x, z) for z in grid), worst(x)[1], 1e-5)
curve = lambda x, t: harm(x, (1 - t, t)); at = lambda t, v: f"{64 + 460 * t:.1f}".rstrip("0").rstrip(".") + " " + f"{196 - v * 166 / 600:.1f}".rstrip("0").rstrip(".")
for x, ts in (((60, 60), (0, 1 / 3, 1)), ((80, 40), (0, 1 / 2, 1))):
    P.says('d="M' + "L".join(at(t, curve(x, t)) for t in ts) + '"')
    for t in np.linspace(0, 1, 61): near(curve(x, t), np.interp(t, ts, [curve(x, s) for s in ts]), 1e-5)          # straight between these points

# the adversary's program with the products w, for a valid bound and for one that is too small
def program(x, M):
    """max over pi1..pi4, w1, w2, zeta1, zeta2"""
    gain = np.r_[base - x, -10, -10, rise, 0, 0]
    A = [[1, -1, 1, 0, 0, 0, 0, 0], [-1, 1, 0, 1, 0, 0, 0, 0], [1, 0, 0, 0, -1, 0, 0, 0], [0, 1, 0, 0, 0, -1, 0, 0], [0, 0, 0, 0, -1, 0, M, 0], [0, 0, 0, 0, 0, -1, 0, M], [0, 0, 0, 0, 0, 0, -1, -1]]
    r = lp(-gain, np.array(A, float), [0, 0, 0, 0, 0, 0, -1], ub=[30, 30, inf, inf, inf, inf, 1, 1], integer=[6, 7]); return -r.cost, r.x, gain
for x, v in (((0, 0), 3900), ((80, 50), 300), ((80, 60), 0)): near(program(np.array(x, float), 30)[0], v, 1e-6)
near(program(np.array([80., 50]), 20)[0], 200, 1e-6); near(1380 + 200, 1580); P.says("the program reports \\$200 for the plan (80, 50), and \\$1,580 would be recorded")
v = np.array([0, 30, 30, 0, 0, 30, 0, 1.]); near(program(np.array([80., 50]), 30)[2] @ v, 300); near((40 - 50) * 30, -300); near(30 * 30, 900); P.says("$-300 - 300 + 900 = 300$ dollars")
for x in rng.uniform(0, 110, (40, 2)): near(program(x, 30)[0], worst(x)[1], 1e-5)

# Exercise 1: other limits of the tie-line
a, b = rounds(5), rounds(20); assert [r[0] for r in a] == [(0, 0), (85, 45), (85, 65)] and [r[0] for r in b] == [(0, 0), (70, 60)]
near(a[1][1], 1385, 1e-6); near(b[-1][1], 1370, 1e-6); near(b[-1][3], 1370, 1e-6)
first = min(L for L in np.arange(0, 30.5, .5) if len(rounds(L)) == 2); gain = plan(cases, 10)[1] - plan(cases, 11)[1]; near(plan(cases, 10, True)[1] - plan(cases, 11, True)[1], 1, 1e-5)
P.answers("p-tie", [a[1][3], a[2][1], first, gain]); P.says("$1{,}385 + 600 = 1{,}985$", "$(70, 60)$ for $770 + 600 = 1{,}370$ dollars")
for L in (0., 4, 9, 15): near(np.abs(plan(cases, L)[0] - [90 - L, 70 - L]).max(), 0, 1e-5); near(np.abs(plan(cases, L, True)[0] - [90 - L, 70 + L]).max(), 0, 1e-5)

# Exercise 2: the loss of a unit
run = np.array([10., 20, 50])
def hour(cap, out): c = cap * (1 - np.eye(4)[out][:3]); return lp(np.r_[run, 100], [[1, 1, 1, 1]], [100], ub=np.r_[c, inf]).cost
cap = np.array([60., 50, 40]); cost = [hour(cap, i) for i in range(4)]; assert int(np.argmax(cost)) == 0
def loss(cap, M):          # pi0..pi3, w1..w3, zeta1..zeta3
    A = [np.r_[-1, np.eye(3)[i], np.zeros(6)] for i in range(3)] + [np.r_[0, np.eye(3)[i], -np.eye(3)[i], 0, 0, 0] for i in range(3)] + [np.r_[np.zeros(4), -np.eye(3)[i], M[i] * np.eye(3)[i]] for i in range(3)] + [np.r_[np.zeros(7), -1, -1, -1]]
    r = lp(-np.r_[100, -cap, cap, 0, 0, 0], np.array(A), np.r_[-run, np.zeros(6), -1], ub=np.r_[100, [inf] * 6, 1, 1, 1], integer=[7, 8, 9]); return -r.cost
near(loss(cap, 100 - run), cost[0], 1e-6); assert loss(cap, [89, 80, 50]) < cost[0] - 1
size = min(s for s in np.arange(50, 100.5, .5) if hour(np.array([60, s, 40]), 1) >= hour(np.array([60, s, 40]), 0) - 1e-6)
P.answers("p-outage", [100 - run[0], cost[0], size]); near(cost[1], 2600, 1e-6); near(cost[2], 1400, 1e-6); near(100 * 100 - cap @ [90, 80, 50] + 60 * 90, 4000)
P.says("$600 + 2{,}000 = 2{,}600$, and without unit 3 $600 + 800 = 1{,}400$", "$10{,}000 - 11{,}400 + 5{,}400 = 4{,}000$", "$20x_2 + 50(100 - x_2) = 5{,}000 - 30x_2$")
for s in (60., 75, 90): near(hour(np.array([60, s, 40]), 0), 5000 - 30 * s, 1e-6); near(hour(np.array([60, s, 40]), 1), 2600, 1e-6)

# Exercise 3: three regions by trying every case, then the code of the solution with the functions of the page
c3, d3, r3 = np.array([11., 10, 12]), np.array([50., 40, 30]), np.array([40., 30, 20])
def three(S, shared=False):
    k = 1 if shared else len(S); A, b = [], []; n = 4 + 5 * k          # x, theta, then two flows and three missing loads for each case
    for l, z in enumerate(S):
        o = 4 + (0 if shared else 5 * l)
        for i in range(3):
            row = np.zeros(n); row[i] = row[o + 2 + i] = 1
            if i < 2: row[o + i] = -1
            if i > 0: row[o + i - 1] = 1
            A.append(row); b.append(d3[i] + r3[i] * z[i])
        row = np.zeros(n); row[3] = 1; row[o + 2:o + 5] = -30; A.append(row); b.append(0)
    r = lp(np.r_[c3, 1, np.zeros(5 * k)], A, b, ub=np.r_[[inf] * 4, [10, 10, inf, inf, inf] * k], lb=np.r_[[0] * 4, [-10, -10, 0, 0, 0] * k]); return r.x[:3], r.cost
low = {G: three([z for z in product((0, 1), repeat=3) if sum(z) <= G]) for G in range(4)}; still = {G: three([z for z in product((0, 1), repeat=3) if sum(z) <= G], True)[1] for G in range(4)}
for G, x, v in ((0, (40, 60, 20), 1280), (1, (80, 50, 40), 1860), (2, (80, 70, 40), 2060), (3, (80, 90, 40), 2260)):
    near(np.abs(low[G][0] - x).max(), 0, 1e-5); near(low[G][1], v, 1e-5); P.says(f"({x[0]}, {x[1]}, {x[2]}) for \\${v:,}")
P.answers("p-three", [low[G][1] for G in (1, 2, 3)]); assert [round(still[G] - low[G][1]) for G in range(4)] == [0, 400, 200, 0]; near(still[1], 2260, 1e-5)
space, out = {}, io.StringIO()
with redirect_stdout(out):
    for i in ("cell-planner", "cell-adversary", "p-three"): print("==", i); exec(re.search(r"#" + i + r"\b.*?```\s*\{\.python\}\n(.*?)\n```", P.raw, re.S).group(1), space)
got = [[float(v) for v in re.findall(r"-?\d+\.?\d*", l)] for l in out.getvalue().split("== p-three")[1].strip().splitlines()]
for G in range(4): assert got[G] == [G, *np.round(low[G][0], 1), round(low[G][1], 1)], got[G]
near(got[4][-1], 2260, 1e-5)

# Exercise 4: one operation for the whole list
s = rounds(10, True); assert [r[0] for r in s] == [(0, 0), (80, 50), (80, 80)] and [round(r[1]) for r in s] == [0, 1380, 1680] and [round(r[3]) for r in s] == [3900, 1680, 1680]
s = rounds(12, True); near(s[-1][1], 1678, 1e-5); near(s[-1][3], 1558, 1e-5); x, v, only = plan(cases, 12); assert only; near(np.abs(x - [78, 58]).max(), 0, 1e-5); P.answers("p-shared", [v]); P.says("a lower bound of \\$1,678 and an upper bound of \\$1,558")

# Exercise 5: the extreme points of the dual, and the loop with cuts from the plan (0, 0)
rows, rhs = np.vstack([[1, -1, 1, 0], [-1, 1, 0, 1], [-1, 0, 0, 0], [0, -1, 0, 0], np.eye(4)]), np.r_[0, 0, -30, -30, np.zeros(4)]; ext = set()
for S in combinations(range(8), 4):
    if abs(np.linalg.det(rows[list(S)])) > 1e-9:
        p = np.linalg.solve(rows[list(S)], rhs[list(S)])
        if (rows @ p >= rhs - 1e-9).all(): ext.add(tuple(np.round(p + 0., 9)))
assert ext == {(0, 0, 0, 0), (30, 0, 0, 30), (0, 30, 30, 0), (30, 30, 0, 0)}
A, b, x, up, log = [], [], np.zeros(2), inf, []
while True:
    r = lp([11, 10, 1], A, b) if A else None; x, v = (r.x[:2], r.cost) if r else (np.zeros(2), 0.)
    z, h = worst(x); up = min(up, price @ x + h); log.append((tuple(np.round(x, 6)), round(v), z, round(up)))
    if up - v < 1e-6: break
    d = np.r_[need(z), -10, -10]; p = max(ext, key=lambda p: np.array(p) @ (d - np.r_[x, 0, 0])); A.append([p[0], p[1], 1]); b.append(np.array(p) @ d)
assert log == [((0, 0), 0, ONE, 3900), ((0, 130), 1300, ONE, 3700), ((80, 50), 1380, TWO, 1680), ((80, 60), 1480, NONE, 1480)], log
near(np.abs(np.array(b) - [3900, 2400, 1800]).max(), 0); P.answers("p-cuts", [log[1][1], len(log)]); near(3 * len(ext) + 1, 13); P.says("4 for the game", "13 for the game with $N = 3$ and $D = 4$", "$1{,}300 + 2{,}400 = 3{,}700$")

# Questions: the average, if each rise has a probability of 5%
x, v, only = plan(cases, weight=[.9, .05, .05]); assert only; near(np.abs(x - [40, 50]).max(), 0, 1e-5); P.says(f"The plan (40, 50) then costs \\${v:,.0f} on average", f"(40, 50) can cost \\${price @ x + worst(x)[1]:,.0f}")

# Meridia. Second method: the cost of a year is a sum over its four weeks, so one program has a copy of each week for each set of regions
# that may be high in it, and one row for each of the 79 years. The adversary tries all of them.
m = mini(regions=3, weeks=4, step=6); K, per, n, X = len(m.regions), len(m.row_names), len(m.blocks[0].h), len(m.cx)
assert m.row_names[:3] == ["balance " + r for r in ("Capital", "Plains", "Coast")] and n % per == 0
sets = list(product((0, 1), repeat=K)); size = [sum(s) for s in sets]; week = ["July", "January", "April", "October"]
raised = lambda b, s: b.h * (1 + .3 * np.array([s[t % per] if t % per < K else 0 for t in range(n)]))
years = [y for y in product(range(8), repeat=4) if sum(size[i] for i in y) <= 2]; near(len(years), 79); P.says("of 79 cases listed", "for 5 cases out of 79")


def grid_plan(listed=None, chance=None):
    """the cheapest plan for the listed years, or for the average over all sets; variables: x, theta, one cost for each copy, the copies"""
    copies = [(w, i) for w in range(4) for i in range(8) if chance is not None or any(y[w] == i for y in listed)]
    k, ny = len(copies), len(m.blocks[0].q); at_ = {c: X + 1 + j for j, c in enumerate(copies)}
    T = sp.vstack([sp.csr_matrix(m.blocks[w].T) for w, _ in copies]); W = sp.block_diag([sp.csr_matrix(m.blocks[w].W) for w, _ in copies])
    pay = sp.block_diag([sp.csr_matrix(m.blocks[w].q[None]) for w, _ in copies])
    top = np.zeros((1 if chance is not None else len(listed), X + 1 + k)); top[:, X] = 1
    if chance is None:
        for r_, y in enumerate(listed): top[r_, [at_[w, i] for w, i in enumerate(y)]] = -1
    else: top[0, X + 1:] = [-chance[i] for _, i in copies]
    rows = sp.bmat([[sp.csr_matrix(T), sp.csr_matrix((n * k, 1 + k)), W], [sp.csr_matrix((k, X)), sp.hstack([sp.csr_matrix((k, 1)), sp.eye(k)]), -pay],
                    [sp.csr_matrix(top[:, :X]), sp.csr_matrix(top[:, X:]), None]])
    r = lp(np.r_[m.cx, 1, np.zeros(k + k * ny)], rows, np.r_[np.concatenate([raised(m.blocks[w], sets[i]) for w, i in copies]), np.zeros(k + len(top))])
    assert (r.x[:X] < m.ux - 1e-3).all()          # no limit on building is active, so the planner of the page may leave them out
    return r.x[:X], r.cost


def weeks_of(x): return [[lp(b.q, b.W, raised(b, s) - b.T @ x).cost for s in sets] for b in m.blocks]
def year_cost(x, C, y): return m.cx @ x + sum(C[w][i] for w, i in enumerate(y))


listed, best, log = [(0, 0, 0, 0)], inf, []
while True:
    x, low_ = grid_plan(listed); C = weeks_of(x); y = max(years, key=lambda y: year_cost(x, C, y)); best = min(best, year_cost(x, C, y))
    if best - low_ < 1e-4 * best: break
    listed.append(y); hits = [f"{m.regions[j]} in {week[w]}" for w, i in enumerate(y) for j in range(K) if sets[i][j]]; log.append((low_, best))
    P.says(f"{low_:,.0f} to {best:,.0f} M$, worst case: {' and '.join(hits)}")
every = grid_plan(years); near(every[1], best, 1e-3 * best); near(len(listed), 5); P.says(f"{best:,.0f} M$: the bounds meet, with {len(listed)} of 79 cases listed")
fixed, cost_ = grid_plan([(7, 7, 7, 7)]); tens = lambda v: f"about \\${round(v, -1):,.0f} million"; P.says(f"{cost_:,.0f} M$ without recourse", tens(best - log[0][0]) + " a year more", tens(cost_ - log[0][0]) + " more")

# the three plans outside the set: every rise with a probability of 1/6; the average is a sum over the weeks, the worst year a sum of maxima
chance = [(1 / 6) ** k * (5 / 6) ** (K - k) for k in size]; more = 1 - sum(comb(12, k) * (1 / 6) ** k * (5 / 6) ** (12 - k) for k in range(3)); P.says(f"so {more:.0%} of all years have more than two")
mean, top = {}, {}
for name, x in (("Robust", x), ("Without recourse", fixed), ("Stochastic", grid_plan(chance=chance)[0])):
    C = weeks_of(x); mean[name] = m.cx @ x + sum(p * c for w in C for p, c in zip(chance, w)); best_of = [m.cx @ x] + [-inf] * 12
    for w in C: best_of = [max(best_of[r - k] + max(c for c, z in zip(w, size) if z == k) for k in range(min(r, K) + 1)) for r in range(13)]
    top[name] = best_of; P.says(f"{mean[name]:,.0f} M$ on average, {best_of[2]:,.0f} with two rises, {best_of[3]:,.0f} with three: {name}")
assert min(mean, key=mean.get) == "Stochastic" and min(top, key=lambda n: top[n][2]) == "Robust" and min(top, key=lambda n: top[n][3]) == "Without recourse"
P.says(f"cheapest on average, by \\${mean['Robust'] - mean['Stochastic']:,.0f} million", "costs it " + tens(top["Robust"][3] - top["Robust"][2]) + " more")
P.done()
