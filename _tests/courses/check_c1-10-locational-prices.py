"""Numbers of session 10. The page takes its prices from a dual with distribution factors. Here the dispatch is solved with the angles as
variables, every price is the cost of one more megawatt, and the dual is written out and solved for the range of each multiplier."""
import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import linprog

P = Page("energy-optimization/10-locational-prices")
P.text = P.text.replace("\u2011", "-")        # the names of the lines have a hyphen that does not break
LINES = [(0, 1), (0, 2), (1, 2)]
X = np.full(3, 0.001)
WIDE = 1e5
C, CAP, D, LIMIT = [10, 30, 0], [400, 400, 0], [0, 0, 300], [WIDE, 150, WIDE]


def incidence(lines, n):
    A = np.zeros((len(lines), n))
    for k, (i, j) in enumerate(lines):
        A[k, i], A[k, j] = 1, -1
    return A


def flows(p, lines=LINES, x=X):
    """flows of balanced injections from the angles (least squares, so no reference bus is chosen)"""
    A = incidence(lines, len(p))
    angle = np.linalg.lstsq(A.T @ (A / np.asarray(x)[:, None]), np.asarray(p, float), rcond=None)[0]
    f = A @ angle / x
    np.testing.assert_allclose(A.T @ f, p, atol=1e-5)
    return f


def factors(r, lines=LINES, x=X, n=3):
    H = np.zeros((len(lines), n))
    for b in range(n):
        if b != r:
            one = np.zeros(n)
            one[b], one[r] = 1, -1
            H[:, b] = flows(one, lines, x)
    return H


def dispatch(cost, cap, demand, limit, lines=LINES, x=X, losses=(), more=False):
    """least cost with outputs and angles as variables: cost, outputs, flows; None if no dispatch serves the loads.
    losses: networks without these lines get their own angles for the same outputs. more: a bus may get more than its load."""
    n, cases = len(demand), [None, *losses]
    width = n * (1 + len(cases))
    eq, rhs, ub, top = [], [], [], []
    for s, lost in enumerate(cases):
        keep = [k for k in range(len(lines)) if k != lost]
        A, w = incidence([lines[k] for k in keep], n), np.asarray(x, float)[keep]
        G = np.zeros((len(keep), width))
        G[:, n * (s + 1):n * (s + 2)] = A / w[:, None]
        B = -A.T @ G
        B[:, :n] += np.eye(n)
        (ub if more else eq).extend(-B if more else B)
        (top if more else rhs).extend(-np.asarray(demand, float) if more else demand)
        for g, k in zip(G, keep):
            ub += [g, -g]
            top += [limit[k], limit[k]]
    r = linprog(np.r_[np.asarray(cost, float), np.zeros(width - n)], A_ub=np.array(ub), b_ub=top, A_eq=np.array(eq) if eq else None, b_eq=rhs or None,
                bounds=[(0, c) for c in cap] + [(None, None)] * (width - n), method="highs")
    if r.status == 2:
        return None
    assert r.status == 0, r.message
    return r.fun, r.x[:n], incidence(lines, n) @ r.x[n:2 * n] / np.asarray(x, float)


def step(*case, bus=None, line=None, size=1.0, **kw):
    """how cost, outputs and flows change with one more megawatt of load at a bus, or of the limit of a line"""
    cost, cap, demand, limit = case[:4]
    demand2, limit2 = np.array(demand, float), np.array(limit, float)
    if bus is not None:
        demand2[bus] += size
    if line is not None:
        limit2[line] += size
    a, b = dispatch(*case, **kw), dispatch(cost, cap, demand2, limit2, *case[4:], **kw)
    return [(q - p) / size for p, q in zip(a, b)]


def prices(*case, size=1.0, **kw):
    return np.array([step(*case, bus=b, size=size, **kw)[0] for b in range(len(case[2]))])


