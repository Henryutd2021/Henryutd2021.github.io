"""Numbers of the first session: every one is computed here from the statement of the problem, by a solver and by a second method, then looked for on the page."""
import itertools
import json
import os
import re
import subprocess

import numpy as np
import scipy.sparse as sp
from meridia import lp, mini, whole
from page_numbers import SITE, Page, near
from scipy.linalg import block_diag
from scipy.sparse.csgraph import connected_components

P = Page("large-scale-optimization/01-draw-the-matrix")


def parts(M, rows=None, cols=None):
    """independent parts of M without the rows and columns that are taken out: a list of (rows, columns)"""
    M = sp.csr_matrix(M)
    M.eliminate_zeros()
    keep_r = np.ones(M.shape[0], bool) if rows is None else ~np.isin(np.arange(M.shape[0]), rows)
    keep_c = np.ones(M.shape[1], bool) if cols is None else ~np.isin(np.arange(M.shape[1]), cols)
    M = M[keep_r][:, keep_c]
    lab = connected_components(sp.bmat([[None, M], [M.T, None]]), directed=False)[1]
    r, c = lab[:M.shape[0]], lab[M.shape[0]:]
    return [((r == k).sum(), (c == k).sum()) for k in np.unique(r[np.diff(M.indptr) > 0])]


# ---------------------------------------------------------------- the vote: work grows with the square of the number of variables
a_blocks, a_whole, b_whole = 10_000 * 100**2, (10_000 * 100) ** 2, 100_000**2
assert (a_blocks, a_whole, b_whole) == (10**8, 10**12, 10**10)
P.says("B takes about 100 times the work of A. Program A", "10{,}000 \\cdot 100^2 = 10^8", "(10^5)^2 = 10^{10}", "(10^6)^2 = 10^{12}")
near(b_whole / a_blocks, 100)
near(a_whole / b_whole, 100)                                    # the first option, if A goes in one piece
P.says(f"The blocks save a factor of {a_whole // a_blocks:,}")
for p in np.linspace(0.5, 4, 36):                              # 10^(4 + 2p) against 10^(5p)
    assert (5 * p > 4 + 2 * p) == (p > 4 / 3)
    near(np.log10(10_000 * 100**p), 4 + 2 * p, 1e-9)
    near(np.log10(100_000**p), 5 * p, 1e-9)
P.says("$10^{4 + 2p}$", "$10^{5p}$", "for every $p$ above $4/3$")

# ---------------------------------------------------------------- how the course works: the same shares as in the syllabus
syllabus = open(os.path.join(SITE, "learn", "courses", "large-scale-optimization", "syllabus.qmd"), encoding="utf8").read()
share = {k: int(v) for k, v in re.findall(r'<th scope="row">([^<]+)</th><td class="n" data-label="Share">(\d+)%', syllabus)}
assert sum(share.values()) == 100
P.says(f"Problem sets, {share['Problem sets']}%", f"Midterm, {share['Midterm']}%, and oral exam, {share['Individual oral exam']}%",
       f"[Paper discussion](discussions.html), {share['Paper discussions']}%", f"Project, {share['Project']}%", "the first due in session 6")
assert "Problem set 1<small>Session 6" in re.sub(r"</?a\b[^>]*>", "", syllabus)                          # with or without a link to the set

# ---------------------------------------------------------------- round 1: two regions, two periods, one new plant, a line and a cap
cols = ["K"] + [v + t for t in "dn" for v in ("coalA", "gasA", "coalB", "gasB", "flow")]
rows = {}
for t in "dn":
    rows["balA" + t] = ["coalA" + t, "gasA" + t, "flow" + t]
    rows["balB" + t] = ["coalB" + t, "gasB" + t, "flow" + t]
    rows["new" + t] = ["gasA" + t, "K"]
    rows["line" + t] = ["flow" + t]
