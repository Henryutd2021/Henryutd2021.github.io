"""Numbers of session 10 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The flows after a loss come from the angles of the network without the lost line, solved anew for every loss; no outage factor is used. The factors of the page
are compared with them. Every dispatch is a linear program of cvxpy with rows made from these flows. The unit examples are solved by listing all choices of
units and by HiGHS. The programs of the page are run as they stand there and compared with these models, the solutions of the exercises included."""
import contextlib
import io
import itertools
import json
import re

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import linprog

P = Page("large-scale-optimization/10-lazy-constraints")
rng = np.random.default_rng(10)
money = lambda v, d=2: f"{v:,.{d}f}"
short = lambda v: f"{v:.1f}".removesuffix(".0")                       # how the maps write a flow


# ------------------------------------------------------------------------------------- a network: flows from angles, every loss solved anew
class Net:
    def __init__(self, a, b, x, limit):
        self.a, self.b, self.x, self.limit = np.array(a), np.array(b), np.array(x, float), np.array(limit, float)
        self.m, self.n = len(self.x), max(self.a.max(), self.b.max()) + 1

    def flows(self, p, out=()):
        """flows for injections p (one column each) without the lines in out; None if they split the network"""
        keep = [l for l in range(self.m) if l not in out]
        A = np.zeros((len(keep), self.n))
        A[range(len(keep)), self.a[keep]], A[range(len(keep)), self.b[keep]] = 1, -1
        y = A / self.x[keep, None]
        B = A.T @ y
        if np.linalg.matrix_rank(B, tol=1e-8) < self.n - 1:
            return None
        angle = np.zeros((self.n, np.asarray(p).reshape(self.n, -1).shape[1]))
        angle[1:] = np.linalg.solve(B[1:, 1:], np.asarray(p, float).reshape(self.n, -1)[1:])
        f = np.zeros((self.m, angle.shape[1]))
        f[keep] = y @ angle
        return f

    def factors(self):
        """share of a transfer over the ends of line k on line l, and the outage factor, both read from flows"""
        move = np.zeros((self.n, self.m))
        move[self.a, range(self.m)] += 1
        move[self.b, range(self.m)] -= 1
        share = self.flows(move)
        lodf = np.full((self.m, self.m), np.nan)
        for k in range(self.m):
            p = rng.uniform(-50, 50, self.n)
            p -= p.mean()
            before, after = self.flows(p), self.flows(p, (k,))
            if after is not None:
                lodf[:, k] = ((after - before) / before[k])[:, 0]     # the loss of line k moves this part of its flow
        return share, lodf


bus, grid = load("island_buses"), load("island_lines")
place = {name: i for i, name in enumerate(bus["bus"])}
isle = Net([place[v] for v in grid["from"]], [place[v] for v in grid["to"]], grid["x"], grid["limit"])
D, L = np.array(bus["load"], float), isle.limit
near(D.sum(), 600)
OUT = [()] + [(k,) for k in range(8)]
unit = np.eye(6)[:, :3]                                               # one megawatt at Base, Mid, Peaker
gain = {o: isle.flows(unit, o) for o in OUT}                          # flow = gain @ (P1, P2, P3) - drawn, linear because the angles are
drawn = {o: isle.flows(D, o)[:, 0] for o in OUT}


def limits(rating):
    """all N-1 limits as (line, lost line, direction): row @ (P1, P2, P3) <= right side"""
    return {(l, k, s): (s * gain[(k,)][l], rating * L[l] + s * drawn[(k,)][l]) for k in range(8) for l in range(8) if l != k for s in (1, -1)}


def dispatch(rows):
    """least cost with capacities, balance, normal limits and the given rows"""
    p = cp.Variable(3)
    f = gain[()] @ p - drawn[()]
    model = [p >= 0, p <= [400, 300, 200], cp.sum(p) == 600, f <= L, f >= -L] + [a @ p <= b for a, b in rows]
    q = cp.Problem(cp.Minimize(cp.sum(cp.multiply([10, 40, 100], p))), model)
    q.solve(solver=cp.HIGHS)
    return (q.value, p.value) if q.status == "optimal" else (None, None)


def play(rating, choose):
    """rounds of the exchange: [(cost, dispatch, violated limits with the excess, largest first)], and the limits written"""
    N, written, log = limits(rating), [], []
    while True:
        cost, p = dispatch([N[w] for w in written])
        if p is None:
            return log + [None], written
        found = sorted(((N[w][0] @ p - N[w][1], w) for w in N if N[w][0] @ p > N[w][1] + 1e-6), reverse=True)
        log.append((cost, p, found))
        if not found:
            return log, written
        written += choose(found)


worst, every = (lambda found: [found[0][1]]), (lambda found: [w for _, w in found])
name = lambda w: f"line {w[0] + 1} without line {w[1] + 1}"

# ------------------------------------------------------------------------------------- the factors, the loss of line 1
share, lodf = isle.factors()
near(share[0, 0], 2 / 3), near(share[1, 0], 2 / 9), near(lodf[1, 0], 2 / 3)
for k in range(8):
    near(np.abs(np.delete(share[:, k] / (1 - share[k, k]) - lodf[:, k], k)).max(), 0, 1e-9)
    near(lodf[k, k], -1, 1e-9)
for l in range(1, 8):
    near(lodf[l, 0], 3 * share[l, 0], 1e-9)                           # the shares triple