def dual(cost, cap, demand, limit, r=2, lines=LINES, x=X):
    """the dual of the page: its value, one solution, and the smallest and largest value of every price and every line multiplier"""
    n, m, H = len(demand), len(lines), factors(r, lines, x, len(demand))
    # variables: prices (n), kappa, mu+ (m), mu- (m), nu (n)
    big = np.concatenate([np.asarray(demand, float), [0], -np.asarray(limit, float), -np.asarray(limit, float), -np.asarray(cap, float)])
    eq = np.hstack([-np.eye(n), np.ones((n, 1)), -H.T, H.T, np.zeros((n, n))])
    ub = np.hstack([np.eye(n), np.zeros((n, 1 + 2 * m)), -np.eye(n)])
    box = [(None, None)] * (n + 1) + [(0, None)] * (2 * m + n)
    best = linprog(-big, A_ub=ub, b_ub=cost, A_eq=eq, b_eq=np.zeros(n), bounds=box, method="highs")
    assert best.status == 0, best.message
    v = -best.fun
    ends = []
    for row in [np.eye(len(big))[k] for k in range(n)] + [np.eye(len(big))[n + 1 + k] - np.eye(len(big))[n + 1 + m + k] for k in range(m)]:
        pair = []
        for sign in (1, -1):
            q = linprog(sign * row, A_ub=np.vstack([ub, -big]), b_ub=np.r_[np.asarray(cost, float), -v + 1e-7 * max(1, abs(v))], A_eq=eq, b_eq=np.zeros(n), bounds=box, method="highs")
            pair.append(row @ q.x if q.status == 0 else -sign * np.inf)
        ends.append(pair)
    y = best.x
    return v, y[:n], y[n + 1:n + 1 + m], y[n + 1 + m:n + 1 + 2 * m], np.array(ends)


# ---- the opening question and the redispatch
cost, out, f = dispatch(C, CAP, D, LIMIT)
np.testing.assert_allclose(out, [150, 150, 0], atol=1e-6)
np.testing.assert_allclose(f, [0, 150, 150], atol=1e-6)
near(cost, 6000, 1e-5)
lam = prices(C, CAP, D, LIMIT)
np.testing.assert_allclose(lam, [10, 30, 50], atol=1e-6)
P.says("Each plant has 250 MW to spare", f"it is \\${lam[2]:.0f}. No single offer sets it", "each plant produces 150 of its 400 MW")
_, dP, df = step(C, CAP, D, LIMIT, bus=2)
np.testing.assert_allclose(dP, [-1, 2, 0], atol=1e-6)
np.testing.assert_allclose(df, [-1, 0, 1], atol=1e-6)
P.says(r"$\Delta P_1 = -1$ and $\Delta P_2 = 2$ MW, and the cost rises by ${2 \cdot 30 - 1 \cdot 10} = 50$ dollars")
np.testing.assert_allclose(step(C, CAP, D, LIMIT, bus=0)[1], [1, 0, 0], atol=1e-6)
np.testing.assert_allclose(step(C, CAP, D, LIMIT, bus=1)[1], [0, 1, 0], atol=1e-6)
P.says(r"The solution is $\Delta P_1 = 1$ and $\Delta P_2 = 0$. The cost rises by \$10.", r"The solution is $\Delta P_1 = 0$ and $\Delta P_2 = 1$. The cost rises by \$30.")
P.says("plant 2: 150 + 2 MW", "plant 1: 150 − 1 MW", "load: 300 + 1 MW", "1 MW to bus 1", "150 + 1 MW", "150 MW, full")
near(prices([10, 31, 0], CAP, D, LIMIT)[2] - lam[2], 2, 1e-6)              # one dollar more in the offer of plant 2
P.says("the load pays \\$2 more for each megawatt-hour")

# ---- one more megawatt of the limit
saved, dP, _ = step(C, CAP, D, LIMIT, line=1)
near(saved, -60, 1e-6)
np.testing.assert_allclose(dP, [3, -3, 0], atol=1e-6)
P.says(r"${\Delta P_1 = 3}$ and ${\Delta P_2 = -3}$ MW. Each of these 3 MW costs \$20 less", "The shadow price of the limit is \\$60 per hour for each megawatt, which is the same as \\$60/MWh. The price difference across the line is only \\$40/MWh")
share = flows([1, 0, -1])[1]
near((lam[2] - lam[0]) / share, 60, 1e-6)
P.says(r"${40 / \tfrac23 = 60}$ dollars")

