"""Numbers of session 7 (Course 2): each is computed here from the statement of the problem, then looked for on the page.

The toy system and the exercises: the extreme points and rays of the dual set by enumeration, and a Benders loop of its own that takes its cuts from
that list, compared with the best plan over all break points of the true cost. Meridia: the programs of the page are run as they stand there, and their
optimum is compared with the whole model solved by an interior-point method."""
import contextlib
import io
import itertools
import json
import os
import re
import time

import cvxpy as cp
import numpy as np
from page_numbers import SITE, Page, near

import course_tools


def table(name):
    with open(os.path.join(SITE, "assets", "learn", "courses", "data", name + ".json"), encoding="utf8") as f:
        return json.load(f)


course_tools._table = table
import meridia   # noqa: E402  (it reads the data through course_tools)

P = Page("large-scale-optimization/07-benders")
P.text = re.sub(r"\$\{([^$]*)\}\$", r"$\1$", P.text)          # braces around a whole formula keep it on one line
INF = float("inf")


# ------------------------------------------------------------------------------------- the dual set, by enumeration
def elements(W, q):
    """all extreme points and extreme rays (largest entry 1) of {pi >= 0, W' pi <= q}"""
    W, q = np.asarray(W, float), np.asarray(q, float)
    m, n = W.shape
    A, b, V, R = np.vstack([W.T, -np.eye(m)]), np.concatenate([q, np.zeros(m)]), set(), set()
    for S in itertools.combinations(range(n + m), m):
        M = A[list(S)]
        if abs(np.linalg.det(M)) > 1e-9:
            p = np.linalg.solve(M, b[list(S)])
            if np.all(A @ p <= b + 1e-9):
                V.add(tuple(np.round(p, 9) + 0.0))
    for S in itertools.combinations(range(n + m), m - 1):
        M = A[list(S)]
        if np.linalg.matrix_rank(M) == m - 1:
            d = np.linalg.svd(M)[2][-1]
            for r in (d, -d):
                if np.all(A @ r <= 1e-9):
                    R.add(tuple(np.round(r / np.abs(r).max(), 9) + 0.0))
    return sorted(V), sorted(R)


class Block:
    """one operating problem min q'y, W y >= h - T x, y >= 0 with one capacity x"""
    def __init__(self, q, W, T, h):
        self.q, self.W, self.T, self.h = (np.asarray(a, float) for a in (q, W, T, h))
        self.V, self.R = elements(W, q)

    def cut(self, p):
        """a multiplier as a cut: (constant, slope), theta >= constant - slope x"""
        return float(self.h @ p), float(self.T @ p)

    def reply(self, x):
        """operating cost and cut at x; the list of largest cuts, to see whether it is unique"""
        need = self.h - self.T * x
        r = max(self.R, key=lambda r: need @ r)
        if need @ r > 1e-9:
            return INF, self.cut(r), [self.cut(r) for r in self.R if need @ r > 1e-9]
        top = max(need @ v for v in self.V)
        most = [self.cut(v) for v in self.V if need @ v > top - 1e-9]
        return float(top), most[0], most

    def Q(self, x):
        return self.reply(x)[0]


def exchange(c, b, start=None):
    """Benders decomposition for one capacity: the rounds (plan, lower bound, cost of operation, cost of the plan, upper bound, cut)"""
    cuts, rays, best, log = [(0.0, 0.0)], [], INF, []
    while True:
        lo = max([0.0] + [k / a for k, a in rays])
        xs = [lo] + [x for (k, a), (l, d) in itertools.combinations(cuts, 2) if a != d for x in [(k - l) / (a - d)] if x > lo]
        value = {x: c * x + max(k - a * x for k, a in cuts) for x in xs}
        low = min(value.values())
        x = min(value, key=value.get)
        assert sum(v < low + 1e-9 for v in value.values()) == 1           # the master's plan is unique
        if start is not None:
            x, low, start = start, -INF, None                             # a plan of the reader's own: no lower bound
        q, k, all_ = b.reply(x)
        best = min(best, c * x + q)
        log.append((x, low, q, c * x + q, best, k))
        if best - low < 1e-9:
            return log
        (cuts if q < INF else rays).append(k)


