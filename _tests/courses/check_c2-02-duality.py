"""Numbers of session 2 of the second course: each is computed here from the statement of the problem, then looked for on the page."""
import contextlib
import io
import re

import cvxpy as cp
import numpy as np
from meridia import lp, mini, whole
from page_numbers import Page, near

P = Page("large-scale-optimization/02-duality")
A, D = np.array([0.1, 0.025]), 400                       # area i costs A[i] p^2 dollars; load, MW
TIGHT = dict(solver=cp.CLARABEL, tol_gap_abs=1e-11, tol_gap_rel=1e-11, tol_feas=1e-11)
GRID = np.arange(0, 900.25, 0.25)                        # MW


def dispatch(load=D, equal=False):
    """outputs, cost, dual of the balance: from a solver, not by the hand method of the page"""
    p = cp.Variable(2, nonneg=True)
    bal = p[0] + p[1] == load if equal else p[0] + p[1] >= load
    q = cp.Problem(cp.Minimize(A @ cp.square(p)), [bal])
    q.solve(**TIGHT)
    return p.value, q.value, float(bal.dual_value)


def dual(price, area2=GRID):
    """the least value of the Lagrangian over a grid of outputs, and every load at which it is reached; area2: outputs that area 2 can choose"""
    v1, v2 = A[0] * GRID**2 - price * GRID, A[1] * np.asarray(area2, float)**2 - price * np.asarray(area2, float)
    first, second = GRID[v1 < v1.min() + 1e-9], np.asarray(area2, float)[v2 < v2.min() + 1e-9]
    return price * D + v1.min() + v2.min(), sorted(x + y for x in first for y in second)


def onoff(block):
    """optimal cost, best bound, its price, for an area 2 that makes block or nothing; prices on a fine grid that contains the kinks used here"""
    f = min(A[0] * max(D - b, 0)**2 + A[1] * b**2 for b in (0, block))
    prices = np.union1d(np.linspace(0, 80, 160001), [A[1] * block])
    g = prices * D - prices**2 / (4 * A[0]) - np.maximum(0, prices * block - A[1] * block**2)
    return f, g.max(), prices[g.argmax()]


# the opening vote: the answers to $12 and the bound that they prove
g, served = dual(12)
p = GRID[[np.argmin(a * GRID**2 - 12 * GRID) for a in A]]
paid, cost = 12 * p.sum(), A @ p**2
near(g, 12 * D - (paid - cost))
near(served[0], p.sum())
P.says(f"The two answers add up to {p.sum():.0f} MW and cost ${cost:,.0f}", f"For {p.sum():.0f} MWh the areas are paid ${paid:,.0f}, so they earn ${paid - cost:,.0f}")
P.says(f"$12 \\cdot 400 = {12*D:,}$ dollars", f"so it costs at least ${g:,.0f}", f"It is at least ${g:,.0f}", f"It is at least ${cost:,.0f}", f'"At least ${cost:,.0f}" is true but weaker. "Exactly ${g:,.0f}" claims more')

# the example: outputs, bounds, the best price
(x, y), best, price = dispatch()
assert best > g + 100                                    # no plan attains the bound of the vote
for q in (5, 8, 12, 15, 16, 24, 30):
    v, s = dual(q)
    near(v, 400 * q - 12.5 * q**2)
    near(s[0], 25 * q)
    k = [GRID[np.argmin(a * GRID**2 - q * GRID)] for a in A]
    near(k[0], 5 * q)
    near(k[1], 20 * q)
    near(A[0] * k[0]**2 - q * k[0], -2.5 * q**2)
    near(A[1] * k[1]**2 - q * k[1], -10 * q**2)