# ---- the dual: its value is the least cost, its prices are those of one more megawatt, and when they are unique
v, l, up, down, ends = dual(C, CAP, D, LIMIT)
near(v, cost, 1e-4)
np.testing.assert_allclose(ends, [[10, 10], [30, 30], [50, 50], [0, 0], [60, 60], [0, 0]], atol=1e-3)
P.says(r"So $\mu_{13} = 60$ and $\lambda_3 = 50$", r"$10 = \lambda_3 - \tfrac23 \mu_{13}$ and $30 = \lambda_3 - \tfrac13 \mu_{13}$")
for limit in (101, 130, 170, 199):
    np.testing.assert_allclose(dual(C, CAP, D, [WIDE, limit, WIDE])[4], ends, atol=1e-3)
    a, b, _ = dispatch(C, CAP, D, [WIDE, limit, WIDE])[1]
    assert 0 < a < 400 and 0 < b < 400
    np.testing.assert_allclose([a, b], [3 * limit - 300, 600 - 3 * limit], atol=1e-6)
np.testing.assert_allclose(dual(C, CAP, D, [WIDE, 210, WIDE])[4], [[10, 10], [10, 10], [10, 10], [0, 0], [0, 0], [0, 0]], atol=1e-3)
at200 = dual(C, CAP, D, [WIDE, 200, WIDE])[4]
np.testing.assert_allclose(at200[[1, 2, 4]], [[10, 30], [10, 50], [0, 60]], atol=1e-2)
P.says("Every shadow price from 0 to 60 then solves the dual, and the price at bus 3 can be anything from \\$10 to \\$50")
at100 = dual(C, CAP, D, [WIDE, 100, WIDE])[4]
assert at100[2, 1] > 1000 and at100[2, 0] < 51
assert dispatch(C, CAP, D, [WIDE, 99.9, WIDE]) is None and dispatch(C, CAP, D, [WIDE, 100, WIDE]) is not None
P.says("Below 100 MW no dispatch serves the load. At exactly 100 and 200 MW the prices are not unique.")

# ---- one full line in the triangle with equal lines: third price, direction and shadow price, in random cases
rng = np.random.default_rng(10)
seen = 0
for _ in range(200):
    c, d = rng.integers(5, 80, 3).astype(float), rng.integers(50, 300, 3).astype(float)
    width = np.full(3, WIDE)
    k = int(rng.integers(3))
    width[k] = float(rng.integers(20, 120))
    ans = dispatch(c, [900] * 3, d, width)
    if ans is None or abs(abs(ans[2][k]) - width[k]) > 1e-6:
        continue
    _, l, up, down, e = dual(c, [900] * 3, d, width)
    if np.abs(e[:, 1] - e[:, 0]).max() > 1e-3 or up[k] + down[k] < 1e-6:
        continue
    i, j = LINES[k] if ans[2][k] > 0 else LINES[k][::-1]
    third = 3 - i - j
    near(l[i], l.min(), 1e-6)
    near(l[j], l.max(), 1e-6)
    near(l[third], (l[i] + l[j]) / 2, 1e-6)
    near(up[k] + down[k], 1.5 * (l[j] - l[i]), 1e-6)
    seen += 1
assert seen > 40, seen

# ---- payments, and the identity of the rent in random networks: any reference bus, limits against the reference direction too
pays, gets = lam[2] * 300, lam[:2] * out[:2]
P.says(f"| The load at bus 3 pays | 300 | {lam[2]:.0f} | {pays:,.0f} |", f"| Plant 1 receives | 150 | {lam[0]:.0f} | {gets[0]:,.0f} |", f"| Plant 2 receives | 150 | {lam[1]:.0f} | {gets[1]:,.0f} |",
       f"| Congestion rent | | | {pays - gets.sum():,.0f} |")
free = dispatch(C, CAP, D, [WIDE] * 3)[0]
P.says(f"Without the limit the load would pay \\${free:,.0f}. The limit adds \\${cost - free:,.0f} to the cost of production and \\${pays - free:,.0f} to the load's bill.")
near(150 * 60, pays - gets.sum(), 1e-4)
near(150 * 40 + 150 * 20 + 0 * 20, pays - gets.sum(), 1e-4)
part = [f[k] * (lam[j] - lam[i]) for k, (i, j) in enumerate(LINES)]             # the discussion: line by line, from the dispatch and its prices
near(part[0], 0, 1e-4), near(f[0], 0, 1e-6), near(sum(part), pays - gets.sum(), 1e-4)
P.says(f"Line 1-3 gives $150 \\cdot {lam[2] - lam[0]:.0f} = {part[1]:,.0f}$ dollars per hour, line 2-3 gives $150 \\cdot {lam[2] - lam[1]:.0f} = {part[2]:,.0f}$, and line 1-2 carries nothing",
       f"Together they make up the rent of ${sum(part):,.0f}")