def optimum(c, b, top=400):
    """the best plan over all points where the true cost can bend, a method without cuts"""
    line = [b.cut(v) for v in b.V] + [(0.0, 0.0)]
    xs = {0.0, float(top)} | {(k - l) / (a - d) for (k, a), (l, d) in itertools.combinations(line, 2) if a != d} | {b.cut(r)[0] / b.cut(r)[1] for r in b.R if b.cut(r)[1] > 0}
    cost = {x: c * x + b.Q(x) for x in xs if 0 <= x <= top}
    x = min(cost, key=cost.get)
    assert sum(v < cost[x] + 1e-9 for v in cost.values()) == 1            # one optimal plan
    return x, cost[x]


def solver(b, x):
    """operating cost from a solver, not from the dual list"""
    y = cp.Variable(len(b.q), nonneg=True)
    p = cp.Problem(cp.Minimize(b.q @ y), [b.W @ y >= b.h - b.T * x])
    p.solve(solver=cp.HIGHS)
    return p.value


money = lambda v: f"{v:,.0f}"


# ------------------------------------------------------------------------------------- the toy system: vote, lab, Example 7.1
def toy(D=90, old=60, run=10, old_run=40):
    return Block([run, old_run], [[1, 1], [-1, 0], [0, -1]], [0, 1, 0], [D, 0, -old])


b, c = toy(), 25
log = exchange(c, b)
x, low, q, cost, best, k = (list(col) for col in zip(*log))
assert x == [0, 30, 120, 90] and [b.reply(v)[2] for v in x[:3]] == [[a] for a in k[:3]]               # the three replies that become cuts are unique
near(optimum(c, b)[0], 90), near(optimum(c, b)[1], best[-1])
for t in range(0, 151, 5):
    if t >= 30:
        near(b.Q(t), solver(b, t), 1e-6)
    else:
        assert b.Q(t) == INF and solver(b, t) in (None, INF)
P.says(f"After two rounds the best plan costs ${money(best[1])}, and no plan can cost less than ${money(low[1])}", f"The new plan costs more than ${money(best[1])}",
       f"The lower bound falls below ${money(low[1])}", f"The upper bound rises above ${money(best[1])}", f"may turn out to cost more than ${money(best[1])}")
assert cost[2] > best[1] and best[2] == best[1] and low[2] > low[1] and P.raw.count('#v-round data-answer="B"') == 1
P.says(r"& 10P_1 + 40P_2 \\", r"P_1 + P_2 \ge 90", r"{-P_1} \ge -x", r"{-P_2} \ge -60", "The demand is 90 MW", "costs $25 per megawatt for that hour and runs at $10/MWh", "has 60 MW at $40/MWh")
says = {0: "no dispatch: x ≥ 30", 1: f"${money(q[1])}, one more MW saves $30: θ ≥ 3,600 − 30x", 2: f"${money(q[2])}, one more MW saves nothing: θ ≥ 900", 3: f"${money(q[3])}"}
for i in range(4):
    shown = [f"${money(v)}" if v < INF else "none" for v in (cost[i], best[i])]
    P.says(f"<tr><td>{i + 1}</td><td>{x[i]:.0f} MW</td><td>${money(low[i])}</td><td>{says[i]}</td><td>{shown[0]}</td><td>{shown[1]}</td></tr>")
assert k == [(30, 1), (3600, 30), (900, 0), (900, 0)]
P.says(r"$x \ge 30$, $\theta \ge 3,600 - 30x$ and $\theta \ge 900$")                                   # what the planners learned
P.says(r"\theta \ge 90\pi_1 - x\pi_2 - 60\pi_3", "gives $0 \\ge 30 - x$, so the ray is $(1, 1, 1)$ and the feasibility cut is $x \\ge 30$")
P.says(f"$x^2 = {x[1]:.0f}$ and the lower bound $25 \\cdot 30 = {money(low[1])}$", f"$Q(30) = {money(q[1])}$, with $\\pi = (40, 30, 0)$", f"The plan costs ${money(cost[1])}$, which is the first upper bound")
P.says(f"$x^3 = {x[2]:.0f}$, with the lower bound ${money(low[2])}$. Now $Q(120) = {money(q[2])}$ with $\\pi = (10, 0, 0)$", f"The plan costs ${money(cost[2])}$, so the upper bound stays at ${money(best[2])}$")
P.says(f"$x^4 = {x[3]:.0f}$, and the lower bound is $2,250 + 900 = {money(low[3])}$. With $Q(90) = {money(q[3])}$ the plan costs ${money(cost[3])}$")
near(25 * 90, 2250)
P.says(r"The planners minimize $25x + \theta$", r"with $\pi = (40, 30, 0)$ and the cut $\theta \ge 3,600 - 30x$", "A megawatt costs 25 and lowers the estimate by 30", r"with $\pi = (10, 0, 0)$ and the cut $\theta \ge 900$", "$x = 90$ MW is optimal")

