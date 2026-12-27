"""Numbers of session 18: every plan by enumeration of the on-off states, every relaxation in merit order and by a linear program, the
trees by a search of their own, the program of the log by a mixed-integer solver."""
import itertools
import math

import cvxpy as cp
import numpy as np
from course_tools import load as data
from page_numbers import Page, near
from scipy.optimize import LinearConstraint, linprog, milp

P = Page("energy-optimization/18-branch-and-bound")
INF = math.inf


class Fleet:
    """units with a capacity, a cost when on and a running cost; one hour with a load. A node is a tuple of 0, 1 and None"""

    def __init__(self, D, cap, on, cost, M=None):
        self.D, self.cap, self.on, self.cost, self.n, self.M, self.known = D, cap, on, cost, len(cap), M, {}

    def relax(self, node):
        """merit order: a free unit offers energy at cost + on / M, a unit that is on at its running cost"""
        if node in self.known:
            return self.known[node]
        big = [self.M or c for c in self.cap]
        price = [self.cost[i] + (self.on[i] / big[i] if v is None else 0) for i, v in enumerate(node)]
        left, z, u = self.D, sum(self.on[i] for i, v in enumerate(node) if v == 1), [v or 0 for v in node]
        for i in sorted((i for i, v in enumerate(node) if v != 0), key=lambda i: price[i]):
            p = min(left, self.cap[i])
            left, z = left - p, z + p * price[i]
            if node[i] is None:
                u[i] = p / big[i]
        self.known[node] = (INF, None) if left > 1e-9 else (z, u)
        return self.known[node]

    def solver(self, node):
        big = np.diag([float(self.M or c) for c in self.cap])
        r = linprog([*self.cost, *self.on], A_ub=np.hstack([np.eye(self.n), -big]), b_ub=np.zeros(self.n), A_eq=[[1] * self.n + [0] * self.n], b_eq=[self.D],
                    bounds=[(0, c) for c in self.cap] + [(0, 1) if v is None else (v, v) for v in node])
        return r.fun if r.status == 0 else INF

    def split(self, node, j):
        return [node[:j] + (v,) + node[j + 1:] for v in (0, 1)]

    def broken(self, node):
        u = self.relax(node)[1]
        return [] if u is None else [i for i, x in enumerate(u) if min(x, 1 - x) > 1e-9]

    def plans(self):
        return {s: self.relax(s)[0] for s in itertools.product((0, 1), repeat=self.n)}


def search(F, pick, limit=INF):
    """branch and bound; pick(open nodes, incumbent) gives the next node. Rows (relaxations, incumbent, best bound) and the nodes that were split"""
    best, solved, rows, nodes, new, cut = INF, 0, [], [], [(None,) * F.n], []
    while True:
        for node in new:
            solved += 1
            z = F.relax(node)[0]
            if z < best and not F.broken(node):
                best = z
            elif z < best:
                nodes.append((z, solved, node))
        nodes = [k for k in nodes if k[0] < best]
        rows.append((solved, best, min([best] + [k[0] for k in nodes])))
        if not nodes or solved >= limit:
            return rows, cut
        k = pick(nodes, best)
        nodes.remove(k)
        cut.append(k)
        parts = F.broken(k[2])
        new = F.split(k[2], max(parts, key=lambda i: (round(abs(F.relax(k[2])[1][i] - round(F.relax(k[2])[1][i])), 6), -i)))


lowest, newest = (lambda k, best: min(k)), (lambda k, best: max(k, key=lambda v: v[1]))
third = lambda k, best: newest(k, best) if best == INF else lowest(k, best)
first = lambda rows: next(r for r in rows if r[1] < INF)


