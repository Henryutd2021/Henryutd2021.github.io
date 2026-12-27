"""Numbers of session 12 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The two regions: the least cost from the linear program in megawatt-hours of coal and gas, the rounds from a master of this file, the bounds from the
regions' answers alone. The theorem and the proposition are tried on random blocks, bounded and unbounded, with the extreme points and rays enumerated.
The five regions: the page's programs are run as they stand there and compared with one linear program in SciPy and with a search for the price that uses
the bound of one price at a time and knows nothing of a master."""
import contextlib
import io
import itertools
import json
import os
import re

import numpy as np
from page_numbers import SITE, Page, near
from scipy.optimize import linprog
from scipy.sparse import block_diag, csr_matrix, vstack

import course_tools


def table(name):
    with open(os.path.join(SITE, "assets", "learn", "courses", "data", name + ".json"), encoding="utf8") as f:
        return json.load(f)


course_tools._table = table
os.environ["COURSE_NO_PLOT"] = "1"
P = Page("large-scale-optimization/12-column-generation")
usd = lambda v: f"{v:,.0f}"                                                    # noqa: E731

# ---------------------------------------------------------------------------------------------- the two regions
COST, EMITS, LOAD, CAP = {"A": (20.0, 50.0), "B": (25.0, 43.0)}, np.array([1.0, 0.4]), 100.0, 164.0
PLAN = {f"{r}-{f}": (r, LOAD * COST[r][j], LOAD * EMITS[j]) for r in "AB" for j, f in enumerate(("coal", "gas"))}


def exact(cap):
    """least cost in the original variables, the energy per region and fuel; cost, variables, price of the cap"""
    r = linprog(np.r_[COST["A"], COST["B"]], A_ub=[np.r_[EMITS, EMITS]], b_ub=[cap], A_eq=[[1, 1, 0, 0], [0, 0, 1, 1]], b_eq=[LOAD, LOAD], method="highs")
    assert r.status == 0
    return r.fun, r.x, -r.ineqlin.marginals[0]


def best(r, price):
    """the best plans of a region: keys and charged cost, over a fine grid of shares of coal"""
    share = np.linspace(0, 1, 101)
    v = LOAD * (share * (COST[r][0] + price) + (1 - share) * (COST[r][1] + 0.4 * price))
    return set(share[v < v.min() + 1e-7]), v.min()


def bound(price, cap):
    return best("A", price)[1] + best("B", price)[1] - price * cap


def rounds(start, cap):
    """column generation by hand: a master in SciPy, the regions one by one"""
    have, log = list(start), []
    while True:
        c, t = [np.array([PLAN[k][i] for k in have]) for i in (1, 2)]
        rows = np.array([[PLAN[k][0] == r for k in have] for r in "AB"], float)
        m = linprog(c, A_ub=[t], b_ub=[cap], A_eq=rows, b_eq=[1, 1], method="highs")
        assert m.status == 0
        price, beat = -m.ineqlin.marginals[0], dict(zip("AB", m.eqlin.marginals))
        red = {k: PLAN[k][1] + price * PLAN[k][2] - beat[PLAN[k][0]] for k in PLAN}
        low = {r: min(v for k, v in red.items() if k[0] == r) for r in "AB"}
        near(m.fun + sum(low.values()), bound(price, cap), 1e-6)               # the proposition: both ways to the bound
        new = [min((k for k in PLAN if k[0] == r), key=red.get) for r in "AB" if low[r] < -1e-7]
        log.append(dict(value=m.fun, t=t @ m.x, price=price, beat=beat, red=red, bound=m.fun + sum(low.values()), new=new, weight=dict(zip(have, m.x))))
        if not new:
            return log
        have += new


for price, a, b, t in ((29, 1, 1, 200), (31, 1, 0, 140), (49, 1, 0, 140), (51, 0, 0, 80)):
    assert best("A", price)[0] == {a} and best("B", price)[0] == {b}
    near(100 * (a + 0.4 * (1 - a) + b + 0.4 * (1 - b)), t)