# Example 7.2: the six cuts, and the three of them that are ever a reply; the bound of the theorem
assert b.V == [(0, 0, 0), (10, 0, 0), (40, 30, 0)] and sorted(b.R) == [(0, 0, 1), (0, 1, 0), (1, 1, 1)]
assert [b.cut(v) for v in b.V] == [(0, 0), (900, 0), (3600, 30)] and [b.cut(r) for r in b.R] == [(-60, 0), (0, 1), (30, 1)]
P.says("$(0, 0, 0)$, $(10, 0, 0)$ and $(40, 30, 0)$ give the cuts $\\theta \\ge 0$, $\\theta \\ge 900$ and $\\theta \\ge 3,600 - 30x$", "$(1, 1, 1)$, $(0, 1, 0)$ and $(0, 0, 1)$ give $x \\ge 30$, $x \\ge 0$ and $0 \\ge -60$",
       "These six inequalities describe the operation completely", "there are six", r"$\pi_1 - \pi_2 \le 10$, $\pi_1 - \pi_3 \le 40$ and $\pi \ge 0$")
assert len(log) <= 1 + len(b.V) + len(b.R)
replies = {(b.Q(t) < INF,) + k1 for t in np.arange(0, 301, 0.5) for k1 in b.reply(t)[2]}               # over all plans, ties included
assert replies == {(False, 30, 1), (True, 3600, 30), (True, 900, 0)}
P.says(r"Only three of them ever occur as replies, whatever the plan: $x \ge 30$, $\theta \ge 3,600 - 30x$ and $\theta \ge 900$. The exchange needed these three, together with $\theta \ge 0$, which the master contained from the start")

# the note on the dual at 30 MW: the whole ray is optimal there, and its other points give weaker cuts at every larger plan
for t in (0.5, 1, 20):
    p = np.array([40, 30, 0]) + t * np.array([1, 1, 1])
    k0, a0 = b.cut(p)
    assert np.all(b.W.T @ p <= b.q + 1e-9)
    near(k0 - 30 * a0, b.Q(30))
    assert all(k0 - a0 * z < 3600 - 30 * z for z in range(31, 151))
y = cp.Variable(2, nonneg=True)
row = b.W @ y >= b.h - b.T * 30
cp.Problem(cp.Minimize(b.q @ y), [row]).solve(solver=cp.CLARABEL)
assert row.dual_value[2] > 0.5                                                                          # an interior-point solver does stop farther out
P.says("At 30 MW every point of the ray from $(40, 30, 0)$ along $(1, 1, 1)$ is an optimal dual solution")

# the flawed answer, the ledger, the questions
P.says("with a building cost of $25 per megawatt by Benders decomposition, starting from $x = 0$ with $\\theta \\ge 0$", "The slope is $-30$, so the cut is $\\theta \\ge 3,600 - 30x$", "The next cut, $\\theta \\ge 900$, gives $x = 90$",
       "An optimality cut $\\theta \\ge 3,600 - 30x$ from a dual extreme point, or a feasibility cut $x \\ge 30$ from a dual ray")
P.says(f"At $x = 30$ operation costs ${money(q[1])} and the plan ${money(cost[1])} in total", f"The master now returns $x = 120$ with a value of ${money(low[2])}", "cannot serve 90 MW with 60 MW")
P.says(f"At $x = 120$ operation costs ${money(q[2])} and the plan ${money(cost[2])} in total, so the upper bound is now ${money(cost[2])} and the gap is ${money(cost[2] - low[2])}")      # the wrong line
P.says(f"still ${money(best[2])}, and the gap is ${money(best[2] - low[2])}", f"gives $x = 90$ and ${money(best[3])} for both bounds")
P.says("a lower bound: 3,000, then 3,150", "the upper bound: 3,450, then 3,150", "The master jumped from 30 to 120 MW and came back to 90")
own = exchange(c, b, start=60)
assert [r[0] for r in own] == [60, 120, 90] and len(own) == len(log) - 1
P.says("Starting at 60 MW in the example saves one round", r"The reply at 120 MW corrected this with the cut $\theta \ge 900$, and that cut led to the best plan in round 4")