P.says(r"so ${p_1 = 5\lambda}$ and ${p_2 = 20\lambda}$", r"$-2.5\lambda^2$ and $-10\lambda^2$, so $g(\lambda) = 400\lambda - 12.5\lambda^2$")
P.says(f"$g(12) = {dual(12)[0]:,.0f}$ is the bound from the vote, and $g(8) = g(24) = {dual(8)[0]:,.0f}$")
near(dual(8)[0], dual(24)[0])
near(price, max(np.arange(0, 32, 0.25), key=lambda q: dual(q)[0]), 1e-4)
near(best, dual(16)[0], 1e-4)
P.says(f"at $\\lambda^\\star = {price:.0f}$, with $g({price:.0f}) = {best:,.0f}$", f"the answers are {x:.0f} and {y:.0f} MW")
P.says(f"cost ${A[0]*x**2:.0f} + {A[1]*y**2:,.0f} = {best:,.0f}$ dollars")
for q in (8, 12, 20):                                    # the slope of the dual function is the load left unserved
    near((dual(q + 0.05)[0] - dual(q - 0.05)[0]) / 0.1, D - dual(q)[1][0], 1e-6)
near((dispatch(D + 1)[1] - dispatch(D - 1)[1]) / 2, price, 1e-4)
P.says(f"$v'(400) = 0.04 \\cdot 400 = {price:.0f}$ dollars per megawatt-hour")
near(dispatch(200)[1], 0.02 * 200**2, 1e-4)
P.says("it is $0.02s^2$")
P.says(f"the dual value is ${dispatch(equal=True)[2]:.0f}$")
P.says(f"{x:.0f} and {y:.0f} MW, cost {best:,.0f} $", f"{price:.2f} $ for one more MWh")

# area 2 in one block of 400 MW: the vote, the example, the first questions
f, b, q = onoff(400)
v, s = dual(q, (0, 400))
near(v, b)
near(b, max(dual(t, (0, 400))[0] for t in np.arange(0, 40, 0.25)))
P.says(f"for $0.025 \\cdot 400^2 = {f:,.0f}$ dollars, and area 1 alone for ${A[0]*D**2:,.0f}", f"So $f^\\star = {f:,.0f}$", f"$g^\\star = g({q:.0f}) = {b:,.0f}$. The duality gap is ${f - b:.0f}")
P.says(f"The best bound is ${b:,.0f}, at ${q:.0f}", f"the best answers serve {s[0]:.0f} or {s[1]:.0f} MW, never 400", f"although {s[0]:.0f} MW would earn it ${q*50:.0f} - {A[0]*50**2:.0f} = {f - b:.0f}$ dollars")
for t in (4, 9.75):
    near(dual(t, (0, 400))[0], 400 * t - 2.5 * t**2)
for t in (10.25, 18):
    near(dual(t, (0, 400))[0], 4000 - 2.5 * t**2)
P.says(r"$g(\lambda) = 400\lambda - 2.5\lambda^2$ for $\lambda \le 10$, and $g(\lambda) = 4{,}000 - 2.5\lambda^2$ for $\lambda \ge 10$")
reached = [t for q2 in np.arange(0, 80, 0.25) for t in dual(q2, (0, 400))[1]]
near(max(t for t in reached if t < 200), 50)
near(min(t for t in reached if t > 200), 450)
P.says("the loads between 50 and 450 MW are the ones that no price reaches", f"at most {100*(f - b)/b:.1f}% more than the best one")
P.says(f"{'any output':12}{best:7,.1f}{best:9,.1f}{price:7.2f}", f"{'0 or 400 MW':12}{b:7,.1f}{f:9,.1f}{q:7.2f}")

# the table behind the lab
f3, b3, q3 = onoff(350)
near(f3, b3, 1e-6)
rows = [("any output", 12, dual(12), best), ("any output", 16, dual(16), best), ("0 or 400 MW", q, dual(q, (0, 400)), f), ("0 or 350 MW", q3, dual(q3, (0, 350)), f3)]
for name, t, (v, s), opt in rows:
    near(v, min(v, opt), 1e-4)
    usd = lambda z: f"${z:,.2f}" if abs(z - round(z)) > 1e-3 else f"${z:,.0f}"
    P.says(f"<td>{name}</td><td>${t:.0f}/MWh</td><td>{' or '.join(f'{z:.0f}' for z in s)} MW</td><td>{usd(v)}</td><td>{usd(opt)}</td>")