P.says("| below 30 | coal | coal | 200 |", "| between 30 and 50 | coal | gas | 140 |", "| above 50 | gas | gas | 80 |")
assert len(best("B", 30)[0]) == 101 and best("A", 30)[0] == {1}
near(25 + 30, 55), near(43 + 0.4 * 30, 55)
P.says("At $30, both fuels cost region B $55 per megawatt-hour")
f, y, price = exact(CAP)
near(f, 5580), near(price, 30), near(y[0], 100), near(y[2], 40), near(y[3], 60)
P.says("Region A produces all its energy from coal, region B produces 40 MWh from coal and 60 MWh from gas, and the cost is $5,580", "In the last mix, region B produces 40 MWh from coal and 60 MWh from gas")
P.says("coal at $20/MWh and gas at $50/MWh. Coal emits 1.0 and gas 0.4 tonnes", "coal at $25/MWh and gas at $43/MWh", "In the role play, $y_b$ lists the energy from coal and from gas, $A_b = (1.0,\\ 0.4)$ and $a = 164$")

log = rounds(["A-coal", "B-gas"], CAP)
assert len(log) == 2
one, two = log
assert one["new"] == ["B-coal"] and [usd(PLAN[k][1]) for k in ("A-coal", "A-gas", "B-coal", "B-gas")] == ["2,000", "5,000", "2,500", "4,300"]
P.says(f"| 1 | A-coal and B-gas: ${usd(one['value'])}, {one['t']:.0f} t | ${one['price']:.0f} | A {usd(one['beat']['A'])}, B {usd(one['beat']['B'])} | B-coal: $2,500, 100 t | ${usd(one['bound'])} |")
w = two["weight"]
P.says(f"| 2 | A-coal, {w['B-coal']:.1f} B-coal and {w['B-gas']:.1f} B-gas: ${usd(two['value'])}, {two['t']:.0f} t | ${two['price']:.0f} | A {usd(two['beat']['A'])}, B {usd(two['beat']['B'])} | none | ${usd(two['bound'])} |")
P.says("The plans (cost, tonnes) are A-coal (2,000, 100), A-gas (5,000, 40), B-coal (2,500, 100) and B-gas (4,300, 40)")
P.says("so $v = 6{,}300$ with 140 tonnes", "$\\sigma_A = 2{,}000$ and $\\sigma_B = 4{,}300$", "$\\bar c_B = 2{,}500 - 4{,}300 = -1{,}800$. The bound is $6{,}300 - 1{,}800 = 4{,}500$")
near(one["red"]["B-coal"], -1800), near(one["red"]["A-coal"], 0), near(6300 - 1800, one["bound"])
P.says("The equation $100 + 100\\gamma + 40(1 - \\gamma) = 164$ gives B-coal the weight $\\gamma = 0.4$, and $v = 2{,}000 + 0.4 \\cdot 2{,}500 + 0.6 \\cdot 4{,}300 = 5{,}580$")
near(100 + 100 * 0.4 + 40 * 0.6, 164), near(2000 + 0.4 * 2500 + 0.6 * 4300, two["value"])
P.says("$2{,}500 + 100\\lambda = 4{,}300 + 40\\lambda$. Hence $\\lambda = 30$, $\\sigma_B = 5{,}500$ and $\\sigma_A = 2{,}000 + 100 \\cdot 30 = 5{,}000$")
near(two["beat"]["A"], 5000), near(two["beat"]["B"], 5500), near(two["red"]["A-gas"], 1200)
P.says("A-gas costs $5{,}000 + 40 \\cdot 30 = 6{,}200$, which is $1,200 above $\\sigma_A$", "so the bound is $5,580 and the mix is optimal")
near(bound(30, CAP), 5580), near(two["bound"], two["value"])
P.says("No plan is better, because in round 2 the auditor's number equals the cost of the mix")


def top_of_models(have, cap):
    """the largest value over the price of the sum of two piecewise linear models, one for each region, minus the price times the cap"""
    r = linprog([cap, -1, -1], A_ub=[[-PLAN[k][2], k[0] == "A", k[0] == "B"] for k in have], b_ub=[PLAN[k][1] for k in have], bounds=[(0, None), (None, None), (None, None)], method="highs")
    return -r.fun