# ------------------------------------------------------------------------------------- the exercises by hand
two = Block([10, 30, 60], [[1, 1, 1], [-1, 0, 0], [0, -1, 0], [0, 0, -1]], [0, 1, 0, 0], [100, 0, -50, -40])
log2 = exchange(25, two)
x2, low2, q2, cost2, best2, k2 = (list(col) for col in zip(*log2))
assert x2 == [0, 10, 90, 50] and all(len(two.reply(v)[2]) == 1 for v in x2[1:3])
near(optimum(25, two)[0], 50), near(optimum(25, two)[1], 3250)
for v in x2[1:]:
    near(two.Q(v), solver(two, v), 1e-6)
P.answers("p-two", [x2[2], low2[2], best2[-1]])
P.says("New capacity costs $25 per megawatt and runs at $10/MWh. Two existing plants have 50 MW at $30/MWh and 40 MW at $60/MWh. The demand is 100 MW", "saves 50: $", "The two cuts meet at $x = 50$")
assert k2[:3] == [(10, 1), (4500, 50), (3000, 20)] and best2[1:] == sorted(best2[1:], reverse=True) and len(set(best2)) == 4       # it falls in every round
P.says("The old plants can supply only 90 MW, so the feasibility cut is $x \\ge 10$", f"$x = 10$, lower bound {money(low2[1])}", f"$Q(10) = 100 + 1,500 + 2,400 = {money(q2[1])}$", "$\\theta \\ge 4,500 - 50x$. The upper bound is " + money(best2[1]),
       f"at $x = 90$, lower bound {money(low2[2])}. There $Q(90) = 900 + 300 = {money(q2[2])}$", "$\\theta \\ge 3,000 - 20x$. The plan costs " + money(cost2[2]), f"$1,250 + 2,000 = {money(low2[3])}$", f"$Q(50) = 500 + 1,500 = {money(q2[3])}$ the plan costs {money(cost2[3])}")

# the line: rows balance A, balance B, capacity A, capacity B, line; columns P_A, P_B, f
W, T, h = np.array([[1, 0, -1], [0, 1, 1], [-1, 0, 0], [0, -1, 0], [0, 0, -1.0]]), np.array([[0, 0], [0, 0], [1, 0], [0, 1], [0, 0.0]]), np.array([50, 60, 0, 0, -20.0])
_, rays = elements(W, [1, 1, 1])
cut_of = {r: (tuple(np.array(r) @ T), float(h @ np.array(r))) for r in rays}
assert cut_of[(1, 1, 1, 1, 0)] == ((1, 1), 110) and cut_of[(0, 1, 0, 1, 1)] == ((0, 1), 40) and cut_of[(1, 0, 1, 0, 0)] == ((1, 0), 50)
for plan, ray in (((60, 45), (1, 1, 1, 1, 0)), ((100, 30), (0, 1, 0, 1, 1))):
    broken = [r for r, (a, rhs) in cut_of.items() if rhs - np.dot(a, plan) > 1e-9]
    assert broken == [ray], broken                                                                      # one certificate, up to scale
P.says("region A needs 50 MW and region B 60 MW", "A line carries up to 20 MW from A to B", r"P_A - f &\ge 50 \\ P_B + f &\ge 60 \\ -P_A &\ge -x_A \\ -P_B &\ge -x_B \\ -f &\ge -20", "$(x_A, x_B) = (60, 45)$, then $(100, 30)$", "For $(60, 45)$", "For $(100, 30)$")
P.answers("p-line", [cut_of[(1, 1, 1, 1, 0)][1], cut_of[(0, 1, 0, 1, 1)][1]])
P.says("$r = (1, 1, 1, 1, 0)$", "$0 \\ge 110 - x_A - x_B$: the plants have only 105 MW in total for a demand of 110", "$r = (0, 1, 0, 1, 1)$", "$r = (0, 1, 0, 1, 1)$: $0 \\ge 60 - x_B - 20$, so $x_B \\ge 40$", "$(1, 0, 1, 0, 0)$, gives $x_A \\ge 50$")
for xa, xb in itertools.product(range(0, 141, 5), range(0, 101, 5)):                                    # the three cuts describe exactly the plans that work
    f = cp.Variable(3, nonneg=True)
    if (xa * 7 + xb) % 9 == 0:                                                                          # a sample of the grid is enough
        p = cp.Problem(cp.Minimize(0), [W @ f >= h - T @ np.array([xa, xb])])
        p.solve(solver=cp.HIGHS)
        assert (p.status == "optimal") == (xa + xb >= 110 and xb >= 40 and xa >= 50), (xa, xb, p.status)