against = 0
for _ in range(60):
    n = int(rng.integers(3, 7))
    ls = [(int(rng.integers(0, b)), b) for b in range(1, n)] + [tuple(int(q) for q in rng.choice(n, 2, replace=False)) for _ in range(int(rng.integers(1, 5)))]
    xs, c = rng.uniform(0.2, 3, len(ls)), rng.uniform(5, 90, n)
    cap, d, width = rng.uniform(0, 300, n), rng.uniform(0, 120, n), rng.uniform(15, 150, len(ls))
    ans = dispatch(c, cap, d, width, ls, xs)
    if ans is None:
        continue
    rent = None
    for r in (0, n - 1):
        v, l, up, down, e = dual(c, cap, d, width, r, ls, xs)
        near(v, ans[0], 1e-3)
        np.testing.assert_allclose(l, l[r] - (up - down) @ factors(r, ls, xs, n), atol=1e-6)
        near(l @ (d - ans[1]), (up + down) @ width, 1e-2)
        near(l @ (d - ans[1]), sum(q * (l[j] - l[i]) for q, (i, j) in zip(ans[2], ls)), 1e-2)
        assert (up + down) @ width > -1e-6
        against += int((down > 1e-6).any())
assert against > 3

# ---- the table behind the lab
for limit in (110, 150, 190):
    a = dispatch(C, CAP, D, [WIDE, limit, WIDE])[1]
    q = prices(C, CAP, D, [WIDE, limit, WIDE])
    P.says(f"<td>{limit} MW</td><td>" + ", ".join(f"${z:.0f}" for z in q) + f"</td><td>${300 * q[2]:,.0f}</td><td>${q[:2] @ a[:2]:,.0f}</td><td>${300 * q[2] - q[:2] @ a[:2]:,.0f}</td>")
np.testing.assert_allclose(prices(C, CAP, D, [WIDE, 210, WIDE]), 10, atol=1e-6)
P.says("<td>210 MW and more</td><td>$10, $10, $10</td><td>$3,000</td><td>$3,000</td><td>$0</td>")
P.says("In the lab the load pays \\$50/MWh at every limit from 110 to 190 MW")

# ---- the printed output of the cells
for b in range(3):
    P.says(f"bus {b + 1}: {lam[b]:.0f} $/MWh, +1 MW: +{lam[b]:.0f} $")
P.says(f"limit: price {-saved:.0f}, +1 MW: {saved:.0f} $")
bus, grid = load("island_buses"), load("island_lines")
names = list(bus["bus"])
IL, IX, LIM = [(names.index(a), names.index(b)) for a, b in zip(grid["from"], grid["to"])], grid["x"] / 100, grid["limit"].astype(float)
island = (bus["cost"], bus["pmax"], bus["load"], LIM, IL, IX)
q = prices(*island)
for name, z in zip(names, q):
    P.says(f"{z:.2f} +{z:.2f} {name}")
mu = np.array([-step(*island, line=k)[0] for k in range(len(IL))])
full = np.flatnonzero(np.abs(mu) > 0.01)
assert len(full) == 1
i, j = IL[full[0]]
P.says(f"limit: price {mu[full[0]]:.0f}, {names[i]} - {names[j]}")
rent = q @ (bus["load"] - dispatch(*island)[1])
near(rent, mu[full[0]] * LIM[full[0]], 1e-2)
P.says(f"rent {rent:,.0f} $ per hour", "its load of 600 MW")
near(bus["load"].sum(), 600)
turned = [(b, a) if k == full[0] else (a, b) for k, (a, b) in enumerate(IL)]      # the full line drawn the other way: its multiplier changes the sign, the rent does not
_, _, up, down, _ = dual(island[0], island[1], island[2], LIM, names.index("Old Town"), turned, IX)
near((up - down) @ LIM, -rent, 1e-2), near(np.abs(up - down) @ LIM, rent, 1e-2)
P.says("np.abs(mu) @ limit", "price {abs(mu[row]):.0f}")
one = np.zeros(6)                                                  # the note on the share of the line
one[i], one[j] = 1, -1
near(q[j] - q[i], mu[full[0]] * flows(one, IL, IX)[full[0]], 1e-4)
assert flows(one, IL, IX)[full[0]] < 1