near(top_of_models(["A-coal", "B-gas"], CAP), one["value"]), near(top_of_models(["A-coal", "B-gas", "B-coal"], CAP), two["value"])
P.says("applied to $-g$, with a model of its own for every block, as in the multi-cut master problem of", "Every new plan adds one linear piece to the model of its block. The maximum of $g^k$ is $v$")
P.says("At $30, the first message already proves $5,580, while the mix in hand still costs $6,300")
assert [p for p in range(0, 61) if bound(p, CAP) > 5579.5] == [30]
near(0.4 * 2500 + 0.6 * 4300, 3580), near(40 + 0.4 * 60, 64)
P.says("40 MWh from coal and 60 MWh from gas, 64 tonnes, $3,580", "6,300 and then 5,580. Below: $v + \\sum_b \\bar c_b$, 4,500 and then 5,580")
near(exact(140)[0], 6300), near(exact(200)[0], 4500)

# the figure: two panels, 2 px per tonne from 80 t, 0.07 px per dollar from $7,000 down
svg = re.search(r'id="fig-two-rounds">(.*?)</figure>', P.raw, re.S).group(1)
near(exact(126)[0], 7000), near(exact(140)[0], 6300), near(exact(200)[0], 4500)
Y = lambda v: "%.4g" % (30 + 0.07 * (7000 - v))                                # noqa: E731
for left, prices, mixes in ((60, (0,), "M{b} {knee}H{c}"), (380, (0, 30), "M{b} {knee}L{c} {end}")):
    X = lambda t: "%.4g" % (left + 2 * (t - 80))                               # noqa: E731
    at = dict(a=X(126), b=X(140), c=X(200), knee=Y(6300), end=Y(4500))
    assert "M{a} 30L{b} {knee}L{c} {end}".format(**at) in svg and mixes.format(**at) in svg
    for p in prices:                                                           # a bound: from the left edge, or from where it leaves the top edge
        t = 80 if p == 0 else 164 - (7000 - bound(p, 164)) / p
        near(bound(p, 200), 4500), near(bound(p, t), 4500 if p == 0 else 7000)
        assert (f"M{X(80)} {Y(4500)}H{X(200)}" if p == 0 else f"M{X(t)} 30L{X(200)} {Y(4500)}") in svg
    mix, low = (6300, 4500) if left == 60 else (5580, 5580)
    assert f'cx="{X(164)}" cy="{Y(mix)}"' in svg and (mix == low or f'cx="{X(164)}" cy="{Y(low)}"' in svg)

# the table behind the lab
P.says("<tr><td>164 t</td><td>A-coal, B-gas</td><td>$6,300</td><td>$0/t</td><td>$4,500</td><td>B-coal</td></tr>", "<tr><td>164 t</td><td>A-coal, B-gas, B-coal</td><td>$5,580</td><td>$30/t</td><td>$5,580</td><td>none</td></tr>")
assert PLAN["A-coal"][2] + PLAN["B-gas"][2] == 140 > 128                   # no mix of the first two plans fits
third = rounds(["A-coal", "B-gas", "A-gas"], 128)
assert len(third) == 1
P.says("<tr><td>128 t</td><td>A-coal, B-gas</td><td>no mix fits</td>", f"<tr><td>128 t</td><td>A-coal, B-gas, A-gas</td><td>${usd(third[0]['value'])}</td><td>${third[0]['price']:.0f}/t</td><td>${usd(third[0]['bound'])}</td><td>none</td></tr>")


# ---------------------------------------------------------------------------- the theorem and the proposition, on random blocks
def corners(W, h):
    """extreme points of {y >= 0: W y >= h} by trying every choice of tight rows"""
    n = W.shape[1]
    G, g, out = np.vstack([W, np.eye(n)]), np.r_[h, np.zeros(n)], []
    for pick in itertools.combinations(range(len(g)), n):
        S = G[list(pick)]
        if abs(np.linalg.det(S)) > 1e-9:
            y = np.linalg.solve(S, g[list(pick)])
            if (G @ y >= g - 1e-9).all() and not any(np.allclose(y, z, atol=1e-7) for z in out):
                out.append(y)
    return out