# the figure: every point of its curves lies on the Lagrangian at the best price (250 px for 540 MW, 0.1 px for a dollar)
svg = re.search(r'id="fig-best-price">(.*?)</figure>', P.raw, re.S).group(1)
curves = [np.array(re.findall(r"[ML]?([\d.]+) ([\d.]+)", d), float) for d in re.findall(r'<path class="ln ink" d="([^"]+)"', svg)]
least = lambda s, block: 0.02 * s**2 if block is None else A[0] * s**2 if s < block - 0.3 else A[0] * (s - block)**2 + A[1] * block**2
assert len(curves) == 3
for d, left, t, block, last in ((curves[0], 52, price, None, None), (curves[1], 372, q, 400, "low"), (curves[2], 372, q, 400, "high")):
    for px, py in d:
        load = (px - left) * 540 / 250
        want = least(min(load, 399) if last == "low" else max(load, 400) if last == "high" else load, block) + t * (D - load)
        near(py, 256 - (want - 2600) / 10, 0.35)
for cx, cy, load, val in ((395.1, 141, 50, b), (580.3, 141, 450, b), (237.2, 196, 400, best), (557.2, 116, 400, f)):
    left = 52 if cx < 330 else 372
    near(cx, left + load * 250 / 540, 0.06)
    near(cy, 256 - (val - 2600) / 10, 0.01)
    assert f'cx="{cx}" cy="{cy}"' in svg
P.says(f">price ${price:.0f}<", f">price ${q:.0f}<", f">${f - b:.0f}<", f"${f - b:.0f} below the optimal plan")

# the cap of Meridia: the best tax by cutting planes (exact for a piecewise linear concave function), not by the search of the cell
m, cap = mini(regions=2, weeks=1, step=12), 2.0
c, M, h, ub = whole(m)
n = len(m.cx)
tonnes = np.concatenate([np.zeros(n)] + [k.co2 for k in m.blocks])
for name, integer in (("any size", None), ("whole GW", np.arange(n))):
    opts = {} if integer is None else dict(integer=integer, mip_rel_gap=0.0, mip_abs_gap=1e-7)
    line = lambda t: (lambda r: (r.cost - t * (tonnes @ r.x), tonnes @ r.x))(lp(c + t * tonnes, M, h, ub, **opts))
    lo, hi = line(0.0), line(2000.0)
    assert lo[1] > cap > hi[1]
    for _ in range(80):
        t = (hi[0] - lo[0]) / (lo[1] - hi[1])
        new, meet = line(t), lo[0] + t * (lo[1] - cap)
        if new[0] + t * (new[1] - cap) > meet - 1e-6:
            break
        lo, hi = (new, hi) if new[1] > cap else (lo, new)
    opt = lp(*whole(m, cap=cap), **opts)
    P.says(f"{name:9}{meet:8,.1f}{opt.cost:9,.1f}{t:8.2f}")
    below, above = line(t - 0.01)[1], line(t + 0.01)[1]
    assert below > cap + 0.1 and above < cap - 0.1, (name, below, above)      # the best answer jumps across the cap
    near(meet, opt.cost - (0 if integer is None else 48.549), 2e-3)
    if integer is None:
        near(t, opt.dual[-1], 1e-3)
        w = (cap - above) / (below - above)              # a mixture of the two answers meets the cap at the optimal cost
        one, two = (lp(c + (t + e) * tonnes, M, h, ub).x for e in (-0.01, 0.01))
        mix = w * one + (1 - w) * two
        near(tonnes @ mix, cap, 1e-6)
        near(c @ mix, opt.cost, 1e-2)
        assert (M @ mix >= h - 1e-6).all()
    else:
        P.says(f"a gap of ${opt.cost - meet:.1f} million remains")

# the error analysis and the ledger
v, s = dual(8)
k = [GRID[np.argmin(a * GRID**2 - 8 * GRID)] for a in A]
P.says(f"At $\\lambda = 8$ the dual function is {v:,.0f}", f"the areas produce {k[0]:.0f} and {k[1]:.0f} MW. This costs ${A @ np.square(k):.0f} and serves only {s[0]:.0f} MW")
P.says(f"the price of the missing {D - s[0]:.0f} MW: ${A @ np.square(k):.0f} + 8 \\cdot {D - s[0]:.0f} = {v:,.0f}$", f"The best one, ${best:,.0f} at $\\lambda = {price:.0f}$")