def at(level, size=0.5):
    d = bus["load"] / bus["load"].sum() * level
    return prices(bus["cost"], bus["pmax"], d, LIM, IL, IX, size=size)


levels = np.arange(300, 761, 10)
curve = np.array([at(level + 5) for level in levels])
for name in ("Old Town", "Airport", "Harbor", "North Point"):
    P.says(f'"{name}":[' + ",".join(f"{z:g}" for z in curve[:, names.index(name)].round(2)) + "]")
P.says(f"highest price: ${curve.max():.0f}/MWh highest offer: ${bus['cost'].max():.0f}/MWh", "a bus reaches \\$355/MWh, while the highest offer is \\$100")
near(curve.max(), 355, 1e-3)
d750 = bus["load"] / 600 * 750
_, dP, _ = step(bus["cost"], bus["pmax"], d750, LIM, IL, IX, bus=names.index("Old Town"), size=0.5)
moved = {p: round(float(z), 3) for p, z in zip(bus["plant"] if "plant" in bus else names, dP) if abs(z) > 1e-6}
assert sorted(moved.values()) == [-3.5, -0.5, 5.0], moved
near(5 * 100 - 3.5 * 40 - 0.5 * 10, 355)
f750 = dispatch(bus["cost"], bus["pmax"], d750, LIM, IL, IX)[2]
assert [tuple(names[b] for b in IL[k]) for k in np.flatnonzero(np.abs(np.abs(f750) - LIM) < 1e-6)] == [("North Point", "Old Town"), ("Mill", "Old Town")]
P.says("At 750 MW the lines from North Point and from Mill to Old Town are both full", "takes 5 MW more from Peaker, 3.5 MW less from Mid and 0.5 MW less from Base")

# ---- the loss of one line
P.says("| None | 0 | 150 | 150 |")
assert dispatch(C, CAP, D, LIMIT, losses=(2,)) is None and dispatch(C, CAP, D, LIMIT, losses=(0, 1)) is not None      # it is the loss of line 2-3 that no dispatch survives
P.says("For this triangle it has no solution: without line 2-3 all 300 MW must flow over line 1-3")
for lost, name in enumerate(("1-2", "1-3", "2-3")):
    keep = [k for k in range(3) if k != lost]
    g = flows([150, 150, -300], [LINES[k] for k in keep], X[keep])
    cells = ["", "", ""]
    for k, z in zip(keep, g):
        cells[k] = f"{z:.0f}".replace("-", "−")
    P.says(f"| Line {name} | " + " | ".join(cells) + " |")
P.says("line 1-3 would carry twice its limit")

# ---- the assistant's answer
P.says(r"\$6,000 on line 1-3 and \$3,000 on line 2-3", r"$150 \cdot 60 = 9{,}000$ dollars", "The cost falls by \\$60, not by \\$40")

# ---- exercises
W12 = [50, WIDE, WIDE]
cost, out, f = dispatch(C, CAP, D, W12)
q, saved = prices(C, CAP, D, W12), step(C, CAP, D, W12, line=0)
rent = 300 * q[2] - q[:2] @ out[:2]
P.answers("p-line12", [cost, q[2], -saved[0], rent])
np.testing.assert_allclose(out[:2], [225, 75], atol=1e-6)
np.testing.assert_allclose(f, [50, 175, 125], atol=1e-6)
np.testing.assert_allclose(q[:2], [10, 30], atol=1e-6)
np.testing.assert_allclose(step(C, CAP, D, W12, bus=2)[1][:2], [0.5, 0.5], atol=1e-6)
np.testing.assert_allclose(saved[1][:2], [1.5, -1.5], atol=1e-6)
near(50 * (q[1] - q[0]) + 175 * (q[2] - q[0]) + 125 * (q[2] - q[1]), rent, 1e-4)
P.says("Lines 1-2, 1-3 and 2-3 carry 50, 175 and 125 MW", "= 1{,}000 + 1{,}750 - 1{,}250 = 1{,}500$", "Line 2-3 carries 125 MW from a price of \\$30 to a price of \\$20", "1.5 MW move to the cheaper plant and save \\$30")