rows["cap"] = [v + t for t in "dn" for v in ("coalA", "gasA", "coalB", "gasB")]
M1 = np.array([[c in r for c in cols] for r in rows.values()], float)
assert M1.shape == (9, 11) and M1.sum() == 26
P.says("a grid of 9 rows and 11 columns", "The same 26 entries in two orders")
R1, C1 = list(rows), cols
out = lambda names, of: [of.index(n) for n in names]
assert len(parts(M1)) == 1
assert sorted(parts(M1, out(["cap"], R1), out(["K"], C1))) == [(4, 5), (4, 5)]                      # day and night
# with the flows out, the two regions share no column any more (a region has two periods, tied by K in region A only)
left = [r for r in R1 if r != "cap"]
use = lambda reg: {c for r in left if (reg in r or (reg == "A" and "new" in r)) for c in rows[r] if not c.startswith("flow")}
assert not use("A") & use("B")
for keep in ("flowd", "flown"):                                                                       # one flow back in place ties them
    assert any(keep in rows[r] for r in left if "balA" in r) and any(keep in rows[r] for r in left if "balB" in r)
fig = P.raw[P.raw.index('id="fig-two-orders"'):P.raw.index("</figure>", P.raw.index('id="fig-two-orders"'))]
P.fig = fig
# the drawing by region, cell by cell: A, B, the line and the cap from top to bottom, the flows first and then the columns of A and of B
svg = fig[fig.index('viewBox="320 0'):]
marks = {(round((int(y) - 62) / 21), round((int(x) - 400) / 21)) for x, y in re.findall(r"M(\d+) (\d+)h13", svg)}
regR = [r + t for r in ("balA", "new") for t in "dn"] + ["balB" + t for t in "dn"] + ["line" + t for t in "dn"] + ["cap"]
regC = [["flowd", "flown"], {"K", "coalAd", "gasAd", "coalAn", "gasAn"}, {"coalBd", "gasBd", "coalBn", "gasBn"}]
assert len(marks) == 26 and set(regR) == set(R1)
for i, r in enumerate(regR):                                                                          # as many marks per row and block of columns as the model has
    got = [sum((i, j) in marks for j in range(a, b)) for a, b in ((0, 2), (2, 7), (7, 11))]
    assert got == [len(set(rows[r]) & set(c)) for c in regC], r
box = {(k, int(x), int(y), int(w), int(h)) for k, x, y, w, h in re.findall(r'class="fl (\w+)" x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"', svg)}
assert {("s1", 438, 58, 105, 4 * 21), ("s3", 543, 58 + 4 * 21, 84, 2 * 21), ("cx", 438, 58 + 6 * 21, 189, 3 * 21)} <= box
P.says("the two flows, the two limits of the line and the cap belong to none")

# ---------------------------------------------------------------- round 2: the size of the Meridia matrix
R, G, L = 5, 3, 7
size = lambda n: (n * (R + R * G + 2 * L), R * G + L + n * (R * G + R + 2 * L))
n4, n12 = 4 * 168 // 3, 12 * 168 * 10
assert (n4, n12) == (224, 20_160)
P.answers("p-size", [R + R * G + 2 * L, R * G + L, size(n4)[0], size(n12)[0]])
P.says("5 + 15 + 14 = 34$ rows and $15 + 5 + 14 = 34$ columns", "the $15 + 7 = 22$ capacities", f"$4 \\cdot 56 = {n4}$ periods",
       f"the matrix has {size(n4)[0]:,} rows and $22 + {size(n4)[0]:,} = {size(n4)[1]:,}$ columns",
       f"$12 \\cdot 168 \\cdot 10 = {n12:,}$ periods, which gives {size(n12)[0]:,} rows", f"There are {n12 // n4} times as many blocks, but still 22 shared columns",
       "$N(R + RG + 2L)$ rows and $RG + L + N(RG + R + 2L)$ columns")
near(n12 / n4, 90)
for reg, weeks, step in itertools.product((1, 2, 3, 5), (1, 4), (3, 24)):                              # the formula against the model
    m = mini(regions=reg, weeks=weeks, step=step)
    l, n = len(m.links), weeks * 168 // step
    assert whole(m)[1].shape == (n * (reg + 3 * reg + 2 * l), 3 * reg + l + n * (3 * reg + reg + 2 * l))