# two feeders
x = cp.Variable(2)
bal = x[0] + x[1] >= 3
loss = cp.Problem(cp.Minimize(cp.square(x[0]) + 2 * cp.square(x[1])), [bal])
loss.solve(**TIGHT)
P.answers("p-feeders", [float(bal.dual_value), loss.value, x.value[0]])
P.says(f"$x = ({x.value[0]:.0f}, {x.value[1]:.0f})$", "lose $4 + 2 = 6$ kW")
for t in (1, 4, 7):
    near(min(3 * t + z**2 - t * z for z in np.arange(-9, 9, 0.125)) + min(2 * z**2 - t * z for z in np.arange(-9, 9, 0.125)), 3 * t - 3 * t**2 / 8, 1e-9)

# the linear program: its dual function by a solver, both programs
def supply(t, top=1e6):
    r = lp([20 - t, 35 - t], np.zeros((0, 2)), [], ub=[60, top])
    return 100 * t + r.cost


one, two = lp([20, 35], [[1, 1]], [100], ub=[60, np.inf]), lp([-100, 60], [[-1, 1], [-1, 0]], [-20, -35])
P.answers("p-lp", [supply(30), one.cost])
near(one.cost, -two.cost)
near(two.x[0], 35)
for t in (5, 20):
    near(supply(t), 100 * t)
for t in (22, 35):
    near(supply(t), 40 * t + 1200)
    near(supply(t), 100 * t - 60 * max(0, t - 20))
assert supply(36) < -1e5                                 # no lower bound: the value falls with the largest amount allowed
P.says(f"$20 \\cdot 60 + 35 \\cdot 40 = {one.cost:,.0f}$", f"At $30 this gives {supply(30):,.0f}")

# the early stop
p = np.array([65, 320])
v, (s,) = dual(15)
P.answers("p-stopped", [v])
P.says(f"${A[0]*65**2:.2f} + {A[1]*320**2:,.0f} + 15 \\cdot {D - p.sum()} = {A @ p**2 + 15*(D - p.sum()):,.2f}$", f"$g(15) = 6{{,}}000 - 2{{,}}812.50 = {v:,.2f}$", f"serves the load for ${best:,.0f}")
near(6000 - 2812.5, v)
near(GRID[np.argmin(A[0] * GRID**2 - 15 * GRID)], 75)
near(s - 75, 300)

# block sizes: the gap by enumeration and a price grid, the threshold by bisection
gaps = {B: onoff(B)[0] - onoff(B)[1] for B in range(100, 401, 10)}
assert all(v < 1e-4 for B, v in gaps.items() if B <= 350) and all(v > 0.1 for B, v in gaps.items() if B >= 360)
near(gaps[400], 250, 1e-4)
for B in (360, 380, 400):
    near(gaps[B], 0.1 * (400 - 1.125 * B)**2, 1e-3)
lo, hi = 300.0, 400.0
while hi - lo > 1e-3:
    B = (lo + hi) / 2
    lo, hi = (B, hi) if onoff(B)[0] - onoff(B)[1] < 1e-6 else (lo, B)
P.answers("p-block", [lo])
# the second cell with every block that the exercise names, and with two larger ones: cost and bound to a tenth of a dollar
first, second = (re.search(r"#%s .*?```\{\.python\}\n(.*?)\n```" % k, P.raw, re.S).group(1) for k in ("cell-primal", "cell-dual"))
assert second.count("plant = 400 ") == 1
for B in [*gaps, 450, 600]:
    page = {}
    with contextlib.redirect_stdout(io.StringIO()) as out:
        exec(first, page)
        exec(second.replace("plant = 400 ", f"plant = {B} "), page)
    said = [float(v.replace(",", "")) for v in out.getvalue().strip().split("\n")[-1].split("MW")[1].split()]
    for got, want, tol in zip(said, (onoff(B)[1], onoff(B)[0], onoff(B)[2]), (0.051, 0.051, 0.006 if gaps.get(B, 1) > 1e-4 else 0.02)):
        near(got, want, tol)