def full_line(p):
    """tries every line and direction: the multiplier that fits all three prices, if there is one"""
    fits, H = [], factors(2)
    for k in range(3):
        m = np.linalg.lstsq(np.c_[np.ones(3), -H[k]], np.array(p, float), rcond=None)[0]
        if np.allclose(m[0] - H[k] * m[1], p, atol=1e-6):
            fits.append((k, m[1]))
    return fits


(ka, ma), = full_line([20, 35, 50])
(kb, mb), = full_line([40, 10, 25])
P.answers("p-which", [abs(ma), abs(mb)])
assert ka == 1 and ma > 0 and kb == 0 and mb < 0 and full_line([10, 30, 35]) == []
P.says(r"$\mu_{12} = -45$", "The average of \\$10 and \\$35 is \\$22.50, not \\$30")

SEC = [200, 320, 320]
cost, out, f = dispatch(C, CAP, D, SEC, losses=(0, 1, 2))
open_, qs = dispatch(C, CAP, D, SEC), prices(C, CAP, D, SEC, losses=(0, 1, 2))
P.answers("p-secure", [out[0], cost - open_[0], qs[2]])
np.testing.assert_allclose(qs, [10, 30, 30], atol=1e-6)
np.testing.assert_allclose(open_[1][:2], [300, 0], atol=1e-6)
P.says(f"200 and 100 MW for \\${cost:,.0f} per hour", "the flows are " + f"{f[0]:.0f}, {f[1]:.0f} and {f[2]:.0f} MW", f"for \\${open_[0]:,.0f}, so security costs \\$2,000 per hour")
for a in range(0, 301):                                                 # the constraints as written on the page allow the same outputs
    b = 300 - a
    page = abs(a - b) / 3 <= 200 and (2 * a + b) / 3 <= 320 and (a + 2 * b) / 3 <= 320 and a <= 200 and b <= 200 and a + b <= 320
    true = all((np.abs(flows([a, b, -300], [LINES[k] for k in keep], X[keep])) <= np.array(SEC)[keep] + 1e-9).all() for keep in ([0, 1, 2], [1, 2], [0, 2], [0, 1]))
    assert page == true
    near.count += 1

SIGN = ([0, 20, 50], [0, 400, 400], [60, 0, 300], [WIDE, 60, WIDE])
cost, out, f = dispatch(*SIGN)
q = prices(*SIGN)
P.answers("p-sign", [cost, q[0]])
np.testing.assert_allclose(out[1:], [300, 60], atol=1e-6)
np.testing.assert_allclose(step(*SIGN, bus=0)[1][1:], [2, -1], atol=1e-6)
loose = dispatch(*SIGN, more=True)
near(loose[0], 8500, 1e-5)
np.testing.assert_allclose(loose[1][1:], [400, 10], atol=1e-5)
near(-(incidence(LINES, 3).T @ loose[2])[0], 110, 1e-4)                    # what arrives at bus 1
near(step(*SIGN, bus=0, more=True)[0], 0, 1e-6)
P.says("reports a cost of \\$8,500 per hour", "It sends 110 MW to bus 1, where 60 MW are used, runs plant 2 at 400 MW and plant 3 at 10 MW", "$8{,}000 + 500 = 8{,}500$", "The other 50 MW have nowhere to go")
near(dispatch(C, CAP, [0, 0, 301], LIMIT)[0], 6050, 1e-5)
P.says("The cost rises from \\$6,000 to \\$6,050")

near(flows([225, 0, -225])[1], 150, 1e-6)
P.answers("p-rights", [300 * 50 - 225 * 40])
P.says(r"$\tfrac23 \cdot 225 = 150$ MW", r"$225 \cdot 40 = 9{,}000$ dollars, the whole rent", r"$15{,}000 - 9{,}000 = 6{,}000$")
P.done()