def rays(W):
    """extreme rays: the corners of the slice sum(r) = 1 of the recession cone"""
    return [r for r in corners(np.vstack([W, np.ones(W.shape[1]), -np.ones(W.shape[1])]), np.r_[np.zeros(len(W)), 1, -1])]


rng, seen = np.random.default_rng(12), {"rays": 0, "bounded": 0, "rounds": 0}
while seen["rays"] < 25 or seen["bounded"] < 25:
    blocks = []
    for _ in range(2):
        W, h = rng.integers(-2, 4, (2, 3)).astype(float), rng.integers(0, 6, 2).astype(float)
        if rng.random() < 0.5:
            W, h = np.vstack([W, -np.ones(3)]), np.r_[h, -6.0]                 # this block is bounded
        blocks.append((rng.integers(-1, 8, 3).astype(float), rng.integers(0, 4, (1, 3)).astype(float), W, h))
    Y = [corners(W, h) for *_, W, h in blocks]
    R = [rays(W) for *_, W, h in blocks]
    if not all(Y):
        continue
    a = [float(rng.integers(3, 12))]
    whole = linprog(np.concatenate([q for q, *_ in blocks]), A_ub=np.vstack([np.hstack([A for _, A, *_ in blocks])] + [np.hstack([-W if j == i else np.zeros((len(W), 3)) for j in (0, 1)]) for i, (_, _, W, _) in enumerate(blocks)]),
                    b_ub=np.concatenate([a] + [-h for *_, h in blocks]), method="highs")
    cols = [(b, 1.0, y) for b in (0, 1) for y in Y[b]] + [(b, 0.0, r) for b in (0, 1) for r in R[b]]
    c = [blocks[b][0] @ y for b, _, y in cols]
    full = linprog(c, A_ub=[[(blocks[b][1] @ y)[0] for b, _, y in cols]], b_ub=a, A_eq=[[one * (b == i) for b, one, _ in cols] for i in (0, 1)], b_eq=[1, 1], method="highs")
    assert whole.status == full.status or {whole.status, full.status} <= {2, 3, 4}, (whole.status, full.status)
    if whole.status:
        continue
    near(whole.fun, full.fun, 1e-6)                                            # Theorem: the same optimal value
    seen["rays" if any(R) else "bounded"] += 1
    if any(R):
        continue
    have = sorted({min((j for j, k in enumerate(cols) if k[0] == b), key=lambda j: (blocks[b][1] @ cols[j][2])[0]) for b in (0, 1)})
    while True:                                                                # Proposition: bound, optimum and mix in this order in every round
        m = linprog([c[j] for j in have], A_ub=[[(blocks[cols[j][0]][1] @ cols[j][2])[0] for j in have]], b_ub=a, A_eq=[[float(cols[j][0] == i) for j in have] for i in (0, 1)], b_eq=[1, 1], method="highs")
        lam, sig = -m.ineqlin.marginals, m.eqlin.marginals
        red = [c[j] + lam @ (blocks[b][1] @ y) - sig[b] for j, (b, _, y) in enumerate(cols)]
        low = [min(red[j] for j in range(len(cols)) if cols[j][0] == b) for b in (0, 1)]
        g = -lam @ np.array(a) + sum(linprog(q + A.T @ lam, A_ub=-W, b_ub=-h, method="highs").fun for q, A, W, h in blocks)
        near(m.fun + sum(low), g, 1e-6)
        assert g <= whole.fun + 1e-7 <= m.fun + 2e-7
        seen["rounds"] += 1
        new = [min((j for j in range(len(cols)) if cols[j][0] == b), key=red.__getitem__) for b in (0, 1) if low[b] < -1e-9]
        assert not set(new) & set(have)
        if not new:
            near(m.fun, whole.fun, 1e-6)
            break
        have += new