def offside(k, best):
    """newest pair first, of the two the one with the unit off (it was solved one relaxation earlier)"""
    top = max(k, key=lambda v: v[1])
    pair = [v for v in k if (v[1] - 2) // 2 == (top[1] - 2) // 2] if top[1] > 1 else [top]
    return min(pair, key=lambda v: v[1])


# the vote
assert 2 ** 50 == 1125899906842624 and 2 ** 49 == 562949953421312
P.says("a million billion", "In half of them, 563 trillion, unit 7 is off", "The $2^{50}$ combinations are more than $10^{15}$")

# three units: all combinations, all nodes, the example
A = Fleet(130, (100, 80, 50), (500, 300, 100), (20, 30, 45))
plans = {s: z for s, z in A.plans().items() if z < INF}
assert plans == {(1, 1, 0): 3700, (1, 1, 1): 3800, (1, 0, 1): 3950, (0, 1, 1): 5050}
P.says("Four combinations cannot serve 130 MW. The others cost $3,700 (U1 and U2), $3,800 (all three), $3,950 (U1 and U3) and $5,050 (U2 and U3)")
for node in itertools.product((None, 0, 1), repeat=3):
    a, b = A.relax(node)[0], A.solver(node)
    assert a == b or abs(a - b) < 1e-6
root, on, off = (None,) * 3, (None, 1, None), (None, 0, None)
P.says("$25 from U1, $33.75 from U2, $47 from U3")
near(300 / 80 + 30, 33.75), near(100 / 50 + 45, 47)
for node, u in ((root, "(1,\\ 0.375,\\ 0)"), (on, "(1, 1, 0)"), (off, "(1, 0, 0.6)")):
    z, x = A.relax(node)
    P.says(f"= {z:,.2f}$ dollars, with ${{u = {u}}}$" if z % 1 else f"= {z:,.0f}$ dollars, with ${{u = {u}}}$")
    for a, b in zip(x, u.replace("\\ ", "").strip("()").split(",")):
        near(a, float(b))
    P.says(f"<td>u = ({', '.join(f'{a:g}' for a in x)})</td><td>${z:,.2f}</td>" if z % 1 else f"<td>u = ({', '.join(f'{a:g}' for a in x)})</td><td>${z:,.0f}</td>")
near(100 * 25 + 30 * 33.75, 3512.5), near(2500 + 300 + 900, 3700), near(2500 + 30 * 47, 3910)
P.says(f"The cheapest plan with U2 off costs ${min(z for s, z in plans.items() if not s[1]):,.0f}")
P.says("3,910 with $u_2 = 0$, 3,700 with $u_2 = 1$", "At the root the relaxation costs $3,512.50 with $u_2 = 0.375$", "With $u_2 = 0$ the relaxation costs $3,910, with $u_3 = 0.6$")


# the sizes of all trees that close a node as soon as a rule applies: every open node, every unit that is still free
def sizes(best, nodes, solved):
    nodes = [k for k in nodes if A.relax(k)[0] < best]
    if not nodes:
        return {solved}
    out = set()
    for k in nodes:
        for j in (j for j in range(3) if k[j] is None):
            b, new = best, [v for v in nodes if v != k]
            for c in A.split(k, j):
                if A.relax(c)[0] < b and not A.broken(c):
                    b = A.relax(c)[0]
                else:
                    new.append(c)
            out |= sizes(b, new, solved + 2)
    return out


for j, says in ((1, "| Tree, U2 first | 3 |"), (0, "| Tree, U1 first | 5 or 9 |"), (2, "| Tree, U3 first | 7, 9 or 11 |")):
    b, new = INF, []
    for c in A.split(root, j):
        if not A.broken(c):
            b = min(b, A.relax(c)[0])
        else:
            new.append(c)
    got = sorted(sizes(b, new, 3))
    P.says(says)
    assert got == [int(x) for x in says.split("|")[2].replace(",", " ").replace("or", " ").split()], (says, got)
    assert (min(A.relax(c)[0] for c in A.split(root, j)) == A.relax(root)[0]) == (j != 1)
P.says("from 3 to 11 in Round 1")

# the drawing: height 226 - 0.372 (bound - 3500)
Y = lambda z: f"{226 - 0.372 * (z - 3500):.1f}"
for x, node in ((85, off), (235, on), (240, (None, None, 1)), (205, (None, 0, 1)), (284, (None, 1, 1)), (110, (None, 1, 0)), (80, (None, None, 0))):
    P.says(f"{x} {Y(A.relax(node)[0])}")
assert A.relax((None, 0, 0))[0] == INF
P.says("3,612.50", "3,950 (b)", "3,800 (b)", "no plan (a)")

# five units: three orders of the nodes, all of them against enumeration
B = Fleet(150, (100, 80, 50, 60, 140), (500, 300, 100, 300, 700), (20, 30, 45, 24, 22))
cost = sorted((z, s) for s, z in B.plans().items() if z < INF)
assert len(B.plans()) == 32 and cost[0] == (4000, (1, 0, 0, 1, 0)) and cost[1][0] > 4000
for node in itertools.product((None, 0, 1), repeat=5):
    a, b = B.relax(node)[0], B.solver(node)
    assert (a == b or abs(a - b) < 1e-6) and len(B.broken(node)) <= 1
P.says("there are 32 combinations", "The optimum is $4,000, with U1 and U4 on")
table = {}
for name, words, pick in (("1, lowest bound", "lowest bound", lowest), ("2, newest, on first", "newest, on first", newest), ("3, newest, off first", "newest, off first", offside)):
    rows, cut = search(B, pick)
    start, end = first(rows), rows[-1]
    assert end[1] == end[2] == 4000 and end[0] == 1 + 2 * len(cut)
    assert all(a[2] <= b[2] and a[2] <= 4000 <= a[1] for a, b in zip(rows, rows[1:]))
    P.says(f"| {name} | {start[0]} | {end[0]} | {len(cut)} |", f"<tr><td>{words}</td><td>{start[0]}</td><td>${start[1]:,.0f}</td><td>{end[0]}</td></tr>")
    table[name[0]] = (rows, sorted(k[0] for k in cut), [(k[0], r[1]) for k, r in zip(cut, rows)])   # with the incumbent at the split
assert table["1"][1] == [3850, 3950, 3990]
extra = sorted(set(table["2"][1]) - set(table["1"][1]))
assert len(extra) == 4 and (extra[0], extra[-1]) == (4030, 4250)
assert [best for z, best in table["2"][2] if z in extra] == [INF, 4300, 4300, 4300]
P.says("Three nodes have a bound below it: 3,850, 3,950 and 3,990", "Group 2 splits four more, with bounds between 4,030 and 4,250. The first of them leads to an early plan, but to a poor one: at a cost of 4,300 it cannot close the other three", "here $1 + 2 \\cdot 3 = 7$")
P.says(" 7 relaxations, first plan after 7: lowest bound", "15 relaxations, first plan after 5: newest node", "optimum $4,000, by HiGHS $4,000")
rng = np.random.default_rng(18)
for _ in range(200):                                                   # lowest bound first is never beaten when no node ties with the optimum
    n = int(rng.integers(3, 9))
    F = Fleet(float(rng.uniform(100, 60 * n)), tuple(rng.uniform(40, 150, n)), tuple(rng.uniform(100, 900, n)), tuple(rng.uniform(15, 60, n)))
    if sum(F.cap) < F.D:
        continue
    best = min(F.plans().values())
    runs = [search(F, pick)[0] for pick in (lowest, newest, third)] + [search(F, lambda k, b: k[rng.integers(len(k))])[0]]
    assert all(abs(r[-1][1] - best) < 1e-9 for r in runs) and all(runs[0][-1][0] <= r[-1][0] <= 2 ** (n + 1) - 1 for r in runs)


# fifty units: the same data as the cell, the optimum by a solver
def fifty(seed, M=None):
    r = np.random.default_rng(seed)
    return Fleet(3000, tuple(int(10 * x) for x in r.integers(4, 16, 50)), tuple(int(100 * x) for x in r.integers(2, 13, 50)), tuple(float(x) for x in r.uniform(20, 60, 50)), M)


def exact(F):
    n = F.n
    r = milp([*F.cost, *F.on], integrality=[0] * n + [1] * n, bounds=(0, [*F.cap, *[1] * n]), options=dict(mip_rel_gap=0),
             constraints=[LinearConstraint(np.hstack([np.eye(n), -np.diag(np.array(F.cap, float))]), -np.inf, 0), LinearConstraint([[1] * n + [0] * n], F.D, F.D)])
    return r.fun


small, large = search(fifty(26), newest)[0], search(fifty(26, 1000), newest, 5000)[0]
z = exact(fifty(26))
near(small[-1][1], z, 1e-3), near(small[-1][2], z, 1e-3), near(large[-1][1], z, 1e-3)
found = next(r[0] for r in large if abs(r[1] - z) < 1e-3)
at = next(r for r in large if r[0] == 301)
P.says(f"the optimum is proved after {small[-1][0]} relaxations", f"After {found} relaxations the search has found the best one", "After 5,000 relaxations the gap is still %.1f%%" % (100 * (1 - large[-1][2] / large[-1][1])))
P.says(f"{0:5.1%} {small[-1][0]:6d} {z:7,.0f} {z:7,.0f}  capacity", f"{1 - at[2] / at[1]:5.1%} {at[0]:6d} {at[2]:7,.0f} {at[1]:7,.0f}  1,000")
near(at[1], z, 1e-3)
assert 16000 < z - large[-1][2] < 16500 and z - large[-1][2] == z - at[2]
P.says("the best bound stays more than $16,000 below it")
assert all(search(fifty(26, 1000), pick, 5000)[0][-1][0] > 5000 for pick in (lowest, third))
P.says("with $M = 1{,}000$ none of them proves the optimum of the last cell within 5,000 relaxations")

# the log: gaps and amounts from the printed bounds, the optimum of the day by a solver (ten units, 24 hours, starts, times on and off)
log = [(311622.75, 424262, "26.55%", "112,639.25"), (313846.09, 317735, "1.22%", "3,888.91"), (313846.09, 313860, "0.00%", "13.91"), (313860, 313860, "0.00%", None)]
for low, plan, gap, amount in log:
    assert f"{(plan - low) / plan:.2%}" == gap and (amount is None or f"{plan - low:,.2f}" == amount)
    P.says(f"| {low:,.2f} | {plan:,} | {gap} |" if low % 1 else f"| {low:,} | {plan:,} | {gap} |")
    if amount:
        P.says(f"at most ${amount} too much")
P.says("| 424,262 | | There is a plan", f"In line 4 the gap is {(313860 - 313846.09) / 313860:.4%} and is printed as zero")
assert (313860 - 313846.09) / 313860 < 1e-4
units, day = data("island_units"), data("island_2025")["load"].reshape(365, 24)[277]
n, T, col = len(units["cost"]), 24, lambda k: np.array(units[k], float)
out, on, up, down = cp.Variable((n, T)), cp.Variable((n, T), boolean=True), cp.Variable((n, T), nonneg=True), cp.Variable((n, T), nonneg=True)
before = np.array([1] * 6 + [0] * 4)                                   # Base and Mid run before the first hour
rules = [cp.sum(out, axis=0) == day, out >= cp.multiply(col("pmin")[:, None], on), out <= cp.multiply(col("pmax")[:, None], on), up[:, 0] - down[:, 0] == on[:, 0] - before, up[:, 1:] - down[:, 1:] == on[:, 1:] - on[:, :-1]]
for i, t in itertools.product(range(n), range(T)):
    rules += [cp.sum(up[i, max(0, t + 1 - int(units["up"][i])):t + 1]) <= on[i, t], cp.sum(down[i, max(0, t + 1 - int(units["down"][i])):t + 1]) <= 1 - on[i, t]]
model = cp.Problem(cp.Minimize(cp.sum(col("cost") @ out + col("noload") @ on + col("start") @ up)), rules)
model.solve(solver=cp.HIGHS, mip_rel_gap=0)
near(model.value, 313860, 1e-3)
assert n * T == 240 and all(low <= model.value + 1e-6 and plan >= model.value - 1e-3 for low, plan, _, _ in log)

# exercise 1: three units, 80 MW
C = Fleet(80, (40, 60, 50), (600, 1200, 500), (30, 20, 15))
rows, cut = search(C, lowest)
P.answers("p-three", [C.relax((None,) * 3)[0], min(C.plans().values()), rows[-1][0]])
P.says("$45 from V1, $40 from V2, $25 from V3")
for name, node, tail in (("root", (None,) * 3, "split by V2"), ("V2 off", (None, 0, None), "lowest bound, split by V1"), ("V2 on", (None, 1, None), "open until 2,750 is known, then rule (b)"), ("V2 off, V1 on", (1, 0, None), "integer, the incumbent: rule (c)")):
    z, u = C.relax(node)
    near(z, C.solver(node))
    P.says(f"| {name} | {z:,.0f} | ({', '.join(f'{x:g}' for x in u)}) | {tail} |")
assert C.relax((0, 0, None))[0] == INF and [k[0] for k in cut] == [2450, 2600] and sorted(C.plans().values())[1] > 2750
P.says("$(2{,}750 - 2{,}450)/2{,}750 = %.1f\\%%$" % (100 * 300 / 2750))

# exercise 2: a log line, and the same without a constant of 1,800,000
low, plan = 1893600, 1920000
P.answers("p-log", [100 * (plan - low) / plan, 100 * (plan - low) / (plan - 1800000)])
P.says(f"$26{{,}}400/1{{,}}893{{,}}600 = {(plan - low) / low:.2%}$".replace("%", "\\%"), "The two numbers become 93,600 and 120,000")
assert plan - low == 26400 and (plan - low) / low < 0.02

# exercise 3: a maximum
P.answers("p-early", [max(8200, 8600), 100 * (8600 - 8200) / 8200, max(8200, 8350)])
assert 7900 <= 8350 and 8350 - 8200 == 150

# exercise 4: three rules on five units and on twenty fleets
five = {name: search(B, pick)[0] for name, pick in (("l", lowest), ("n", newest), ("t", third))}
many = {name: [0, 0] for name in five}
for seed in range(1, 21):
    F, ends = fifty(seed), []
    for name, pick in (("l", lowest), ("n", newest), ("t", third)):
        r = search(F, pick)[0]
        many[name][0] += first(r)[0]
        many[name][1] += r[-1][0]
        ends.append(r[-1][1])
    assert max(ends) - min(ends) < 1e-6 and abs(ends[0] - exact(F)) < 1e-3
P.answers("p-mixed", [five["t"][-1][0], many["t"][1]])
for name, words in (("l", "lowest bound"), ("n", "newest node"), ("t", "newest, then lowest")):
    P.says(f"| {words} | {first(five[name])[0]}, {five[name][-1][0]} | {many[name][0]}, {many[name][1]} |")

# exercise 5: n identical units, n odd, half of the load of n/2 units: feasibility of all nodes for small n, the size of the whole tree
for n in (3, 5, 7, 9):
    ok = lambda k0, k1: k1 <= n / 2 <= n - k0
    for k0, k1 in itertools.product(range(n + 1), repeat=2):
        if k0 + k1 <= n:
            r = linprog([0] * n, A_eq=[[1] * n], b_eq=[n / 2], bounds=[(0, 0)] * k0 + [(1, 1)] * k1 + [(0, 1)] * (n - k0 - k1))
            assert (r.status == 0) == ok(k0, k1)
            assert k0 + k1 > (n - 1) / 2 or ok(k0, k1)
    count = lambda k0, k1: 1 + (count(k0 + 1, k1) + count(k0, k1 + 1) if ok(k0, k1) and k0 + k1 < n else 0)
    assert count(0, 0) >= 2 ** ((n + 1) // 2)
P.answers("p-parity", [2 ** 25, 3])
P.says(f"${{2^{{25}} = {2 ** 25:,}}}$")
P.done()
