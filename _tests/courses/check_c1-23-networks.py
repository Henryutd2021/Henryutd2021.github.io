"""Numbers of session 23. The page divides the power by fixed shares and decides with a mixed-integer program. Here every hour is a linear program in the
outputs and the angles, once with the new line and once without it, and the best plan is found by trying every limit."""
from itertools import combinations

import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import linprog
from scipy.sparse import bmat, coo_matrix, csr_matrix, eye, kron

P = Page("energy-optimization/23-networks")
P.text = P.text.replace("\u2011", "-")        # the names of the lines have a hyphen that does not break
LOADS, HOURS = np.array([600.0, 300, 150]), np.array([1000.0, 4000, 3760])


def hour(demand, limit=None, x_new=1.0, room=(300, 300), x_old=(1.0, 1.0), cost=(10, 30), wide=None, bus2=0.0, bus1=0.0):
    """least cost of one hour: cost, plant 1, plant 3, flow on the direct line, flow on the first line of the old path.
    Variables: plant 1, plant 3, angle at bus 1, angle at bus 2; the angle at bus 3 is zero. limit None: the direct line is not there.
    wide: a bound on the angle at bus 1, which a big-M leaves in the model when the line is not built"""
    first, second = np.array([0, 0, 1, -1]) / x_old[0], np.array([0, 0, 0, 1]) / x_old[1]
    direct = np.array([0, 0, 1, 0]) / x_new * (limit is not None)
    eq = [np.array([1, 0, 0, 0]) - first - direct, first - second, np.array([0, 1, 0, 0]) + second + direct]
    ub, top = [first, -first, second, -second], [room[0], room[0], room[1], room[1]]
    if limit is not None:
        ub, top = ub + [direct, -direct], top + [limit, limit]
    if wide is not None:
        ub, top = ub + [np.array([0, 0, 1, 0]), np.array([0, 0, -1, 0])], top + [wide, wide]
    r = linprog([*cost, 0, 0], A_ub=np.array(ub), b_ub=top, A_eq=np.array(eq), b_eq=[bus1, bus2, demand], bounds=[(0, None)] * 2 + [(None, None)] * 2, method="highs")
    assert r.status == 0, r.message
    return r.fun, r.x[0], r.x[1], direct @ r.x, first @ r.x


FREE = 10 * LOADS @ HOURS


def congestion(limit=None, **kw):
    """what the year costs above plant 1 for every megawatt-hour, in $"""
    return sum(h * hour(d, limit, **kw)[0] for d, h in zip(LOADS, HOURS)) - FREE


# ---- one megawatt from bus 1 to bus 3, the reference bus: the power transfer distribution factors of bus 1
np.testing.assert_allclose(hour(1, 1000)[1:], [1, 0, 2 / 3, 1 / 3], atol=1e-9)
P.says("With bus 3 as the reference bus, these shares are the power transfer distribution factors of the lines for bus 1")

# ---- one hour with 300 MW
NONE = hour(300)
P.says("| none | 300 | 0 | | 300 | 3,000 |", "the hour costs $300 \\cdot 10 = 3{,}000$ dollars")
np.testing.assert_allclose(NONE, [3000, 300, 0, 0, 300], atol=1e-6)
for limit in (100, 150, 200, 250):
    c, p1, p3, direct, path = hour(300, limit)
    P.says(f"| {limit} | {p1:.0f} | {abs(p3):.0f} | {direct:.0f} | {path:.0f} | {c:,.0f} |")
c, p1, p3, direct, path = hour(300, 100)
P.says(f"Plant 1 produces {p1:.0f} MW and cannot produce more", f"carries the other {path:.0f} MW. Each of its lines has room for {300 - path:.0f} MW more", f"= {c:,.0f}$ dollars, twice the cost")
near(c, 2 * NONE[0], 1e-6)
one = hour(300, 101)
near(one[1] - p1, 1.5, 1e-6)
near(c - one[0], 30, 1e-6)
P.says("lets plant 1 replace 1.5 MW of plant 3's output", "= 30$ dollars per hour, the shadow price", f"takes {NONE[4] - path:.0f} MW off the old path and carries only {direct:.0f} MW itself")
P.says("No direct line: $3,000 per hour", "A direct line of 100 MW: $6,000 per hour", "plant 1: 150 MW", "plant 3: 150 MW", "100 MW, full", "300 MW, full")