assert seen["rounds"] > 40, seen

# --------------------------------------------------------------------------------------------- five regions, one cap
cells = re.findall(r"```\{\.python\}\n(.*?)```", P.raw, re.S)
assert len(cells) == 5                                                         # four cells, and the solution of an exercise
ns, said = {}, io.StringIO()
with contextlib.redirect_stdout(said):
    for c in cells[:4]:
        exec(c, ns)
lines = said.getvalue()
from meridia import mini, whole as build                                       # noqa: E402

names = ["Capital", "Plains", "Coast", "Ridge", "Highlands"]
data, emit, wind = [], [], []
for name in names:
    m = mini([name], weeks=4)
    q, A, h, ub = build(m)
    data.append((q, csr_matrix(A), h, np.full(len(q), np.inf) if ub is None else ub))
    emit.append(np.r_[np.zeros(len(m.cx)), np.concatenate([b.co2 for b in m.blocks])])
    assert "wind" in m.x_names[1].lower() and len(m.blocks) == 4 and m.periods == 56, (m.x_names, m.periods)
    wind.append(np.eye(1, len(q), 1)[0])
Q, H, UB = (np.concatenate([d[i] for d in data]) for i in (0, 2, 3))
W, E, V = block_diag([d[1] for d in data], format="csr"), np.concatenate(emit), np.concatenate(wind)


def together(cap, most=None):
    """all regions with the cap, and with a limit on wind; cost, prices"""
    A = vstack([-W, csr_matrix(E)] + ([csr_matrix(V)] if most else []))
    r = linprog(Q, A_ub=A, b_ub=np.r_[-H, cap, [most] if most else []], bounds=np.c_[np.zeros(len(Q)), UB], method="highs")
    assert r.status == 0
    return r.fun, -r.ineqlin.marginals[len(H):]


def region(r, price):
    q, A, h, ub = data[r]
    s = linprog(q + price * emit[r], A_ub=-A, b_ub=-h, bounds=np.c_[np.zeros(len(q)), ub], method="highs")
    return s.fun, q @ s.x, emit[r] @ s.x


sizes = {d[1].shape for d in data}
assert sizes == {(896, 899)} and W.shape == (4480, 4495)
P.says("| One region | 896 | 899 |", "| All regions with the cap | 4,481 | 4,495 |", "| Restricted master, first round | 6 | 10 |", f"| Restricted master, last round | 6 | {len(ns['plans'])} |", f"the master contains {len(ns['plans'])} plans from five regions")
P.says("a national cap of 40 million tonnes")
cost40, (price40,) = together(40)
P.says(f"{cost40:9,.2f} M$ in one linear program")
near(cost40, 13774.45, 5e-3), near(price40, 51.27, 5e-3)
got = [tuple(map(float, l.replace(",", "").split())) for l in lines.split("$/t\n")[-1].splitlines()[:5]]
P.says(*[f"{a:9,.2f} {b:9,.2f} {p:6.2f}" for a, b, p in got])
for a, b, p in got:
    near(b, sum(region(r, p)[0] for r in range(5)) - 40 * p, 0.35)             # printed prices are rounded to a cent, and 40 Mt times a cent is 0.4
    assert b <= cost40 + 0.006 <= a + 0.012
assert [a for a, *_ in got] == sorted((a for a, *_ in got), reverse=True) and got[3][1] < got[2][1] and got[1][1] > got[0][1]
P.says("In the Meridia run, the fourth bound lies below the third")
lo, hi = 0.0, 200.0                                                            # a second method: search for the highest bound, one price at a time
for _ in range(40):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if sum(region(r, mid)[2] for r in range(5)) > 40 else (lo, mid)
near(lo, 51.27, 5e-3), near(sum(region(r, lo)[0] for r in range(5)) - 40 * lo, cost40, 1e-2)
for p in (0, 50, 500):
    _, c, t = np.sum([region(r, p) for r in range(5)], axis=0)
    P.says(f"{p:3} $/t: {t:.1f} Mt, {c:,.0f} M$ a year")