# when a price leaves no gap: plans (served, cost) at random, the price on "at least d"
rng, seen = np.random.default_rng(3), {}
for _ in range(400):
    made, spent, d = np.append(0, rng.integers(1, 12, 4)).astype(float), np.append(0, rng.integers(1, 30, 4)).astype(float), float(rng.integers(1, 9))
    if made.max() < d:
        continue
    k = min(np.flatnonzero(made >= d), key=lambda i: spent[i])
    prices = [0.0] + [(spent[i] - spent[j]) / (made[i] - made[j]) for i in range(5) for j in range(i) if made[i] != made[j]]
    L = np.array([spent + t * (d - made) for t in prices if t >= 0])                                    # the dual function has its corners at these prices
    supported, gap = (L[:, k] <= L.min(1) + 1e-9).any(), spent[k] - L.min(1).max()
    if supported and made[k] == d:
        near(gap, 0, 1e-9)
    seen[bool(supported), bool(made[k] == d)] = seen.get((bool(supported), bool(made[k] == d)), 0) + (gap > 1e-9)
assert seen[True, True] == 0 and seen[True, False] > 20 and seen[False, True] > 5                       # a plan that serves more than the load can have both
P.says("Never if a price supports the optimal plan and this plan serves exactly the load")
P.says(f"$B \\le 80/0.225 = {80/0.225:.1f}$ MW")
near(lo, 80 / 0.225, 0.05)

# a variable at zero: the derivative of the Lagrangian is not negative there and often positive, at every other variable it is zero. A third area first, then random programs over x >= 0
def slopes(c, d, M, r):
    """minimize c x + sum of d x^2 / 2 over x >= 0 with M x >= r: the optimum, the multipliers of the rows, the derivatives of the Lagrangian"""
    v = cp.Variable(len(c), nonneg=True)
    row = M @ v >= r
    cp.Problem(cp.Minimize(c @ v + d @ cp.square(v) / 2), [row]).solve(**TIGHT)
    return v.value, row.dual_value, c + d * v.value - M.T @ row.dual_value


out, tag, slope = slopes(np.array([0, 0, 20.0]), np.array([*2 * A, 0]), np.ones((1, 3)), np.array([D]))
for got, want in zip([*out, tag[0], *slope], (80, 320, 0, price, 0, 0, 20 - price)):
    near(got, want, 1e-4)
P.says("is at least zero there, and it need not be zero", f"at the price of ${price:.0f} its derivative is $20 - {price:.0f} = {20 - price:.0f}$")
zero, other = [], []
for _ in range(80):
    out, _, slope = slopes(rng.integers(0, 30, 5).astype(float), rng.integers(1, 6, 5).astype(float), rng.integers(0, 5, (3, 5)) + np.eye(3, 5), rng.integers(1, 40, 3).astype(float))
    zero += list(slope[out < 1e-5])
    other += list(slope[out > 1e-3])
assert min(zero) > -1e-5 and sum(v > 0.1 for v in zero) > 50 and len(other) > 50 and max(map(abs, other)) < 1e-4

# the line that is switched off: a solver for F = 10, the closed form on a grid, no attainment at F = 0
flow = cp.Variable()
lim = cp.square(flow) <= 100
q = cp.Problem(cp.Minimize(4000 - 20 * flow), [lim])
q.solve(**TIGHT)
P.answers("p-line", [float(lim.dual_value)])
near(q.value, 4000 - 20 * 10, 1e-4)
F = np.linspace(-400, 400, 800001)
for t in (0.05, 0.5, 1, 4):
    near((4000 - 20 * F + t * (F**2 - 100)).min(), 4000 - 100 / t - 100 * t, 1e-5)
g0 = [4000 - 100 / t for t in (1, 10, 1e3, 1e6)]
assert g0 == sorted(g0) and g0[-1] < 4000
near((4000 + (20 - 0 - 20) * F).min(), 4000)             # the multipliers (20, 0) of the two affine limits at F = 0
P.done()