# ---- when a line does harm: random costs, loads, limits and reactances, with an old path of two unequal lines
rng = np.random.default_rng(23)
harm = kind = 0
for _ in range(400):
    c1, more = rng.uniform(5, 40), rng.uniform(1, 60)
    x, xd, room, demand = rng.uniform(0.2, 3, 2), rng.uniform(0.2, 4), rng.uniform(50, 400, 2), rng.uniform(50, 600)
    g = min(demand, room.min())
    edge = x.sum() / (x.sum() + xd) * g
    limit = edge * rng.choice([rng.uniform(0, 0.99), rng.uniform(1.01, 2)])
    a, b = hour(demand, None, room=room, x_old=x, cost=(c1, c1 + more))[0], hour(demand, limit, x_new=xd, room=room, x_old=x, cost=(c1, c1 + more))[0]
    assert (b > a + 1e-6) == (limit < edge), (limit, edge, a, b)
    harm += int(limit < edge)
    kind += int(demand > room.min())
assert 100 < harm < 300 and 50 < kind < 350
P.says(r"\tfrac23 \cdot 300 = 200$ MW. Below this limit the line raises the cost")

# ---- a larger network: a line that is too small for today's dispatch and still lowers the cost. Four equal lines in a ring, the load of 200 MW at bus 1,
#      a plant for $10 at bus 3 and one for $30 at bus 2, 110 MW of room on line 3-1; the new line runs from bus 2 to bus 1
def ring(limit=None, today=None):
    """cost, plant at bus 3, plant at bus 2, flow on the new line; today: outputs that are given, without any limit of a line"""
    ends = [(3, 1), (0, 1), (2, 3), (0, 2)] + [(2, 1)] * (limit is not None)
    A = np.array([[(b == i) - (b == j) for b in range(4)] for i, j in ends], float)
    F, room = np.hstack([np.zeros((len(ends), 2)), A]), np.r_[110, [1e4] * 3, [limit] * (limit is not None)] + 1e4 * (today is not None)
    make = np.array([[0, 0], [0, 0], [0, 1], [1, 0]])                        # which bus each plant feeds
    box = [(0, 400)] * 2 if today is None else [(p, p) for p in today]
    r = linprog([10, 30, 0, 0, 0, 0], A_ub=np.vstack([F, -F]), b_ub=np.r_[room, room], A_eq=np.hstack([make, -A.T @ A]), b_eq=[0, 200, 0, 0], bounds=box + [(0, 0)] + [(None, None)] * 3, method="highs")
    assert r.status == 0, r.message
    return r.fun, r.x[0], r.x[1], F[-1] @ r.x


before, after = ring(), ring(75)
np.testing.assert_allclose(before[:3], [5200, 40, 160], atol=1e-6)
np.testing.assert_allclose(after, [2800, 160, 40, 60], atol=1e-6)
near(ring(75, before[1:3])[3], 90, 1e-6)
P.says("So a line that is too small for today's dispatch can still lower the cost", "In a larger network neither half of the rule is certain")