m = mini(regions=5, weeks=4, step=3)
A = whole(m, cap=25)[1]
A.eliminate_zeros()
assert A.shape == (size(n4)[0] + 1, size(n4)[1]) and len(m.cx) == 22 and len(m.links) == 7
P.says(f"with a cap: {A.shape[0]:,} rows, {A.shape[1]:,} columns and {A.nnz:,} nonzero entries, {100 * A.nnz / (A.shape[0] * A.shape[1]):.2f}% of all entries",
       "lies in 22 columns and one row", f"{n4} periods")
cap = A.shape[0] - 1
assert [len(parts(A)), len(parts(A, None, range(22))), len(parts(A, [cap])), len(parts(A, [cap], range(22)))] == [1, 1, 1, n4]
assert set(parts(A, [cap], range(22))) == {(34, 34)}
per_col = np.diff(A.tocsc().indptr)
P.says(f"a capacity column has {per_col[:22].min()} to {per_col[:22].max()} entries and every other column at most {per_col[22:].max()}")
per_row = np.diff(A.indptr)                                                                             # what tells the border from the blocks in the cell
P.says(f"inside a block a row has at most {per_row[:cap].max()} entries, a column at most {per_col[22:].max()}", f"np.diff(S.indptr) > {per_row[:cap].max()}",
       f"np.diff(S.tocsc().indptr) > {per_col[22:].max()}")
assert per_row[cap] > per_row[:cap].max() and per_col[:22].min() > per_col[22:].max()

# ---------------------------------------------------------------- the lab: its table, and its pattern entry by entry
S = whole(mini(regions=2, weeks=2, step=84), cap=5)[1]
S.eliminate_zeros()
T = 4
assert S.shape == (41, 47)
is_flow = [7 + 10 * t + 8 + d for t in range(T) for d in (0, 1)]                                       # after 6 outputs and 2 unserved
balance = [10 * t + r for t in range(T) for r in (0, 1)]
table = [("nothing", [], []), ("all capacities", range(7), []), ("the cap", [], [40]), ("all capacities and the cap", range(7), [40]),
         ("the link with its flows, and the cap", [6] + is_flow, [40]), ("the balances and the cap", [], balance + [40])]
say = {1: "1", 4: "4, one for each period", 2: "2, one for each region", 7: "7: six plants and the link"}
for name, c, r in table:
    n = len(parts(S, list(r), list(c)))
    P.says(f"<tr><td>{name}</td><td>{len(list(c))}</td><td>{len(list(r))}</td><td>{say[n]}</td></tr>")
js = "const K=require(process.argv[1]);for(const T of [2,4,8]){const M=K.matrix(T);console.log(JSON.stringify([M.rows.length,M.cols.length,M.nz]))}"
lab = os.path.join(SITE, "assets", "learn", "courses", "large-scale-optimization", "01-draw-the-matrix.js")
lines = subprocess.run(["node", "-e", js, lab], capture_output=True, text=True, check=True).stdout.split("\n")
for (weeks, step), line in zip(((1, 84), (2, 84), (4, 84)), lines):
    M = sp.csr_matrix(whole(mini(regions=2, weeks=weeks, step=step), cap=5)[1])
    M.eliminate_zeros()
    nr, nc, nz = json.loads(line)
    assert M.shape == (nr, nc) and set(map(tuple, nz)) == set(zip(*map(np.ndarray.tolist, M.nonzero()))) and len(nz) == M.nnz

# ---------------------------------------------------------------- round 3 and the examples: two regions, one period, no line
cost, rate, need = np.array([20.0, 50.0, 25.0, 43.0]), np.array([1.0, 0.4, 1.0, 0.4]), 100.0
SERVED = np.array([[1.0, 1, 0, 0], [0, 0, 1, 1]])


def plan(limit):
    s = lp(cost, np.vstack([SERVED, -rate]), [need, need, -limit])
    return s