P.says("On Meridian Island, line 1 carries 125 MW from North Point to Mill. Of one megawatt sent between these two buses, 2/3 flows over line 1 and 2/9 over line 2")
P.says("$\\mathrm{LODF}_{21} = \\tfrac29 \\big/ \\big(1 - \\tfrac23\\big) = \\tfrac23$. The shares of all remaining lines triple, because two thirds of the transfer has lost its path")
for _ in range(40):                                                   # the derivation and the proof on random networks: the factor from shares, the share below 1
    n = int(rng.integers(4, 9))
    ends = [(i, int(rng.integers(0, i))) for i in range(1, n)] + [tuple(rng.choice(n, 2, replace=False)) for _ in range(int(rng.integers(1, 6)))]
    net = Net(*zip(*ends), rng.uniform(0.05, 0.4, len(ends)), np.ones(len(ends)))
    s, F = net.factors()
    for k in range(net.m):
        if np.isnan(F[0, k]):
            near(s[k, k], 1, 1e-9)                                    # the only connection carries the whole megawatt
        else:
            assert s[k, k] < 1 - 1e-6
            near(np.abs(np.delete(s[:, k] / (1 - s[k, k]) - F[:, k], k)).max(), 0, 1e-7)

plain, p = dispatch([])
near(p[0], 377.5, 1e-6), near(p[1], 222.5, 1e-6), near(p[2], 0, 1e-6), near(plain, 12675, 1e-5)
flow = {o: gain[o] @ p - drawn[o] for o in OUT}
P.says("six buses, eight lines, 600 MW of load. Without N‑1 limits, the cheapest dispatch has Base at 377.5 MW, Mid at 222.5 MW and Peaker at zero, for $%s per hour" % money(plain, 0))
P.says("Line 2 carries %.0f MW before the loss and $120 + \\tfrac23 \\cdot 125 = %.1f$ MW after it" % (flow[()][1], flow[(0,)][1]), "Line 2 may then carry $1.25 \\cdot 120 = %.0f$ MW" % (1.25 * L[1]))
near(flow[()][0], 125, 1e-6)
for P1, P2 in rng.uniform([100, 0], [400, 300], (20, 2)):             # the two flows and the limit in the outputs
    q = np.array([P1, P2, 600 - P1 - P2])
    f, g = gain[()] @ q - drawn[()], gain[(0,)] @ q - drawn[(0,)]
    near(f[0], (5 * P1 - P2) / 9 - 60, 1e-8), near(f[1], (13 * P1 + P2) / 54 + 25, 1e-8)
    near(1.25 * L[1] - g[1], (2970 - 11 * P1 + P2) / 18, 1e-8)
    near(q @ [10, 40, 100], 60000 - 90 * P1 - 60 * P2, 1e-8)
P.says("$f_1 = \\tfrac19(5P_1 - P_2) - 60$ and $f_2 = \\tfrac1{54}(13P_1 + P_2) + 25$", "becomes $11P_1 - P_2 \\le 2,970$. At this dispatch the left side is %s" % money(11 * p[0] - p[1], 0), "the cost is $60,000 - 90P_1 - 60P_2$")
N = limits(1.25)
assert len(N) == 112 and 8 * 7 == 56 and 100 * 99 == 9900 and 2 * 9900 == 19800 and round(10000 * 9999, -6) == 100e6 and round(2 * 10000 * 9999 * 1000, -9) == 200e9
P.says("Each of the 8 losses leaves 7 lines. That gives 56 pairs and 112 inequalities like this one", "On a grid of 100 lines this puts limits on 9,900 flows", "It contains none of the 112 N‑1 limits", "how many of the 112 limits will be written", "All 112 were checked at the last dispatch, which is how we know that it satisfies them", "with 19,800 N‑1 limits, two for each of the 9,900 flows",
       "On a grid of 10,000 lines and 1,000 plants, all the limits for one hour have 200 billion coefficients", "With 10,000 lines there are 100 million pairs for every hour of the day")

# Figure: the two maps. The flows stand at the lines in file order, the rating where the line is at it or above it
maps = re.findall(r'<svg viewBox="\d+ 0 320 300".*?</svg>', P.raw, re.S)
assert len(maps) == 2
for svg, o, most in ((maps[0], (), L), (maps[1], (0,), 1.25 * L)):
    seen = [t for t in re.findall(r"<text [^>]*>([^<]*)</text>", svg) if re.search(r"\d\.|\d\d|lost", t)]
    want = []
    for l, v in enumerate(flow[o]):
        want += ["lost"] if l in o else [short(abs(v))] + ([f"of {short(most[l])}"] if abs(v) > most[l] - 1e-6 else [])
    if seen != want:
        raise AssertionError("the map shows %s, computed %s" % (seen, want))
    P.count += 8
P.says("Lines 1 to 8 carry 125, 120, 132.5, 172.5, 115, 52.5, 55 and 42.5 megawatts", "Line 2 carries 203.3 megawatts, above its emergency rating of 150. Line 3 carries 174.2, line 4 130.8, line 5 31.7, line 6 10.8, line 7 55 and line 8 84.2 megawatts",
       f"North Point still sends out {short(p[0])} MW, now over two lines instead of three")
near(flow[()][:3].sum(), p[0], 1e-6), near(flow[(0,)][:3].sum(), p[0], 1e-6)