P.says(*[l for l in lines.splitlines() if l.strip()])                          # every printed line stands on the page as it was printed
below, above = (region(0, price40 + d)[2] for d in (-1e-3, 1e-3))              # the mixing region: its emissions jump at the price
near(sum(region(r, price40)[2] for r in range(1, 5)) + 0.74 * 18.67 + 0.26 * 19.49, 40, 0.02), near(above, 18.67, 5e-3), near(below, 19.49, 5e-3)
P.says("weight 0.74: Capital, 18.67 Mt", "weight 0.26: Capital, 19.49 Mt")
used = [p[0] for p, w in zip(ns["plans"], ns["weight"]) if w > 1e-9]           # six rows, six positive weights, one region with two of them
assert len(used) == 6 and sorted(used) == sorted([0, 1, 2, 3, 4, names.index("Capital")])
P.says("at most six positive weights", "at most one region mixes. Here it is Capital, with the weights 0.74 and 0.26")
clean = sum(region(r, 500)[2] for r in range(5))                               # the first plans at 500 dollars per tonne are the cleanest mix of the start
near(clean, 29.7, 0.05), near(sum(min(p[2] for p in ns["start"] if p[0] == r) for r in range(5)), clean, 1e-3)
P.says("a cap below 29.7 Mt needs cleaner first plans than those at 500 $/t")
chart = json.loads(re.search(r'class="cx-chart">(.*?)</script>', P.raw).group(1))
one_lp = chart["series"]["One linear program"]
for cap, v in zip(chart["x"], one_lp):
    near(v, together(cap)[0], 0.06)
worst = max(a / b - 1 for a, b in zip(chart["series"]["Mix of the plans in hand"], chart["series"]["Bound from the prices sent"]))
assert round(worst, 4) >= worst
P.says(f"at most {worst:.2%} from mix to bound")
assert all(b - 0.06 <= v <= a + 0.06 for a, v, b in zip(chart["series"]["Mix of the plans in hand"], one_lp, chart["series"]["Bound from the prices sent"]))

# --------------------------------------------------------------------------------------------------- the exercises
log = rounds(["A-gas", "B-gas"], 128)
f, y, price = exact(128)
assert len(log) == 2 and log[0]["new"] == ["A-coal", "B-coal"]
P.answers("p-cap-128", [log[0]["bound"], log[1]["value"], log[1]["price"]])
near(f, log[1]["value"]), near(price, 50), near(log[1]["weight"]["A-coal"], 0.8), near(y[0], 80), near(log[0]["value"], 9300), near(log[0]["t"], 80)
P.says("at $5{,}000 + 4{,}300 = 9{,}300$ dollars and 80 tonnes", "$\\bar c_A = 2{,}000 - 5{,}000 = -3{,}000$ and $\\bar c_B = 2{,}500 - 4{,}300 = -1{,}800$. The bound is $9{,}300 - 4{,}800 = 4{,}500$")
near(log[0]["red"]["A-coal"], -3000), near(log[0]["red"]["B-coal"], -1800)
P.says("The cap allows 48 tonnes more than gas alone", "$3{,}000 / 60 = 50$ dollars in region A and $1{,}800 / 60 = 30$ in region B", "$48 / 60 = 0.8$, and the mix costs $0.8 \\cdot 2{,}000 + 0.2 \\cdot 5{,}000 + 4{,}300 = 6{,}900$ dollars")
near(0.8 * 2000 + 0.2 * 5000 + 4300, f), near(log[1]["beat"]["A"], 7000), near(log[1]["beat"]["B"], 6300), near(log[1]["red"]["B-coal"], 1200)
P.says("$2{,}000 + 100\\lambda = 5{,}000 + 40\\lambda$ gives $\\lambda = 50$ and $\\sigma_A = 7{,}000$", "$\\sigma_B = 4{,}300 + 40 \\cdot 50 = 6{,}300$, and B-coal costs $2{,}500 + 5{,}000 = 7{,}500$, which is $1,200 too high", "so the bound is $6,900")