def unique(limit, tol=1e-7):
    """the optimal plan and the price of the cap are the only ones: extreme values over the optimal sets"""
    s = plan(limit)
    rows_, rhs = np.vstack([SERVED, -rate, -cost]), [need, need, -limit, -s.cost - 1e-9]
    for j in range(4):
        e = np.eye(4)[j]
        near(lp(e, rows_, rhs).cost, s.x[j], 1e-5)
        near(-lp(-e, rows_, rhs, ub=1e4).cost, s.x[j], 1e-5)
    Ad, bd = np.vstack([-np.vstack([SERVED, -rate]).T, [need, need, -limit]]), np.append(-cost, s.cost - 1e-9)
    for sign in (1, -1):
        near(sign * lp([0, 0, sign], Ad, bd, ub=1e4).cost, s.dual[2], 1e-5)
    return s


free = plan(1000)
near(free.cost, 4500)
near(rate @ free.x, 200)
opt = unique(164)
near(np.abs(opt.x - [100, 0, 40, 60]).max(), 0, 1e-7)
near(opt.cost, 5580)
near(opt.dual[2], 30)
near(plan(163).cost - opt.cost, 30, 1e-6)
P.says("which costs $100 \\cdot 20 + 100 \\cdot 25 = 4{,}500$ dollars and emits 200 tonnes", "saves 0.6 tonnes. It costs \\$30 in region A and \\$18 in region B, that is \\$50 and \\$30 per tonne",
       "The cap** requires 36 tonnes less, so $36 / 0.6 = 60$ MWh move", "100 MWh from coal in A, and 40 MWh from coal and 60 MWh from gas in B. It costs $4{,}500 + 60 \\cdot 18 = 5{,}580$ dollars",
       "$\\lambda^\\star = 30$ dollars per tonne")
near((50 - 20) / 0.6, 50)
near((43 - 25) / 0.6, 30)


def answers(price):
    """all best answers of each region at a price: the vertices (all coal, all gas) that are cheapest"""
    pays = cost + price * rate
    return [[(need * (k == 0), need * (k == 1)) for k in (0, 1) if pays[2 * r + k] <= pays[2 * r:2 * r + 2].min() + 1e-9] for r in (0, 1)]


def emitted(price):
    e = [0.0, 0.0]
    for best in answers(price):
        t = [rate[0] * c + rate[1] * g for c, g in best]
        e = [e[0] + min(t), e[1] + max(t)]
    return e


for lo, hi, ps in ((200, 200, (0, 10, 29, 29.99)), (140, 200, (30,)), (140, 140, (30.01, 31, 40, 49.99)), (80, 140, (50,)), (80, 80, (50.01, 60, 200))):
    for p in ps:
        near(np.abs(np.array(emitted(p)) - [lo, hi]).max(), 0, 1e-9)
P.says("| below 30 | coal | coal | 200 |", "| 30 | coal | any mix | 140 to 200 |", "| between 30 and 50 | coal | gas | 140 |", "| 50 | any mix | gas | 80 to 140 |", "| above 50 | gas | gas | 80 |",
       "At \\$30 per tonne, a megawatt-hour costs region B \\$55 with either fuel")
pays = cost + 30 * rate
near(np.abs(pays - [50, 62, 55, 55]).max(), 0, 1e-12)
P.says("Region A pays \\$50 per megawatt-hour for coal and \\$62 for gas. Region B pays \\$55 for either fuel")
for mix, c, e, line in ((np.array([100, 0, 100, 0.0]), 4500, 200, "The two plans cost \\$4,500 and emit 200 tonnes: $4{,}500 = 5{,}580 + 30\\,(164 - 200)$"),
                        (np.array([100, 0, 0, 100.0]), 6300, 140, "They cost \\$6,300 and emit 140 tonnes: $6{,}300 = 5{,}580 + 30\\,(164 - 140)$"),
                        (np.array([100, 0, 40, 60.0]), 5580, 164, "They cost \\$5,580 and emit 164 tonnes")):
    near(cost @ mix, c)
    near(rate @ mix, e)
    near(opt.cost + 30 * (164 - e), c)                             # formula (b) of the proposition
    near(pays @ mix, 100 * 50 + 100 * 55)                          # a best answer at the price
    P.says(line)