# ------------------------------------------------------------------------------------- the five solves
log, written = play(1.25, worst)
assert [(l + 1, k + 1, s) for l, k, s in written] == [(2, 1, 1), (5, 4, 1), (2, 5, 1), (5, 6, 1)] and len(log) == 5
last = log[-1]
for i, (cost, q, found) in enumerate(log):
    cells = [str(i + 1)] + [f"{v + 0.0:.2f}" for v in np.where(abs(q) < 1e-6, 0, q)] + ["$" + money(cost)] + ([name(found[0][1]), f"{found[0][0]:.1f}"] if found else ["none", ""])
    P.says("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    P.says(f"{money(cost):>9} $/h " + (f"{found[0][0]:5.1f} MW too much on {name(found[0][1])}" if found else "  all limits hold"))
for w, row in zip(written, ((11, -1, 2970), (1, 2, 731.25), (2, 1, 645), (-1, 0, -228.75))):
    a, b = N[w]                                                       # the written limits in the outputs of Base and Mid
    scale = np.array([a[0] - a[2], a[1] - a[2], b - 600 * a[2]])
    near(np.abs(scale / np.abs(scale[:2]).max() - np.array(row) / np.abs(row[:2]).max()).max(), 0, 1e-7)
full, best = dispatch(N.values())
near(full, last[0], 1e-5), near(full, 28162.5, 1e-5)
near(np.abs(best - [228.75, 187.5, 183.75]).max(), 0, 1e-5)
P.says("Four limits were written, and 108 never were", "The loss of line 6 overloads nothing in the first three dispatches, yet its limit is active at the optimum")
assert not any(w[1] == 5 for r in log[:3] for _, w in r[2]) and any(w == (4, 5, 1) for _, w in log[3][2])
P.says(f"costs at least ${money(log[0][0], 0)} per hour", f"costs at least ${money(log[3][0])}. No secure dispatch is known yet", f"Base at 228.75, Mid at 187.5 and Peaker at 183.75 MW are optimal, for ${money(full)}. Security costs ${money(full - plain)} per hour")
active = [w for w in N if abs(N[w][0] @ best - N[w][1]) < 1e-5]
assert sorted(active) == [(1, 4, 1), (4, 5, 1)]
P.says("Two of the 112 hold with equality: $2P_1 + P_2 \\le 645$ for line 2 without line 5, and $P_1 \\ge 228.75$ for line 5 without line 6")
low = play(1.2, worst)
assert low[0][-1] is None and len(low[0]) == 5 and len(low[1]) == 4 and dispatch(limits(1.2).values())[0] is None
P.says("With emergency ratings of 120%, the fifth model is infeasible. The four limits written by then prove that no dispatch is secure")
P.says(f"optimal: ${money(full)} per hour with emergency ratings of 125%, after 5 solves and with 4 of the 112 limits")

# the vote: a lightly loaded line can be overloaded, and one repair is not enough
near(flow[()][6] / L[6], 0.55, 1e-9)
assert any(w == (6, 3, 1) for _, w in log[0][2])
quick, taken = play(1.25, every)
P.says("The second answer fails because a loss moves power to lines that were lightly loaded before it", "the repaired dispatch can violate a limit that the first one satisfied. Both happen in today's example: the loss of line 4 overloads line 7, which was at %.0f%% of its limit, and the loss of line 6 overloads nothing before the fourth dispatch" % (100 * flow[()][6] / L[6]))
assert [any(w[1] == 5 for _, w in r[2]) for r in log] == [False, False, False, True, False]
assert len(quick) == 3 and len(taken) == 8 and len(set(taken)) == 8 and {w for _, w in quick[1][2]} - {w for _, w in quick[0][2]}
P.says("this rule needs five solves and four limits. Adding all violated limits at once takes three solves and eight limits. Two limits would be enough, line 2 without line 5 and line 5 without line 6")
near(dispatch([N[(1, 4, 1)], N[(4, 5, 1)]])[0], full, 1e-5)

# Figure: the plane. Scales as drawn: Base from 80 to 410 over 348 pixels, Mid from 0 to 325 over 286
X, Y = (lambda v: short(40 + (v - 80) / 330 * 348)), (lambda v: short(296 - v / 325 * 286))
for i, (_, q, _) in enumerate(log):
    P.says(f'cx="{X(q[0])}" cy="{Y(q[1])}" r="{7 if i == 4 else 6}"', f">solve {i + 1}</text>")
corner = lambda rows: sorted({tuple(np.round(np.linalg.solve([r[:2], s[:2]], [r[2], s[2]]), 6)) for r, s in itertools.combinations(rows, 2) if abs(r[0] * s[1] - r[1] * s[0]) > 1e-9
                              and all(t[0] * v[0] + t[1] * v[1] <= t[2] + 1e-6 for v in [np.linalg.solve([r[:2], s[:2]], [r[2], s[2]])] for t in rows)})
flat = lambda a, b: (a[0] - a[2], a[1] - a[2], b - 600 * a[2])        # a row in Base and Mid alone
base = [(1, 0, 400), (-1, 0, 0), (0, 1, 300), (0, -1, 0), (1, 1, 600), (-1, -1, -400)] + [flat(s * gain[()][l], L[l] + s * drawn[()][l]) for l in range(8) for s in (1, -1)]
base = [r for r in base if abs(r[0]) + abs(r[1]) > 1e-9]
first, final = corner(base), corner(base + [r for r in (flat(*v) for v in N.values()) if abs(r[0]) + abs(r[1]) > 1e-9])
for pts, cls in ((first, "fl cx"), (final, "fl good solid")):
    got = re.search(r'<path class="%s" d="M([^"]*)Z"/>' % cls, P.raw).group(1).split("L")
    assert sorted(got) == sorted(f"{X(a)} {Y(b)}" for a, b in pts), (cls, got, pts)
    P.count += len(pts)
assert len(final) == 3
touch = [w for w in N if min(N[w][1] - N[w][0] @ [a, b, 600 - a - b] for a, b in final) < 1e-5]
assert sorted(touch) == [(1, 4, 1), (4, 5, 1)] and min(N[w][1] - N[w][0] @ [a, b, 600 - a - b] for w in N if w not in touch for a, b in final) > 7
P.says("Of all 112 limits only limits 3 and 4 touch it", "Peaker delivers the rest of the 600 MW")
near(np.mean([a for a, _ in final]), 235, 2), near(np.mean([b for _, b in final]), 170, 2)
for (a, b, c), i in zip(((11, -1, 2970), (1, 2, 731.25), (2, 1, 645), (1, 0, 228.75)), range(4)):       # the four drawn limits, end to end
    ends = {(round(u, 6), round(v, 6)) for u, v in [((c - b * y) / a, y) for y in (0, 325)] + ([(x, (c - a * x) / b) for x in (80, 410)] if b else []) if 80 - 1e-6 <= u <= 410 + 1e-6 and -1e-6 <= v <= 325 + 1e-6}
    assert len(ends) == 2 and any(f'd="M{X(u[0])} {Y(u[1])}L{X(w[0])} {Y(w[1])}"' in P.raw for u in ends for w in ends), (i, ends)
    P.count += 1

# ------------------------------------------------------------------------------------- the algorithm and its bound, on random models, integers included
for _ in range(40):
    n, m, whole = 4, 25, bool(rng.integers(2))
    c, A, b = rng.uniform(1, 5, n), rng.uniform(-1, 3, (m, n)), rng.uniform(0, 4, m)
    kind = np.full(n, int(whole))
    solve = lambda I: linprog(c, A_ub=-A[I] if I else None, b_ub=-b[I] if I else None, bounds=[(0, 6)] * n, integrality=kind, method="highs")
    all_in, I, bounds = solve(list(range(m))), [], []
    while True:
        s = solve(I)
        if s.status == 2:
            assert all_in.status == 2
            break
        bounds.append(s.fun)
        gap = b - A @ s.x
        if gap.max() <= 1e-7:
            near(s.fun, all_in.fun, 1e-6)
            break
        assert int(gap.argmax()) not in I
        I.append(int(gap.argmax()))
    assert np.all(np.diff(bounds) >= -1e-7) and len(I) <= m and (all_in.status == 2 or max(bounds) <= all_in.fun + 1e-6)

# ------------------------------------------------------------------------------------- units on and off
def choices(size, need):
    return [u for u in itertools.product((0, 1), repeat=len(size)) if np.dot(size, u) >= need]


def relaxed(size, cost, need, cuts=()):
    """value of the relaxation with cuts (row, right side), its point, and whether the point is the only one"""
    A = -np.array([size] + [a for a, _ in cuts], float)
    b = -np.array([need] + [r for _, r in cuts], float)
    s = linprog(cost, A_ub=A, b_ub=b, bounds=(0, 1), method="highs")
    far = 0
    for i in range(len(size)):
        for sign in (1, -1):
            q = linprog(sign * np.eye(len(size))[i], A_ub=np.vstack([A, cost]), b_ub=np.r_[b, s.fun + 1e-7], bounds=(0, 1), method="highs")
            far = max(far, abs(sign * q.fun - s.x[i]))
    return s.fun, s.x, far < 1e-5


def covers(size, need):
    return [J for r in range(1, len(size) + 1) for J in itertools.combinations(range(len(size)), r) if sum(size) - sum(size[i] for i in J) < need]


size, cost, need = (60, 50, 40), (600, 550, 480), 100
v, u, only = relaxed(size, cost, need)
near(v, 1040), near(np.abs(u - [1, 0.8, 0]).max(), 0, 1e-7)
assert only
v2, u2, only = relaxed(size, cost, need, [((1, 1, 1), 2)])
near(v2, 1080), near(np.abs(u2 - [1, 0, 1]).max(), 0, 1e-7)
assert only
S = choices(size, need)
assert S == [(1, 0, 1), (1, 1, 0), (1, 1, 1)] and min(sum(q) for q in S) == 2 and max(size) < need
values = {q: int(np.dot(cost, q)) for q in S}
near(min(values.values()), 1080)
P.says("The capacity that is on must reach 100 MW", "& 60u_A + 50u_B + 40u_C \\ge 100", "\\min\\ \\ & 600u_A + 550u_B + 480u_C", f"The LP relaxation has the solution $u = (1,\\ {u[1]:.1f},\\ 0)$ and costs ${money(v, 0)}")
P.says("A costs $10 per megawatt, B $11 and C $12. The cheapest 100 MW are all of A and 80% of B, for $600 + 440 = 1,040$ dollars", "The feasible choices are A and B, A and C, and all three. Each has at least two units on", f"$u = (1,\\ 0,\\ 1)$ at a cost of ${money(v2, 0)}",
       f"A and B cost ${money(values[(1, 1, 0)], 0)}, all three ${money(values[(1, 1, 1)], 0)}", "At the fractional point the left side is 1.8", "The fractional point has 1.8 units and violates this")
assert tuple(5 * np.array(size) + 300) == (600, 550, 500) and 5 * need + 600 == 1100 and 1100 - 20 == 1080
P.says("Add 5 times the capacity constraint and 300 times the cut: $600u_A + 550u_B + 500u_C \\ge 1,100$. Since $u_C \\le 1$, the cost is at least $1,100 - 20 = 1,080$ dollars")
assert (0,) in covers(size, need) and (1, 2) in covers(size, need) and size[1] + size[2] == 90 and size[0] == 60
P.says("Without A, at most 90 MW are on; without B and C, at most 60 MW. Both sets, A alone and B with C, are covers")
near(need / 60, 5 / 3)
assert all(np.ceil(np.array(size) / 60) == 1)
P.says("Divide the capacity constraint by 60 and round the coefficients up: $u_A + u_B + u_C \\ge 5/3$")
P.says("The cut has removed part of the feasible set. So $1,080 is the optimum of a restricted model, an upper bound, and the true optimum lies between $1,040 and $1,080")
assert P.raw.count('data-bad="4"') == 1 and P.raw.count('#v-all data-answer="D"') == 1
for _ in range(60):                                                   # (a) of the proposition on random fleets, and what a valid inequality does to the bound
    n = int(rng.integers(3, 7))
    s, c = rng.integers(10, 100, n), rng.integers(100, 900, n)
    d = int(rng.integers(s.max() // 2, s.sum()))
    F, J = choices(s, d), covers(s, d)
    assert all(sum(q[i] for i in j) >= 1 for q in F for j in J)
    rows = [([int(i in j) for i in range(n)], 1) for j in J]
    a, b, e = relaxed(s, c, d)[0], relaxed(s, c, d, rows)[0], min(np.dot(c, q) for q in F)
    assert a <= b + 1e-6 and b <= e + 1e-6

# ------------------------------------------------------------------------------------- the programs of the page, run as they stand there
cells = re.findall(r"\{\.cx-py[^\n]*\n```\{\.python\}\n(.*?)```", P.raw, re.S)
shown = re.findall(r"```\{\.cx-out\}\n(.*?)```", P.raw, re.S)
names = {}
for code, text in zip(cells, shown):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(code, "cell", "exec"), names)
    assert [v for v in out.getvalue().splitlines() if not v.startswith("[chart:")] == text.splitlines()
assert len(cells) == len(shown) == 4
P.says(f"{flow[()][1]:.1f} MW on line 2 before the loss of line 1", f"{flow[(0,)][1]:.1f} MW after it, with the outage factor", f"{flow[(0,)][1]:.1f} MW in the network without line 1", "[228.75 187.5 183.75] MW from Base, Mid and Peaker")
H, F = names["factors"](isle.a, isle.b, isle.x)
near(np.abs(F - lodf).max(), 0, 1e-9)

# one hundred lines: the network from the statement, the flows after each loss from the angles, the loop and the complete model again
n, m, draw = 50, 100, np.random.default_rng(1)
ring = np.tile(np.arange(n), 2)
big = Net(ring, (ring + np.repeat([1, 7], n)) % n, draw.uniform(0.1, 0.3, m), np.full(m, 100))
demand, price, most = draw.uniform(20, 100, n), draw.uniform(10, 100, n), np.where(np.arange(n) % 4, 0, 400)
near(demand.sum(), names["demand"].sum()), near((most > 0).sum(), 13)
normal, after = big.flows(np.eye(n) - 1 / n), np.stack([big.flows(np.eye(n) - 1 / n, (k,)) for k in range(m)])      # the balance holds, so the mean may be taken out
two_way = lambda G, top: (np.vstack([G, -G]), np.r_[top + G @ demand, top - G @ demand])
A0, b0 = two_way(normal, 100)
grid_lp = lambda A, b: linprog(price, A_ub=A, b_ub=b, A_eq=np.ones((1, n)), b_eq=[demand.sum()], bounds=list(zip(np.zeros(n), most)), method="highs")
A, b, path = A0, b0, []
while True:
    s = grid_lp(A, b)
    path.append(s.fun)
    f = after @ (s.x - demand)                                        # [lost line, line]
    k, l = np.unravel_index(np.abs(f).argmax(), f.shape)
    if abs(f[k, l]) <= 120 + 1e-6:
        break
    sign = np.sign(f[k, l])
    A, b = np.vstack([A, sign * after[k, l]]), np.r_[b, 120 + sign * after[k, l] @ demand]
pairs = [(k, l) for k in range(m) for l in range(m) if l != k]
rows, right = two_way(np.stack([after[k, l] for k, l in pairs]), 120)
whole = grid_lp(np.vstack([A0, rows]), np.r_[b0, right])
near(whole.fun, path[-1], 1e-3)
assert len(rows) == 19800
# why so few: the constraints with a price are at most as many as the outputs, and they prove the cost alone
plant, priced = most > 0, lambda y: np.abs(y) > 1e-9
row, floor, roof = priced(whole.ineqlin.marginals), priced(whole.lower.marginals[plant]), priced(whole.upper.marginals[plant])
assert 1 + row.sum() + floor.sum() + roof.sum() <= plant.sum() == 13
few = linprog(price[plant], A_ub=np.vstack([A0, rows])[row][:, plant], b_ub=np.r_[b0, right][row], A_eq=np.ones((1, 13)), b_eq=[demand.sum()], bounds=[(0 if a else None, 400 if b else None) for a, b in zip(floor, roof)])
near(few.fun, whole.fun, 1e-3)
P.says("The grid of 100 lines has 13 outputs to choose. So at most 13 constraints decide, balance and capacities included")
P.says(f"{len(path) - 1} of 19,800 N-1 limits written", f"{money(path[0], 0)} $/h without N-1 limits", f"{money(path[-1], 0)} $/h secure, after {len(path)} solves", f"{money(whole.fun, 0)} $/h with all limits written at the start", "builds a grid of 100 lines")

curve = json.loads(re.search(r'class="cx-chart">(\{.*?\})</script>', P.raw).group(1))
assert curve["x"] == list(range(125, 181, 5)) and curve["series"]["Without N-1 limits"] == [12675] * 12
for rating, value in zip(curve["x"], curve["series"]["Secure dispatch"]):
    rounds, used = play(rating / 100, worst)
    near(rounds[-1][0], value, 0.06)
    if rating % 10 == 0:
        P.says(f"{money(rounds[-1][0]):>10} $/h at {rating}%, limits written: {len(used)}")
P.says(f"infeasible at 120%, limits written: {len(low[1])}")

# ------------------------------------------------------------------------------------- the exercises
size, cost, need = (80, 70, 50), (800, 770, 600), 120
v, u, only = relaxed(size, cost, need)
S = {q: int(np.dot(cost, q)) for q in choices(size, need)}
v2, u2, _ = relaxed(size, cost, need, [((1, 1, 1), 2)])
P.answers("p-three", [v, u.sum(), min(S.values())])
near(np.abs(u - [1, 4 / 7, 0]).max(), 0, 1e-7), near(v2, 1370), near(np.abs(u2 - [0, 1, 1]).max(), 0, 1e-7)
assert only and min(S, key=S.get) == (0, 1, 1) and size[1] + size[2] == need and max(size) < need
for q in rng.uniform(0, 1, (20, 3)):
    near(np.dot(cost, q), 770 * q.sum() + 30 * q[0] - 170 * q[2], 1e-9)
near(770 * 2 - 170, 1370)
P.says("Units A (80 MW, $800), B (70 MW, $770) and C (50 MW, $600) are on or off, and at least 120 MW must be on", "returns $u = (0, 1, 1)$", "A costs $10 per megawatt, B $11 and C $12. All of A and $40/70 = 0.571$ of B give 120 MW, for $800 + 440 = 1,240$ dollars",
       "At the solution of the relaxation, the sum is only 1.571", "$770(u_A + u_B + u_C) + 30u_A - 170u_C$. By the cut, the first term is at least 1,540", "So the cost is at least $1,370, and B with C, which have exactly 120 MW, attain it")

tri = Net([0, 0, 1], [1, 2, 2], [1, 1, 1], [120, 220, 220])
_, F = tri.factors()
near(np.abs(F - [[-1, 1, -1], [1, -1, 1], [-1, 1, -1]]).max(), 0, 1e-9)
P.says("$\\tfrac13 / (1 - \\tfrac23) = 1$", "the loss of line 1‑2 gives 1 for line 1‑3 and $-1$ for line 2‑3, and the loss of line 2‑3 gives $-1$ for line 1‑2 and 1 for line 1‑3")
for P1, P2 in rng.uniform(0, 400, (20, 2)):
    p3 = np.array([P1, P2, -P1 - P2])
    near(np.abs(tri.flows(p3)[:, 0] - [(P1 - P2) / 3, (2 * P1 + P2) / 3, (P1 + 2 * P2) / 3]).max(), 0, 1e-9)
    near(np.abs(np.c_[tri.flows(p3, (1,)), tri.flows(p3, (2,)), tri.flows(p3, (0,))] - np.array([[P1, -P2, 0], [0, P1 + P2, P1], [P1 + P2, 0, P2]])).max(), 0, 1e-9)


def triangle(demand):
    """constraint generation by the worst limit: [(outputs, cost, largest excess)]"""
    cap, out, rows, right = np.array([120, 220, 220.0]), [], [], []
    G = {o: tri.flows(np.array([[1, 0], [0, 1], [-1, -1]]), o) for o in ((), (0,), (1,), (2,))}
    A, b = np.vstack([G[()], -G[()]]), np.r_[cap, cap]
    while True:
        s = linprog([10, 30], A_ub=np.vstack([A] + rows), b_ub=np.r_[b, right], A_eq=[[1, 1]], b_eq=[demand], bounds=(0, 400), method="highs")
        if s.status == 2:
            return out + [None], rows
        over = [(abs(G[(k,)][l] @ s.x) - 1.25 * cap[l], l, k) for k in range(3) for l in range(3) if l != k]
        out.append((s.x, s.fun, max(over)[0], sum(o[0] > 1e-6 for o in over)))
        if max(over)[0] < 1e-6:
            return out, rows
        _, l, k = max(over)
        rows.append(np.sign(G[(k,)][l] @ s.x) * G[(k,)][l]), right.append(1.25 * cap[l])


steps, rows = triangle(250)
P.answers("p-triangle", [steps[0][2], steps[-1][1]])
near(np.abs(steps[0][0] - [250, 0]).max(), 0, 1e-6), near(steps[0][1], 2500, 1e-6), near(np.abs(steps[1][0] - [150, 100]).max(), 0, 1e-6), near(np.abs(rows[0] - [1, 0]).max(), 0, 1e-9)
assert len(steps) == 2 and len(rows) == 1 and steps[0][3] == 1 and triangle(300)[0][-1] is None and triangle(275)[0][-1] is not None and 2 * 3 * 2 == 12
near(1.25 * 120, 150), near(1.25 * 220, 275)
P.says("The plant at bus 1 costs $10/MWh, the plant at bus 2 $30/MWh, and each can deliver 400 MW. The load at bus 3 is 250 MW. The normal limits are 120 MW on line 1‑2 and 220 MW on lines 1‑3 and 2‑3. The emergency ratings are 125% of these",
       "The load grows to 300 MW", "f_{12} &= \\tfrac13 (P_1 - P_2) \\\\ f_{13} &= \\tfrac13 (2P_1 + P_2) \\\\ f_{23} &= \\tfrac13 (P_1 + 2P_2)")
P.says("Without line 1‑3, line 1‑2 carries $f_{12} + f_{13} = P_1 \\le 150$, and line 2‑3 carries $P_1 + P_2 \\le 275$. Without line 2‑3, line 1‑2 carries $-P_2$, so $P_2 \\le 150$, and line 1‑3 carries $P_1 + P_2 \\le 275$. Without line 1‑2, the limits are $P_1 \\le 275$ and $P_2 \\le 275$",
       "$P_1 = 250$ and $P_2 = 0$ MW for $2,500. Without line 1‑3, line 1‑2 would carry 250 MW, 100 MW above its rating, and this is the only violation. Write $P_1 \\le 150$. Second solve: 150 and 100 MW for $4,500. All twelve limits hold",
       "whose rating is 275 MW. The limit $P_1 + P_2 \\le 275$ contradicts the balance $P_1 + P_2 = 300$")

size, cost, need = (100, 60, 50, 40), (1500, 600, 450, 320), 160
v, u, only = relaxed(size, cost, need)
S = {q: int(np.dot(cost, q)) for q in choices(size, need)}
own, point, one = relaxed(size, cost, need, [((1, 0, 0, 0), 1)])
P.answers("p-false", [min(S.values()), own])
near(v, 1520), near(np.abs(u - [0.1, 1, 1, 1]).max(), 0, 1e-7), near(u.sum(), 3.1, 1e-7), near(np.abs(point - [1, 0, 0.4, 1]).max(), 0, 1e-7)
assert only and one and min(S, key=S.get) == (1, 1, 0, 0) and [q for q in S if sum(q) >= 4] == [(1, 1, 1, 1)] and (0,) in covers(size, need) and (1, 2) in covers(size, need) and (1, 3) in covers(size, need)
near(S[(1, 1, 1, 1)], 2870)
fewest = linprog(np.ones(4), A_ub=[-np.array(size)], b_ub=[-need], bounds=(0, 1), method="highs").fun
near(fewest, 2, 1e-7)
v3, u3, one = relaxed(size, cost, need, [((1, 0, 0, 0), 1), ((0, 1, 1, 0), 1), ((0, 1, 0, 1), 1)])
near(v3, 2100), near(np.abs(u3 - [1, 1, 0, 0]).max(), 0, 1e-7)
assert one and [sum(size) - size[1] - size[i] for i in (2, 3)] == [140, 150] and sum(size[1:]) == 150
P.says("Units A (100 MW, $1,500), B (60 MW, $600), C (50 MW, $450) and D (40 MW, $320) are on or off, and at least 160 MW must be on. The LP relaxation has the solution $u = (0.1,\\ 1,\\ 1,\\ 1)$ and costs $1,520", "The relaxation needs 3.1 units", "the model reports an optimum of $2,870",
       "A and B alone have 160 MW and cost $2,100, which is the optimum", "Without A, only 150 MW are left. So $\\{A\\}$ is a cover and $u_A \\ge 1$ is valid, while the point has $u_A = 0.1$. The relaxation now has the solution $(1,\\ 0,\\ 0.4,\\ 1)$ and costs $2,000",
       "The covers $\\{B, C\\}$ and $\\{B, D\\}$, which leave 140 and 150 MW, raise it to $2,100 with A and B on", "so the number is at least 2", "The fractional point has 3.1 units on and satisfies the inequality")

fleet = load("island_units")
size, cost, need = np.array(fleet["pmax"], float), np.array(fleet["start"], float), 550
sets = np.array(list(itertools.product((0, 1), repeat=10)))
cover = sets[size.sum() - sets @ size < need]
v, u, _ = relaxed(size, cost, need)
closed = linprog(cost, A_ub=-np.vstack([size, cover]), b_ub=-np.r_[need, np.ones(len(cover))], bounds=(0, 1), method="highs").fun      # all cover inequalities at once
exact = min(sets[sets @ size >= need] @ cost)
P.answers("p-ten", [v, closed])
near(closed, exact, 1e-5), near(u[0], 0.2, 1e-7), near(np.abs(u[2:] - 1).max(), 0, 1e-7)
assert len(sets) == 1024 and fleet["unit"][0] == "B1" and size[0] == max(size) and {c / s for c, s, w in zip(cost, size, fleet["plant"]) if w == "Mid"} == {30}
P.says("The relaxation starts all small units and a fifth of the largest one, B1, for $14,600. The cover inequalities raise the bound to $21,600, and the integer optimum has the same cost", "the four Mid units cost $30 per megawatt", "Ten units have 1,024 subsets", "Units with a total of 550 MW must start at the least cost",
       "A set of units is a cover if the total size minus its own size is below 550 MW")
code = re.search(r"\{#p-ten\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(compile(code, "solution", "exec"), dict(names))
assert out.getvalue().split("\n")[:3] == ["14,600 $ for the relaxation", "21,600 $ when no cover inequality is violated", "21,600 $ for the integer optimum"], out.getvalue()

flow = gain[()] @ best - drawn[()]
double, split = [], []
for k, q in itertools.combinations(range(8), 2):
    direct = isle.flows(np.r_[best, 0, 0, 0] - D, (k, q))
    d = 1 - lodf[k, q] * lodf[q, k]
    if direct is None:
        split.append((k + 1, q + 1)), near(d, 0, 1e-9)
        continue
    fk, fq = (flow[k] + lodf[k, q] * flow[q]) / d, (flow[q] + lodf[q, k] * flow[k]) / d
    f = flow + lodf[:, k] * fk + lodf[:, q] * fq
    near(np.abs(np.delete(f - direct[:, 0], (k, q))).max(), 0, 1e-8)   # the formula of part (a) against the network without both lines
    f = np.abs(direct[:, 0])
    double.append((max(f - 1.25 * L), f[(f - 1.25 * L).argmax()], int((f - 1.25 * L).argmax()) + 1, k + 1, q + 1))
excess, most, l, k, q = max(double)
P.answers("p-two", [100 * 99 / 2 * 98, most])
assert split == [(3, 8), (4, 6)] and (l, k, q) == (7, 3, 6) and len(double) == 26
near(excess, 115, 0.3)
bad = sum(d[0] > 1e-6 for d in double)
P.says("For lines 3 and 8, the only ones at Lake, and for lines 4 and 6, the only ones at Harbor", "There are $100 \\cdot 99 / 2 = 4,950$ pairs, and each leaves 98 lines: 485,100 flows", f"Without lines 3 and 6, line 7 carries {most:.0f} MW, {excess:.0f} MW more than its rating of {1.25 * L[6]:.0f} MW. Of the {len(double)} pairs that leave the network connected, {bad} overload a line")
code = re.search(r"\{#p-two\}.*?```\{\.python\}\n(.*?)```", P.raw, re.S).group(1)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(compile(code, "solution", "exec"), dict(names))
assert out.getvalue().split() == f"{most:.0f} MW on line 7 without lines 3 and 6, {excess:.0f} MW too much".split(), out.getvalue()

# ------------------------------------------------------------------------------------- numbers that the page says more than once
def fleet_text(size, cost):
    return [f"{x} ({s} MW, ${c:,})" for x, s, c in zip("ABCD", size, cost)]


pairs = 100 * 99
P.says(f"returns a dispatch in which all {pairs:,} flows stay within their limits. Can", f"If all {pairs:,} flows of its solution stay within their limits, no secure", "For one hour and 100 lines, the complete model also solves in a moment",
       f"With Base at $P_1$, Mid at $P_2$ and Peaker at ${D.sum():.0f} - P_1 - P_2$", f"The limit $f_2 + \\tfrac23 f_1 \\le {1.25 * L[1]:.0f}$ becomes", "**At 120%.** With emergency ratings of 120%")
P.says(f"if {len(N) - len(written)} limits were never written", f"In the last round all {len(N)} limits are evaluated", f"after {len(log)} solves and with {len(written)} of the {len(N)} limits")

size, cost, need = (60, 50, 40), (600, 550, 480), 100                 # the three units of the page
v, u, _ = relaxed(size, cost, need)
v2, few = relaxed(size, cost, need, [((1, 1, 1), 2)])[0], min(sum(q) for q in choices(size, need))
point, cut = f"(1,\\ {u[1]:.1f},\\ 0)", "$u_A + u_B + u_C \\ge %d$" % few
assert P.text.count(point) == 4 and P.text.count(f"The LP relaxation has the solution $u = {point}$ and costs ${v:,.0f}.") == 2 and P.text.count(cut) == 5 and few == 2
P.says(f"Every choice of units with at least {need} MW must satisfy your linear inequality, and the point ${point}$ must violate it", f"the inequality {cut} is valid, and it is a cut for ${point}$", f"{cut} is valid [The sum of valid",
       "**cover inequality** $\\sum_{i \\in J} u_i \\ge 1$ is valid", "$u_A \\ge 1$ and $u_B + u_C \\ge 1$ are valid", f"is an integer in every solution, so it is at least {np.ceil(5 / 3):.0f}",
       "Units %s, %s and %s are on or off, and the capacity that is on must reach %d MW" % (*fleet_text(size, cost), need), f"No single unit reaches {need} MW, so every feasible choice has at least two units on: {cut}",
       f"With the cut the linear program returns A and C, for ${v2:,.0f}", f"Step 4. Every feasible choice satisfies the cut, so it removes only fractional points. The model with the cut is still a relaxation, and ${v2:,.0f} is a lower bound. Its solution is integer, so ${v2:,.0f} is also the cost")

size, need = (80, 70, 50), 120                                        # three other units, exercise 10.1
assert min(sum(q) for q in choices(size, need)) == 2
P.says(f"With the cut {cut}, the linear program returns", "the bounds $0 \\le u_i \\le 1$", "write the cost as 770 times the number of units", f"The largest unit has {max(size)} MW, so no unit reaches {need} MW alone, and at least two must be on: {cut}", "the third is at least $-170$")

s3 = np.abs(tri.factors()[0][:, 1])                                   # one megawatt from bus 1 to bus 3
near(np.abs(s3 - [1 / 3, 2 / 3, 1 / 3]).max(), 0, 1e-9)
P.says("For the loss of line 1‑3, send one megawatt from bus 1 to bus 3", "(a) A megawatt from bus 1 to bus 3 puts $\\tfrac23$ on line 1‑3 and $\\tfrac13$ on each of the others. So both factors for the loss of line 1‑3 are", "Least cost of a secure dispatch at 250 MW", "Every factor is 1 or $-1$")

size, cost, need = (100, 60, 50, 40), (1500, 600, 450, 320), 160      # the false cut
on, cut = relaxed(size, cost, need)[1].sum(), "$u_A + u_B + u_C + u_D \\ge %d$"
P.says(f"The relaxation needs {on:.1f} units. The number of units is an integer, so every feasible choice has at least {np.ceil(on):.0f}.", f"With {cut % np.ceil(on)} the model reports", f"At the cheapest point of the relaxation, {on:.1f} units are on",
       f"Reaching {size[0] + size[1]} MW takes the fewest units when the largest are used, all of A and all of B, so the number is at least {fewest:.0f}. The inequality {cut % round(fewest)} is valid")

for k, q in itertools.combinations(range(8), 2):                      # two lines lost: the two transfers of the solution give the flows of part (a)
    d = 1 - lodf[k, q] * lodf[q, k]
    if d > 1e-9:
        move = np.linalg.solve([[1 - share[k, k], -share[k, q]], [-share[q, k], 1 - share[q, q]]], [flow[k], flow[q]])
        near((1 - share[k, k]) * move[0], (flow[k] + lodf[k, q] * flow[q]) / d, 1e-7), near((1 - share[q, q]) * move[1], (flow[q] + lodf[q, k] * flow[k]) / d, 1e-7)
P.says("$(1 - s_{kk})\\Delta_k = f_k + s_{km}\\Delta_m$ and $(1 - s_{mm})\\Delta_m = f_m + s_{mk}\\Delta_k$. With $F_k = (1 - s_{kk})\\Delta_k$ and $F_m = (1 - s_{mm})\\Delta_m$", "all pairs of losses on a grid of 100 lines", "for the secure dispatch of this page, with emergency ratings of 125%")

# ------------------------------------------------------------------------------------- facts with a source, and the solver's model as the page writes it
P.says("reliability-primer_1.pdf), page 22", "typically less than a day", "clarification_endorsed.pdf), page 1", "& 0 \\le P_1 \\le 400 \\\\ & 0 \\le P_2 \\le 300 \\\\ & 0 \\le P_3 \\le 200", "\\min\\quad & 10P_1 + 40P_2 + 100P_3", "P_1 + P_2 + P_3 = 600", "Let the emergency ratings be 125% of the normal limits")
P.done()