# ---- no line and a line of 0 MW, the midpoint, and the smallest valid M
near(hour(300, 0)[1], 0, 1e-6)
P.says("plant 1 can send nothing", "the direct line would take 200 of the 300 MW")
near(hour(300, 1e5)[3], 200, 1e-6)
near((0 + 200) / 2, 100)
near((300 + 100) / 2, 200)
assert abs(100 * 1 - 200 * 2) > 1             # the angle between bus 1 and bus 3 over the two paths, at the midpoint
top = linprog([-1, 0], A_ub=[[1, -1], [-1, 1], [0, 1], [0, -1]], b_ub=[300] * 4, bounds=[(None, None)] * 2, method="highs")
near(-top.fun, 600, 1e-6)
near(hour(600, None, wide=300)[4], 150, 1e-6)
assert hour(600, None, wide=599)[1] < 300 - 1e-6 and abs(hour(600, None, wide=600)[1] - 300) < 1e-6
P.says(r"$M = 600\ \text{MW}$ is valid, and no smaller number is", r"With $M = 300\ \text{MW}$, the old path could carry only 150 MW")
for _ in range(60):                                                # the bound of any path of old lines, in random networks
    n = int(rng.integers(3, 7))
    ends = [(int(rng.integers(0, b)), b) for b in range(1, n)] + [tuple(int(q) for q in rng.choice(n, 2, replace=False)) for _ in range(3)]
    x, room = rng.uniform(0.2, 3, len(ends)), rng.uniform(20, 200, len(ends))
    A = np.array([[(b == i) - (b == j) for b in range(n)] for i, j in ends]) / x[:, None]
    i, j = (int(q) for q in rng.choice(n, 2, replace=False))
    far = -linprog(-(np.eye(n)[i] - np.eye(n)[j]), A_ub=np.vstack([A, -A]), b_ub=np.r_[room, room], A_eq=[np.eye(n)[0]], b_eq=[0], bounds=[(None, None)] * n, method="highs").fun
    reach = np.full(n, np.inf)
    reach[i] = 0
    for _ in range(n):
        for (a, b), w in zip(ends, x * room):
            reach[a], reach[b] = min(reach[a], reach[b] + w), min(reach[b], reach[a] + w)
    assert far <= reach[j] + 1e-6

# ---- the year
near(LOADS @ HOURS, 2364000)
near(HOURS.sum(), 8760)
P.says("| Load, MW | 600 | 300 | 150 |", "| Hours of the year | 1,000 | 4,000 | 3,760 |", f"plant 1 would produce all {LOADS @ HOURS:,.0f} MWh, for \\${FREE / 1e6:.2f} million")
no_line = congestion()
near(no_line, 6e6, 1e-3)
energy = sum(h * hour(d)[2] for d, h in zip(LOADS, HOURS))
P.says(f"| none | {energy:,.0f} | {no_line / 1e6:.1f} | 0 | {no_line / 1e6:.1f} |")
W = {k: congestion(k) for k in range(0, 601, 5)}
for limit in (100, 200, 300, 400):
    energy = sum(h * hour(d, limit)[2] for d, h in zip(LOADS, HOURS))
    near(20 * energy, W[limit], 1e-3)
    left = "0" if abs(W[limit]) < 1 else f"{W[limit] / 1e6:.1f}"
    P.says(f"| {limit} | {energy:,.0f} | {left} | {limit * 8000 / 1e6:.1f} | {(W[limit] + limit * 8000) / 1e6:.1f} |")
bends = [k for k in range(5, 600, 5) if abs(W[k + 5] - 2 * W[k] + W[k - 5]) > 1]
assert bends == [100, 200, 400], bends
near(W[0] / 1e6, 47.28, 1e-6)
rate = {k: congestion(k) - congestion(k + 1) for k in (50, 99, 100, 150, 199, 200, 250, 350, 399, 400, 450)}
for limit in (50, 150, 250, 350, 450):
    left = "0" if abs(W[limit]) < 1 else f"{W[limit] / 1e6:.1f}"
    P.says(f"<tr><td>{limit} MW</td><td>{left}</td><td>{limit * 8000 / 1e6:.1f}</td><td>{(W[limit] + limit * 8000) / 1e6:.1f}</td><td>" + (f"${rate[limit]:,.0f} a year" if rate[limit] > 1 else "$0") + "</td>")
P.says(r"at most $\tfrac32 K$ with it")

# ---- the plan: every limit from 10 to 600 MW against no line
for price in (8000, 12000, 14000, 16000):
    best = min(range(10, 601, 10), key=lambda k: W[k] + price * k)
    total = W[best] + price * best
    if total > no_line:
        best, total = 0, no_line
    P.says(f"{best:3.0f} MW, {total / 1e6:.1f} M$ at ${price:,} per MW".strip())
held = sum(h * hour(d, None, wide=300)[0] for d, h in zip(LOADS, HOURS)) - FREE        # no line, with M = 300 left in the model
near(held / 1e6, 21, 1e-6)
assert min(range(10, 601, 10), key=lambda k: W[k] + 16000 * k) == 400 and W[400] + 6.4e6 < held
P.says("builds 400 MW, for 6.4 million dollars instead of 6.0", "limits the old path to 150 MW")