P.answers("p-links", [5 * 4 * 56 + 1 + 5]), near(4 * 56, 224)
P.says("for five regions and 224 periods", "$5 \\cdot 224$ balances, one cap and 5 convexity rows, 1,126 in total")
P.answers("p-convexity", [one["red"]["B-coal"], one["value"] - one["bound"]])
P.says("$2{,}500 + 0 \\cdot 100 - 4{,}300 = -1{,}800$", "cost $2{,}000 + 2{,}500 = 4{,}500$ dollars", "The gap is $6{,}300 - 4{,}500 = 1{,}800$")
near(bound(0, CAP), 4500)

two40, (p_co2, p_wind) = together(40, 14)
P.answers("p-two-limits", [two40, p_co2, p_wind])
P.says(f"rises from {cost40:,.1f} to {two40:,.1f} million dollars a year", f"rises from ${price40:.0f} to ${p_co2:.0f} per tonne", f"would save {p_wind:.1f} million dollars a year")
out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(cells[4], ns)
near(ns["cost"], two40, 0.011), near(ns["price"][0], p_co2, 0.05), near(ns["price"][1], p_wind, 0.05)
assert ns["mixed"] == {"Highlands", "Ridge"} and f"{two40:,.1f} M$" in out.getvalue(), out.getvalue()
assert sum(w > 1e-9 for w in ns["weight"]) <= 7
P.says("Two regions mix, Highlands and Ridge", "at most seven positive weights")

# Benders decomposition on the dual: the restricted master over some columns of the dual is the relaxed master with the same cuts, dualized
tried = 0
while tried < 20:
    T, W2 = rng.integers(0, 4, (3, 2)).astype(float), rng.integers(-1, 4, (3, 2)).astype(float)
    c, q, h = rng.integers(1, 9, 2).astype(float), rng.integers(0, 6, 2).astype(float), rng.integers(1, 7, 3).astype(float)
    primal = linprog(np.r_[c, q], A_ub=-np.hstack([T, W2]), b_ub=-h, method="highs")
    if primal.status:
        continue
    pts, dirs = corners(-W2.T, -q), rays(-W2.T)                                # the set of the multipliers: W'pi <= q, pi >= 0
    cols = [(p, 1.0) for p in pts] + [(r, 0.0) for r in dirs]
    keep = [j for j in range(len(cols)) if j == 0 or rng.random() < 0.6] if tried % 2 else list(range(len(cols)))
    sub = [cols[j] for j in keep]
    if not any(o for _, o in sub):
        continue
    dw = linprog([-(h @ p) for p, _ in sub], A_ub=np.array([T.T @ p for p, _ in sub]).T, b_ub=c, A_eq=[[o for _, o in sub]], b_eq=[1], method="highs")
    benders = linprog(np.r_[c, 1], A_ub=[-np.r_[T.T @ p, o] for p, o in sub], b_ub=[-(h @ p) for p, _ in sub], bounds=[(0, None)] * 2 + [(None, None)], method="highs")
    if dw.status or benders.status:
        continue
    near(-dw.fun, benders.fun, 1e-6)
    if len(sub) == len(cols):
        near(benders.fun, primal.fun, 1e-6)
    else:
        assert benders.fun <= primal.fun + 1e-7                                # a restricted maximum: the lower bound of Benders decomposition
        x, theta = benders.x[:2], benders.x[2]
        op = linprog(q, A_ub=-W2, b_ub=-(h - T @ x), method="highs")
        if op.status == 0:
            near(max((h - T @ x) @ p for p in pts), op.fun, 1e-6)              # the pricing problem has the value Q(x)
            assert c @ x + op.fun >= primal.fun - 1e-7
    tried += 1

# the question on integer blocks: the unit of session 11 with a fixed cost of 1,200 and 10 dollars per megawatt-hour, at 80% of its full output
near(0.8 * (1200 + 10 * 100), 1760)
P.says('it runs 80% of "G2 at full output" at a cost of $1,760')
P.done()