# ---------------------------------------------------------------- the proposition on random programs with blocks and one or two coupling rows
rng = np.random.default_rng(5)
tried = mixed = 0
while tried < 60:
    B, mc = rng.integers(2, 6), rng.integers(1, 3)
    W = [rng.integers(0, 4, (2, 3)).astype(float) for _ in range(B)]
    h = [rng.integers(1, 6, 2).astype(float) for _ in range(B)]
    q = [rng.integers(1, 9, 3).astype(float) for _ in range(B)]
    Ab = [rng.integers(0, 4, (mc, 3)).astype(float) for _ in range(B)]
    solo = [lp(q[b], W[b], h[b]) for b in range(B)]
    if any(s.status != "optimal" for s in solo):
        continue
    lim = sum(Ab[b] @ solo[b].x for b in range(B)) * rng.uniform(0.5, 1.1, mc)
    big = np.vstack([block_diag(*W), -np.hstack(Ab)])
    s = lp(np.concatenate(q), big, np.concatenate(h + [-lim]), solver="simplex", presolve="off")
    if s.status != "optimal":
        continue
    tried += 1
    lam, y = s.dual[-mc:], s.x.reshape(B, 3)
    total = 0.0
    away = 0
    for b in range(B):
        r = lp(q[b] + Ab[b].T @ lam, W[b], h[b])
        near((q[b] + Ab[b].T @ lam) @ y[b], r.cost, 1e-6)          # (a): the optimal plan is a best answer of every block
        total += q[b] @ r.x + lam @ Ab[b] @ r.x
        # the exercise: is the block's part of a basic solution a vertex of its own set? (as many tight constraints as variables)
        tight = np.vstack([W[b][np.abs(W[b] @ y[b] - h[b]) < 1e-7], np.eye(3)[np.abs(y[b]) < 1e-7]])
        away += np.linalg.matrix_rank(tight) < 3
    near(total, s.cost + lam @ lim, 1e-6)                          # (b): the answers together
    assert away <= mc
    mixed += away > 0
assert mixed > 5

# ---------------------------------------------------------------- the code cells: what they print, and the claim about the iterations
P.says("4,500 $, 200 t with a cap of 300 t", "5,580 $, 164 t with a cap of 164 t", "price 30 $/t, plan [100. 0. 40. 60.]")
for p in (29, 30, 31):
    v = cost + p * rate
    P.says(f"{p} $/t: A pays {v[0]:.2f} or {v[1]:.2f}, B {v[2]:.2f} or {v[3]:.2f} $/MWh")
P.says("7,617 rows, 7,638 columns, 24,404 nonzeros", "Independent parts of the matrix 1 as it is 1 without its 22 capacities 1 without the cap 224 without both",
       "224 blocks after sorting, border: 22 columns, 1 row")
# the iterations: per row for the simplex method, in all for the interior-point method (their chart is the one on the page)
c = json.loads(re.search(r'#cell-horizon.*?class="cx-chart">(.*?)</script>', P.raw, re.S).group(1))
assert c["x"] == [size(w * 56)[0] for w in (1, 2, 4, 8, 12)]
simplex, interior = c["series"]["Simplex"], c["series"]["Interior point"]
for n, k in zip(c["x"], simplex):
    P.says(f"{n:,} rows: {k / n:.1f} simplex iterations per row")
assert {f"{k / n:.1f}" for n, k in zip(c["x"], simplex)} == {"0.6", "0.7"} and 25 < min(interior) and max(interior) < 55 and simplex[-1] > 12 * simplex[0]
P.says("needs 0.6 to 0.7 iterations per row", "needs between 25 and 55 iterations at every size", "Interior point: below 60 at every size")

# ---------------------------------------------------------------- the exercises
near(51, 52 - 1)
P.answers("p-sketches", [52 - 1, 12, 2000, 2 + 1])