# ---- one more megawatt and the whole line
P.says(r"\$22.5 million, which is 150 times \$150,000", r"\$13.5 million with 150 MW and \$6.0 million without the line", r"with a congestion cost of \$47.28 million")
near(150 * rate[150] / 1e6, 22.5, 1e-6)
near((W[150] - no_line) / 1e6, 7.5, 1e-6)
P.says("The line costs the town \\$7.5 million a year, even before its own cost is counted")
for limit in (150, 250, 350, 450):
    saved = [hour(d, limit)[0] - hour(d, limit + 1)[0] for d in LOADS]
    assert all(abs(z) < 1e-6 or abs(z - 30) < 1e-6 for z in saved)
    full = sum(h for z, h in zip(saved, HOURS) if z > 1)
    whole = (no_line - W[limit]) / 1e6
    left = "0" if abs(W[limit]) < 1 else f"{W[limit] / 1e6:.1f}"
    P.says(f"| {limit} | {full:,.0f} | {abs(rate[limit]):,.0f} | {left} | " + ("−" if whole < 0 else "") + f"{abs(whole):.1f} |")
    P.says(f"{abs(rate[limit]):7,.0f} $, checked {abs(rate[limit]):7,.0f} $ at {limit} MW {whole:+.1f} M$ for the whole line")
for price in (8000, 16000):                                        # the rule of the last megawatt stops at 400 MW for both
    assert rate[399] > price > rate[400] + 1 and rate[199] > price and rate[99] > price
P.says("finds 400 MW at \\$8,000 per megawatt and also at \\$16,000")

# ---- the three options
NEED = lambda r: congestion(room=(300 + r, 300 + r))
near(congestion(room=(400, 300)), no_line, 1e-3)                    # more room on one of the two lines
near(congestion(room=(300, 400)), no_line, 1e-3)
best = min(range(0, 401, 10), key=lambda r: NEED(r) + 2 * 8000 * r)
assert best == 300 and abs(NEED(300)) < 1
P.says(f"| Old path | 300 MW on each line | {2 * 8000 * 300 / 1e6:.1f} | 0 | {(no_line - 4.8e6) / 1e6:.1f} | {no_line / 600:,.0f} |")
for price in (9900, 10100):
    assert min(range(0, 401, 10), key=lambda r: NEED(r) + 2 * price * r) == (300 if price < 10000 else 0)
P.says(f"| Direct line | 400 MW | 3.2 | 0 | {(no_line - 3.2e6) / 1e6:.1f} | {no_line / 400:,.0f} |")
worth = 30 - 10 / 0.85
P.says(f"= {worth:.2f}$ dollars", f"| Battery | none | 0 | 6.0 | 0 | at most {1000 * worth:,.0f} |")
assert 1000 * worth < 124000 / 5

# ---- the seven missing lines of the island, with own matrices: value, best limit and its range over all optimal plans
bus, grid = load("island_buses"), load("island_lines")
names = list(bus["bus"])
OLD = [(names.index(a), names.index(b)) for a, b in zip(grid["from"], grid["to"])]
level, count = np.unique(np.round(0.75 * load("island_2025")["load"] / 10) * 10, return_counts=True)
near(level.max(), 750)
near(count.sum(), 8760)
T, need = len(level), np.outer(level, bus["load"] / bus["load"].sum()).ravel()         # hour by hour, six buses each
near(grid["x"].max(), 0.2)
assert (grid["x"] == 0.2).sum() > 1