# which replies survive: (a) building cost 35, (b) demand 100, (c) existing plant at 30
(xa, ca), (xb, cb), (xc, cc) = optimum(35, b), optimum(25, toy(D=100)), optimum(25, toy(old_run=30))
assert (xa, xb, xc) == (30, 100, 30)
P.answers("p-survive", [ca, cb, cc])
P.says("(a) the building cost rises to $35 per megawatt; (b) instead, the demand rises to 100 MW; (c) instead, the running cost of the existing plant falls to $30/MWh", r"Now $\pi_1 - \pi_3 \le 30$ is a dual constraint, and $(40, 30, 0)$ violates it", "The optimum is $x = 30$ with")
new = toy(D=100)
assert new.V == b.V and new.R == b.R and [new.cut(p) for p in ((1, 1, 1), (40, 30, 0), (10, 0, 0))] == [(40, 1), (4000, 30), (1000, 0)]
P.says(f"gives $x = 30$ and $1,050 + 2,700 = {money(ca)}$", "$x \\ge 40$, $\\theta \\ge 4,000 - 30x$ and $\\theta \\ge 1,000$", f"$x = 100$ and $2,500 + 1,000 = {money(cb)}$")
cheap = toy(old_run=30)
assert (40, 30, 0) not in cheap.V and 40 - 0 > 30 and max(k1 - a1 * 30 for k1, a1 in ((3600, 30), (900, 0))) == 2700
assert min(25 * z + max(3600 - 30 * z, 900) for z in np.arange(30, 151)) == 3150                        # the bound the old cuts would report
P.says(f"claims an operating cost of 2,700 at $x = 30$, but the true cost is $300 + 1,800 = {money(cheap.Q(30))}$", f"$750 + 2,100 = {money(cc)}$, below the value 3,150")

# load shedding at the price V: a third way to serve, with cost V
shed = lambda V: Block([10, 40, V], [[1, 1, 1], [-1, 0, 0], [0, -1, 0]], [0, 1, 0], [90, 0, -60])
full = lambda V: {z: 25 * z + shed(V).Q(z) for z in range(0, 151)}
price = min(V for V in range(11, 60) if full(V)[90] <= min(full(V).values()) + 1e-9)
P.answers("p-limit", [price])
assert min(full(34), key=full(34).get) == 0 and shed(34).Q(0) == 34 * 90 and all(full(V)[90] <= min(full(V).values()) + 1e-9 for V in (35, 36, 50, 1000))
P.says("costs $25 + 10 = 35$ dollars from new capacity built for it, 40 from the existing plant", r"For $V \ge 35$ no source is cheaper than new capacity, and $x = 90$ stays optimal. For $V < 35$ the cheapest plan builds nothing and sheds the whole demand")
for V in (100, 1000):
    s = shed(V)
    assert np.all(s.W.T @ (V * np.ones(3)) <= s.q + 1e-9)                                               # (a) V r is dual feasible
    near(s.cut(V * np.ones(3))[0], 30 * V), near(s.cut(V * np.ones(3))[1], V)
    assert all(max(0, 30 - z) <= (25 * z + s.Q(z)) / V + 1e-9 for z in np.arange(0, 151, 0.5))            # (b) violation at most C / V


# ------------------------------------------------------------------------------------- Meridia: the programs of the page
cells = re.findall(r"```\{\.python\}\n(.*?)```", P.raw, re.S)
names, printed = {}, []
for cell in cells:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(cell, "cell", "exec"), names)
    printed.append(out.getvalue())