t = unique(128)
near(np.abs(t.x - [80, 20, 0, 100]).max(), 0, 1e-7)
pays = cost + t.dual[2] * rate
near(np.abs(pays - [70, 70, 75, 63]).max(), 0, 1e-7)
lo, hi = emitted(50)
P.answers("p-tighter", [t.x[1], t.cost, t.dual[2], lo])
coal, gas = np.array([100, 0, 0, 100.0]), np.array([0, 100, 0, 100.0])
near(rate @ coal, hi)
near(cost @ coal, 6300)
near(6900 + 50 * (128 - 140), 6300)
near(rate @ gas, lo)
near(cost @ gas, 9300)
near(6900 + 50 * (128 - 80), 9300)
P.says("at most $0.6 \\cdot 100 = 60$ tonnes, at \\$30 each. The other 12 tonnes come from region A, where $12 / 0.6 = 20$ MWh",
       f"$4{{,}}500 + 60 \\cdot 30 + 12 \\cdot 50 = {t.cost:,.0f}$ dollars", "region A pays \\$70 per megawatt-hour for coal and for gas, and region B pays \\$63 for gas and \\$75 for coal",
       "emit 140 tonnes and cost $6{,}300 = 6{,}900 + 50\\,(128 - 140)$ dollars", "they emit 80 tonnes and cost $9{,}300 = 6{,}900 + 50\\,(128 - 80)$ dollars", "The cap now requires 72 tonnes less")
near(200 - 128, 72)


def with_flow(f):
    return lp(cost, np.vstack([SERVED, -rate]), [need + f, need - f, -164])


for f in (0, 20, 40, 60):
    s = with_flow(f)
    ca = min(140, 100 + f)                                         # by hand: 140 MWh of coal in all, as much of it in A as A needs
    x = np.array([ca, 100 + f - ca, 140 - ca, 100 - f - (140 - ca)])
    near(np.abs(s.x - x).max(), 0, 1e-7)
    near(cost @ x, s.cost, 1e-7)
    P.says("| %d | %s | %s |" % (f, " | ".join("%.0f" % (v + 0.0) for v in x), f"{s.cost:,.0f}"))
Q = [with_flow(f).cost for f in range(61)]
assert int(np.argmin(Q)) == 40
for f in range(60):
    near(Q[f + 1] - Q[f], -5 if f < 40 else 7, 1e-6)
P.answers("p-flow", [Q[20], 40, Q[40]])
line = lp(np.append(cost, 0), np.array([[1, 1, 0, 0, -1.0], [0, 0, 1, 1, 1], [-1, -0.4, -1, -0.4, 0]]), [need, need, -164], ub=[np.inf] * 4 + [60])
near(line.cost, Q[40])
P.says("the cost falls by \\$5", "the cost rises by \\$7", "The best flow is 40 MWh")

code = re.search(r"\{#p-regions\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)       # the code of the solution, run as it stands
printed = []
exec(code, {"np": np, "A": A, "parts": lambda M: len(parts(M)), "print": lambda *a: printed.append(a)})
assert printed == [(3143, 5)] and "# 3143 5" in code
border = lambda weeks: 7 + 14 * weeks * 56
P.answers("p-regions", [border(4), border(12)])
P.says(f"$7 + 14 \\cdot 224 = {border(4):,}$ columns for 4 weeks and $7 + 14 \\cdot 672 = {border(12):,}$ for 12 weeks")
m12 = mini(regions=5, weeks=12, step=3)
A12 = whole(m12, cap=25)[1]
j = np.arange(A12.shape[1])
b12 = ((j >= 15) & (j < 22)) | ((j >= 22) & ((j - 22) % 34 >= 20))
assert b12.sum() == border(12) and len(parts(A12, [A12.shape[0] - 1], np.flatnonzero(b12))) == 5
only_flows = (j >= 22) & ((j - 22) % 34 >= 20)                                                          # the capacities of the links left inside: a part for each link
assert len(parts(A12, [A12.shape[0] - 1], np.flatnonzero(only_flows))) == 5 + 7
P.says("if they stayed, each link would be a part of its own")
assert "flow" in m.col_names[20] and "flow" not in m.col_names[19] and len(m.col_names) == 34 and "link" in m.x_names[15] and "link" not in m.x_names[14]
P.done()