def island(new=None, price=8000.0, free=False):
    """cost of the year in $, the limit of the new line, its smallest and largest value among the optimal plans, and the sum of its shadow prices"""
    ends = OLD + ([new] if new else [])
    x = np.r_[grid["x"], [0.2] * bool(new)] / 100
    A = np.array([[(b == i) - (b == j) for b in range(6)] for i, j in ends], float)
    F = kron(eye(T), csr_matrix(A / x[:, None]))                    # flows from the angles
    B = kron(eye(T), csr_matrix(A.T @ (A / x[:, None])))
    m, n = len(ends), 6 * T
    limits = np.tile(np.r_[grid["limit"].astype(float), [0.0 if not free else 1e6] * bool(new)], T)
    size = coo_matrix((np.ones(T), (np.arange(T) * m + 8, np.zeros(T))), shape=(m * T, 1)) if new else coo_matrix((m * T, 1))
    empty = csr_matrix((m * T, n))
    ub = bmat([[empty, F, -size], [empty, -F, -size]], format="csr")
    eq = bmat([[eye(n), -B, csr_matrix((n, 1))]], format="csr")
    cost = np.r_[np.outer(count, bus["cost"]).ravel(), np.zeros(n), 0.0 if free or not new else price]
    box = [(0, c) for _ in range(T) for c in bus["pmax"]] + [(0, 0) if k % 6 == 0 else (None, None) for k in range(n)] + [(0, None if new and not free else 0)]
    r = linprog(cost, A_ub=ub, b_ub=np.r_[limits, limits], A_eq=eq, b_eq=need, bounds=box, method="highs")
    assert r.status == 0, r.message
    if not new or free:
        return r.fun
    span = []
    for sign in (1, -1):
        goal = np.zeros(2 * n + 1)
        goal[-1] = sign
        q = linprog(goal, A_ub=bmat([[ub], [csr_matrix(cost)]], format="csr"), b_ub=np.r_[limits, limits, r.fun + 1.0], A_eq=eq, b_eq=need, bounds=box, method="highs")
        assert q.status == 0
        span.append(q.x[-1])
    rows = [k for k in range(2 * m * T) if k % m == 8]
    return r.fun, r.x[-1], span, -r.ineqlin.marginals[rows].sum()


alone = island()
missing = [(i, j) for i, j in combinations(range(6), 2) if (i, j) not in OLD and (j, i) not in OLD]
assert len(missing) == 7
bad = []
for i, j in missing:
    cost, size, span, price = island((i, j))
    assert round(span[0]) == round(size) == round(span[1]), (names[i], names[j], span, size)
    near(price, 8000, 1e-3)
    P.says(f"{(alone - cost) / 1e6:+.2f} M$, {size:3.0f} MW, {names[i]} - {names[j]}")
    if cost > alone:
        bad.append((names[i], names[j]))
        assert island((i, j), free=True) > alone + 1e5                # it does harm at every size, even without a limit and free of charge
assert len(bad) == 3 and ("Mill", "Lake") in bad
P.says("Three of seven do harm", "costs the island 1.9 million dollars a year at its best limit", "Three of the seven missing lines of the island do so at every size", "returns to the island of sessions 9 and 10, now with a peak load of 750 MW")

# ---- the assistant's answer and the ledger line
near(hour(300, 201)[3], 200, 1e-6)
P.says("two thirds of 300 MW are 200 MW, twice the limit. Plant 1 can produce only 150 MW. Plant 3 produces the other 150 MW, and the cost is \\$6,000 per hour")
P.says("this adds up to 150,000 at 150 MW and 30,000 at 250 MW", "below 200 MW the town pays more than with no line at all")

# ---- exercises
c, p1, p3, direct, path = hour(300, 120)
q = [hour(300, 120, bus1=1)[0] - c, hour(300, 120, bus2=1)[0] - c, hour(301, 120)[0] - c]        # one more megawatt of load at each bus
P.answers("p-120", [p1, c, q[1]])
np.testing.assert_allclose(q, [10, 20, 30], atol=1e-6)
P.says(f"The direct line carries {direct:.0f} MW and the old path {path:.0f} MW")
for d in (100, 179, 181, 250, 500):
    assert (hour(d, 120)[0] > hour(d)[0] + 1e-6) == (d > 180)

B = {k: congestion(k, x_new=2.0) for k in range(0, 601, 5)}
best = min(range(5, 601, 5), key=lambda k: B[k] + 10000 * k)
P.answers("p-two", [600 / 2, best, (B[best] + 10000 * best) / 1e6])
near(top.fun, -600, 1e-6)
assert min((B[k] - B[k + 5]) / 5 for k in range(0, 300, 5)) > 40000 - 1e-3 and abs(B[300]) < 1 and best * 10000 < 3.2e6 < no_line
np.testing.assert_allclose(hour(600, 300, x_new=2.0)[1:], [600, 0, 300, 300], atol=1e-6)
np.testing.assert_allclose(hour(600, 400)[1:], [600, 0, 400, 200], atol=1e-6)