assert len(cells) == 5 and meridia.VOLL == 10_000
P.says("at $10,000/MWh")
runs, m = names["runs"], meridia.mini(regions=3, weeks=12)
assert (m.periods, m.step, len(m.regions), len(m.blocks)) == (56, 3, 3, 12)
P.says("three regions and twelve weeks", "three-hour period", "all 56 periods", "into its 56 periods", f"on the {12 * m.periods} blocks", f"grows by {12 * m.periods} cuts")
rounds = {s: len(runs[s]) for s in runs}
failed = {s: [i for i, r in enumerate(runs[s]) if r[2] == INF] for s in runs}
assert failed[True] == [] and failed[False] == list(range(9))
P.says(f"{rounds[True]} rounds, 0 infeasible plans", f"{rounds[False]} rounds, 9 infeasible plans")
for s in (True, False):                                                                                 # bounds valid in every round, and the same optimum from an interior-point method
    c1, A, rhs, ub = meridia.whole(meridia.mini(regions=3, weeks=12, shed=s))
    z = cp.Variable(len(c1), nonneg=True)
    has = np.isfinite(ub)
    p = cp.Problem(cp.Minimize(c1 @ z), [A @ z >= rhs, z[has] <= ub[has]])
    p.solve(solver=cp.CLARABEL)
    lows, bests = np.array([r[1] for r in runs[s]]), np.array([r[3] for r in runs[s]])
    near(p.value, bests[-1], 0.02), near(p.value, lows[-1], 0.02)
    assert np.all(np.diff(lows) >= -1e-6) and np.all(lows <= p.value + 0.02) and np.all(bests >= p.value - 0.02)
    P.says(f"bounds {lows[-1]:,.1f}, {bests[-1]:,.1f} M$/yr whole model {p.value:,.1f} M$/yr")
costs, bests = (np.array([r[i] for r in runs[True]]) for i in (2, 3))
P.says(f"{(costs[1:] > bests[:-1]).sum()} of {len(costs)} plans cost more than the best one before")

# another path of the solver, every program from scratch and the columns of the master in another order: the counts move by one or two, the conclusion stays
def scratch(m, seed):
    n, B, rng = len(m.cx), len(m.blocks), np.random.default_rng(seed)
    rows, right, best, k = np.zeros((0, n + B)), [], INF, 0
    while True:
        p, z, k = rng.permutation(n + B), np.empty(n + B), k + 1
        master = meridia.lp(np.r_[m.cx, np.ones(B)][p], rows[:, p], right, np.r_[m.ux, np.full(B, INF)][p])
        z[p] = master.x
        back = [meridia.lp(blk.q, blk.W, blk.h - blk.T @ z[:n]) for blk in m.blocks]
        works = [r.status == "optimal" for r in back]
        best = min(best, m.cx @ z[:n] + sum(r.cost if ok else INF for r, ok in zip(back, works)))
        if best - master.cost <= 1e-6 * master.cost:
            return k
        pi = [r.dual if ok else r.ray for r, ok in zip(back, works)]
        rows = np.vstack([rows] + [np.r_[blk.T.T @ v, ok * (np.arange(B) == i)] for i, (blk, v, ok) in enumerate(zip(m.blocks, pi, works))])
        right = right + [blk.h @ v for blk, v in zip(m.blocks, pi)]


for seed in (1, 2):
    other = {s: scratch(meridia.mini(regions=3, weeks=12, shed=s), seed) for s in (True, False)}
    assert all(abs(other[s] - rounds[s]) <= 2 for s in other) and other[True] - other[False] > 5, other
P.says(f"The run without load shedding needs fewer rounds, {rounds[False]} compared with {rounds[True]}", "With another version of the solver the numbers can be one or two higher or lower")

# why the failing plans teach more: an extreme ray lives in one period, an optimality cut adds up all 56
firm, per_period = meridia.mini(regions=3, weeks=12, shed=False), 0
for i in failed[False]:
    for blk in firm.blocks:
        r = meridia.lp(blk.q, blk.W, blk.h - blk.T @ runs[False][i][0])
        if r.status != "optimal":
            touched = {t for t, part in enumerate(np.split(r.ray, firm.periods)) if np.abs(part).max() > 1e-9}
            assert len(touched) == 1, touched
            per_period += 1
assert per_period > 20
found = [int(line.split()[1]) for line in printed[4].splitlines()]                                       # the solution of the exercise
P.answers("p-periods", found)
P.says(f"now takes {found[0]} rounds instead of {rounds[True]}, and the other takes {found[1]} instead of {rounds[False]}")
assert rounds[True] - rounds[False] > 8 and abs(found[0] - found[1]) <= 2

# the whole model takes less time than the loop
def clock(f):
    best_time = INF
    for _ in range(3):
        t = time.perf_counter()
        f()
        best_time = min(best_time, time.perf_counter() - t)
    return best_time


fresh = lambda: meridia.mini(regions=3, weeks=12)
one, w = fresh(), meridia.whole(fresh())
assert clock(lambda: meridia.lp(*w)) < clock(lambda: names["benders"](one.cx, one.ux, fresh().blocks))
P.says("the solver finishes the whole model in less time than the loop")
P.done()