freight = lambda d, k: 10 * min(d, 300 + k) + 30 * max(0, d - 300 - k)
model = lambda k, price: sum(h * freight(d, k) for d, h in zip(LOADS, HOURS)) - FREE + price * k
for price in (8000, 16000):
    assert min(range(0, 601, 10), key=lambda k: model(k, price)) == 300
near(model(300, 8000) / 1e6, 2.4, 1e-9)
P.answers("p-freight", [(W[300] + 2.4e6) / 1e6, (W[300] + 4.8e6 - no_line) / 1e6])
near((W[300] + 2.4e6 - 3.2e6) / 1e6, 2.2, 1e-6)
np.testing.assert_allclose(hour(600, 300)[1:], [450, 150, 300, 150], atol=1e-6)
near(freight(300, 100), 3000)
P.says("The true total is $2.4 + 3.0 = 5.4$ million, 2.2 million above the best plan", "together 7.8 million")


def triangle(demand, tie):
    """plants of 400 MW at bus 1 and bus 2, the load at bus 3, 150 MW on line 1-3; tie: whether line 1-2 is there"""
    l12, l13, l23 = np.array([0, 0, 1, -1.0]) * tie, np.array([0, 0, 1, 0.0]), np.array([0, 0, 0, 1.0])
    balance = [np.array([1, 0, 0, 0]) - l12 - l13, np.array([0, 1, 0, 0]) + l12 - l23, l13 + l23]
    r = linprog([10, 30, 0, 0], A_ub=[l13, -l13], b_ub=[150, 150], A_eq=balance, b_eq=[0, 0, demand], bounds=[(0, 400)] * 2 + [(None, None)] * 2, method="highs")
    assert r.status == 0
    return r.fun, r.x[0], r.x[1], l12 @ r.x, l13 @ r.x, l23 @ r.x


for d in range(10, 401, 10):
    a, b = triangle(d, 0)[0], triangle(d, 1)[0]
    near(a, 10 * d if d <= 150 else 30 * d - 3000, 1e-5)
    near(b, 10 * d if d <= 225 else 50 * d - 9000, 1e-5)
    assert (b < a - 1e-5) == (150 < d < 300) and (b > a + 1e-5) == (d > 300)
P.answers("p-triangle", [triangle(400, 0)[0], triangle(400, 1)[0], 300])
np.testing.assert_allclose(triangle(400, 1)[1:], [50, 350, -100, 150, 250], atol=1e-5)
np.testing.assert_allclose(triangle(400, 0)[1:], [150, 250, 0, 150, 250], atol=1e-5)
P.says("The output of plant 1 falls from 150 to 50 MW, and plant 2 produces 350 MW. Line 1-2 carries 100 MW from bus 2 to bus 1", "At 300 MW both costs are \\$6,000")

P.answers("p-few", [no_line / 400])
P.says("congestion costs of 47.28, 21.0 and 6.0 million", "At a load $d$ it is full as long as $K < \\tfrac23 d$")
for price in (100, 5000, 14900, 15100, 40000, 200000):
    best = min(range(0, 601, 5), key=lambda k: W[k] + price * k)
    assert (W[best] + price * best < no_line) == (price < 15000) and (best == 400 or price > 15000)

# ---- the rent of an investor: the limit times what one more megawatt saves
rent = {k: k * (congestion(k) - congestion(k + 0.5)) * 2 for k in range(10, 600, 10)}
near(199.5 * (congestion(199.4) - congestion(199.9)) * 2 / 1e6, 29.925, 1e-4)
assert max(rent.values()) < 29.9e6 and max(rent, key=rent.get) == 190 and max(rent[k] for k in rent if k >= 400) < 1
near(W[200], no_line, 1e-3)
P.says("This rent is highest just below 200 MW. The line then collects almost \\$30 million a year and saves the town nothing. From 400 MW on, the congestion is gone")
P.done()
