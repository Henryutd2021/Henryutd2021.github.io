"""Numbers of session 17: every plan by enumeration of the on-off states, every relaxation by a linear program, the smallest M as a
maximum over the plans with u = 1; and once more with the mixed-integer solver of SciPy."""
import itertools

import numpy as np
from course_tools import load as data
from page_numbers import Page, near
from scipy.optimize import LinearConstraint, linprog, milp

P = Page("energy-optimization/17-integers")


def hour(D, M, cost=(50, 20), fixed=1000, most=(100, 200), least=60, fix=None, whole=False, waste=False):
    """one hour with a simple unit and a unit with an on-off variable: (cost, u, output of the unit), None if infeasible.
    whole: u is an integer; fix: u is given; otherwise the relaxation. waste: served >= needed instead of an equation"""
    A = [[1, 1, 0], [0, 1, -M], [0, -1, least]]
    lo, hi = ([D, -np.inf, -np.inf], [np.inf if waste else D, 0, 0])
    bounds = [(0, most[0]), (0, most[1]), (0, 1) if fix is None else (fix, fix)]
    r = milp([*cost, fixed], constraints=LinearConstraint(A, lo, hi), integrality=[0, 0, int(whole)], bounds=tuple(zip(*bounds)))
    return (r.fun, r.x[2], r.x[1]) if r.status == 0 else None


def hand(D, M=np.inf, cost=(50, 20), fixed=1000, most=(100, 200), least=60):
    """the same with whole u, without a solver: the cheaper of the two states (the unit with the fixed cost has the cheaper energy)"""
    plans = [(D * cost[0], 0)] if D <= most[0] else []
    p = min(D, most[1], M)
    if p >= least and D - p <= most[0]:
        plans.append((fixed + cost[1] * p + cost[0] * (D - p), 1))
    return min(plans) if plans else None


# the vote and the example
off, on = hour(70, 200, fix=0)[0], hour(70, 200, fix=1)[0]
near(off, 3500), near(on, 2400), near(hand(70)[0], 2400)
P.says(f"$70 \\cdot 50 = {off:,.0f}$ dollars", f"$1{{,}}000 + 70 \\cdot 20 = {on:,.0f}$ dollars", f"the best plan costs ${off - on:,.0f} less", "It is $70/200$")
z, u, p = hour(70, 200)
near(z, 1750), near(u, 0.35), near(p, 70)
P.says(f"$20 + 1{{,}}000/200 = {20 + 1000 / 200:.0f}$ dollars", f"$u = 70/200 = {u:.2f}$", f"= 70 \\cdot 25 = {z:,.0f}$ dollars", f"The bound is ${on - z:.0f} too low, and the rounded plan is ${off - on:,.0f} too expensive")
z30, u30, _ = hour(30, 200)
near(hour(30, 200, whole=True)[0], 1500), near(hour(30, 200, fix=0)[0], 1500)
assert hour(30, 200, fix=1) is None
P.says(f"the relaxation gives $u = {u30:.2f}$ and ${z30:.0f}. After rounding to 0, A serves the load for $1,500")
assert hour(59, 200, whole=True, waste=True)[0] < hour(59, 200, whole=True)[0] - 1     # with an inequality B would run at 60 MW and waste one
P.says("for a load of 59 MW, unit B could produce 60 MW and waste one", "the mean of 0 and 60 MW is 30 MW")

# one inequality for each forbidden combination, for up to six variables
for n in range(1, 7):
    for a in itertools.product((0, 1), repeat=n):
        for v in itertools.product((0, 1), repeat=n):
            left = sum(1 - x for x, k in zip(v, a) if k) + sum(x for x, k in zip(v, a) if not k)
            assert (left >= 1) == (v != a) and left == sum(x != k for x, k in zip(v, a))
SAYS = {"B and C never run together. | B and C on | $u_B + u_C \\le 1$": (lambda b, c, d: not (b and c), lambda b, c, d: b + c <= 1),
        "At least one of the three units runs. | all three off | $u_B + u_C + u_D \\ge 1$": (lambda b, c, d: b or c or d, lambda b, c, d: b + c + d >= 1),
        "At most two of the three units run. | all three on | $u_B + u_C + u_D \\le 2$": (lambda b, c, d: not (b and c and d), lambda b, c, d: b + c + d <= 2),
        "If B runs, C or D must run. | B on, C and D off | $u_B \\le u_C + u_D$": (lambda b, c, d: not b or c or d, lambda b, c, d: b <= c + d),
        "D runs only if B and C both run. | D on, B or C off | $u_D \\le u_B$ and $u_D \\le u_C$": (lambda b, c, d: not d or (b and c), lambda b, c, d: d <= b and d <= c),
        "If B and C both run, D must run. | B and C on, D off | $u_B + u_C - u_D \\le 1$": (lambda b, c, d: not (b and c) or d, lambda b, c, d: b + c - d <= 1)}
eight = list(itertools.product((0, 1), repeat=3))
for text, (sentence, constraint) in SAYS.items():
    P.says(f"| {text} |")
    assert all(bool(sentence(*v)) == constraint(*v) for v in eight), text
assert all((2 * d <= b + c) == (d <= b and d <= c) for b, c, d in eight) and 2 * 0.5 <= 1 + 0 and not 0.5 <= 0
P.says("$2u_D \\le u_B + u_C$", "this line allows $u_D = 0.5$")
# "always in the same state": no numbers a, b with a v <= b at (0,0), (1,1) and a v >= b + 1 at (0,1), (1,0)
assert linprog([0, 0, 0], A_ub=[[0, 0, -1], [1, 1, -1], [0, -1, 1], [-1, 0, 1]], b_ub=[0, 0, -1, -1], bounds=[(None, None)] * 3).status == 2
for b, c, words in ((0, 0, "off</td><td>off</td><td>allowed</td><td>holds</td><td>holds"), (0, 1, "off</td><td>on</td><td>allowed</td><td>violated</td><td>holds"),
                    (1, 0, "on</td><td>off</td><td>forbidden</td><td>violated</td><td>violated"), (1, 1, "on</td><td>on</td><td>allowed</td><td>holds</td><td>holds")):
    P.says(words)
    assert [not b or c, b == c, b <= c] == [w in ("allowed", "holds") for w in words.replace("</td><td>", " ").split()[2:]]

# the least cost jumps; both bounds are straight lines
near(hand(59)[0], 2950), near(hand(60)[0], 2200), near(hour(59, 200, whole=True)[0], 2950), near(hour(60, 200, whole=True)[0], 2200)
P.says("It is $2,950 at 59 MW and $2,200 at 60 MW, so one more megawatt saves $750", "the cost falls from $3,000 to $2,200")
for D in range(1, 121):
    near(hour(D, 200)[0], 25 * D), near(hour(D, 1000)[0], 21 * D), near(hour(D, 200, whole=True)[0], hand(D)[0], 1e-6)
X, Y = (lambda d: 70 + 3.45 * d), (lambda c: 268 - 0.066 * c)          # the drawing: 3.45 units for 1 MW, 0.066 for 1 dollar
at = lambda d, c: f"{X(d):.1f}".rstrip("0").rstrip(".") + " " + f"{Y(c):.1f}".rstrip("0").rstrip(".")
P.says(f"M{at(0, 0)}L{at(60, 3000)}M{at(60, 2200)}L{at(120, hand(120)[0])}", f"M{at(0, 0)}L{at(120, hour(120, 200)[0])}", f"M{at(0, 0)}L{at(120, hour(120, 1000)[0])}")
for c in (off, on, z, hour(70, 1000)[0]):
    P.says('cx="%s" cy="%s"' % tuple(at(70, c).split()))
X, Y = (lambda s: 74 + 330 * s), (lambda mw: 262 - 1.12 * mw)          # the plane of u and the output
P.says(f"M{at(0, 0)}L{at(0.2, 200)}L{at(1, 200)}L{at(1, 60)}Z", f"M{at(0, 0)}L{at(1, 200)}L{at(1, 60)}Z", 'cx="%s" cy="%s"' % tuple(at(0.35, 70).split()), 'cx="%s" cy="%s"' % tuple(at(0.07, 70).split()))


# the smallest valid M: the largest value of a x - b over the points with u = 1
def smallest(a, b, bounds, A_eq=None, b_eq=None):
    return -linprog(-np.array(a, float), A_eq=A_eq, b_eq=b_eq, bounds=bounds).fun - b


near(smallest([0, 1], 0, [(None, None), (60, 200)]), 200)
near(smallest([0, 1], 0, [(0, 100), (60, 200)], [[1, 1]], [70]), 70)
P.says("$P_B \\le Mu$ has $M^\\star = 200$ from the limit alone, and $M^\\star = 70$ if the balance at 70 MW is taken into account too")
for name, a, b, bounds, says in (("1", [1], 0, [(0, 1)], "1"), ("2", [-1], -50, [(0, 90)], "50"), ("3", [1, 1], 150, [(0, 200), (0, 90)], "140")):
    M = smallest(a, b, bounds)
    near(M, float(says))
    P.says(f"| {name} | {says} |")
P.says("$P_B = 200$ and $P_C = 90$ with $z = 1$, together 290")
for D in range(5, 301, 5):                                            # valid exactly from M* on; and the bound falls as M grows
    best, need, last = hand(D)[0], min(200, D) if D >= 60 else None, np.inf
    for M in (20, 60, 65, 70, 100, 150, 199, 200, 300, 1000):
        r, valid = hour(D, M), need is None or M >= need
        whole = hour(D, M, whole=True)
        assert (whole is not None and abs(whole[0] - best) < 1e-6) == valid, (D, M)
        if valid:
            assert r[0] <= min(best, last) + 1e-7
            last = r[0]

# the table behind the lab, and the lines of the cell
for D, M, first in ((70, 1000, "u = 0.07"), (70, 200, "u = 0.35"), (70, 70, "u = 1"), (110, 1000, "u = 0.11"), (30, 200, "u = 0.15")):
    z, u, _ = hour(D, M)
    r = hour(D, M, fix=round(u))
    assert f"u = {u:.2f}".replace("1.00", "1") == first
    P.says(f"<td>{D} MW</td><td>{M:,}</td><td>{first}</td><td>${z:,.0f}</td><td>${hand(D)[0]:,.0f}</td><td>{'$%s' % format(round(r[0]), ',') if r else 'not feasible'}</td>")
for D, M in ((70, 1000), (70, 200), (70, 70), (70, 60), (30, 1000), (30, 200), (30, 30)):
    z, u, _ = hour(D, M)
    near(hour(D, M, whole=True)[0], hand(D, M)[0], 1e-6)
    P.says(f"{z:5,.0f} {hand(D, M)[0]:6,.0f} {D:4d} {M:5,d} {abs(u):4.2f}")
P.says(f"With $M = 60$ the program reports ${hand(70, 60)[0]:,.0f} as its optimum", "rises from 1,470 to 1,750 and 2,400 as $M$ falls from 1,000 to 200 and 70")
P.says("the relaxation gives only $1,470, a weaker bound", "enclose the optimum between $1,750 and $3,500", "1,750 with $M = 200$, 1,470 with $M = 1{,}000$; the optimum is 2,400")

# five units: the 32 states one by one, each with its cheapest dispatch; the relaxation as a linear program
units = data("island_units")
name = [str(n) for n in units["unit"]]
low, high, run, fixed = (np.array(units[k], float) for k in ("pmin", "pmax", "cost", "noload"))
order = np.argsort(run, kind="stable")


def state(D, s, who):
    """least cost with the units of this state on, from the cheapest running cost upward; inf if they cannot make D"""
    on = [who[i] for i in range(len(who)) if s[i]]
    p, rest = {i: low[i] for i in on}, D - sum(low[i] for i in on)
    if rest < -1e-9:
        return np.inf
    for i in sorted(on, key=lambda i: run[i]):
        add = min(rest, high[i] - low[i])
        p[i], rest = p[i] + add, rest - add
    return np.inf if rest > 1e-9 else sum(run[i] * p[i] + fixed[i] for i in on)


def bound(D, M, who):
    n, one = len(who), np.eye(len(who))
    A = np.block([[-one, np.diag(low[who])], [one, -np.diag(M if np.ndim(M) else [M] * n)]])
    r = linprog(np.concatenate([run[who], fixed[who]]), A_ub=A, b_ub=np.zeros(2 * n), A_eq=[[1.0] * n + [0.0] * n], b_eq=[D], bounds=[(0, high[i]) for i in who] + [(0, 1)] * n)
    return r.fun, r.x[n:]


five, demands = list(range(2, 7)), range(22, 360, 10)
assert [name[i] for i in five] == ["M1", "M2", "M3", "M4", "P1"] and len(demands) == 34
best = {D: min(state(D, s, five) for s in itertools.product((0, 1), repeat=5)) for D in demands}
P.says(f"rounded plans at {len(demands)} loads", "at 34 loads between 22 and 352 MW")
for label, M in (("own limit", high[five]), ("1,000", 1000)):
    relaxed = {D: bound(D, M, five) for D in demands}
    assert all(abs(v - 0.5) > 1e-6 for _, x in relaxed.values() for v in x)
    plans = {D: state(D, np.round(relaxed[D][1]), five) for D in demands}
    feasible, optimal = sum(np.isfinite(v) for v in plans.values()), sum(plans[D] < best[D] + 0.01 for D in demands)
    P.says(f"{feasible:8d} {optimal:7d}  {label}")
    gap = {D: best[D] - relaxed[D][0] for D in demands}
    assert max(gap, key=gap.get) == 302 and min(gap.values()) > -1e-7
    if label == "own limit":
        assert (feasible, optimal) == (17, 12) and min(gap[D] for D in demands) < 40
        near(relaxed[302][0], 12070 + 2 * 92 + 300 * 2 / 60, 1e-6)
    else:
        assert feasible == 0 and max(x.max() for _, x in relaxed.values()) <= 0.1 + 1e-9
P.says("no value of $u$ exceeds 0.1", "It is largest at 302 MW: P1 has to start for the last 2 MW and must produce at least 15")
assert high[2:6].sum() == 300 and low[6] == 15

# exercise 1: one unit, two ways to write it
H = dict(cost=(60, 30), fixed=1200, most=(100, 120), least=40)
P.answers("p-twice", [hand(80, **H)[0], hour(80, 120, **H)[0], hour(80, 600, **H)[0]])
P.says(f"with H off $80 \\cdot 60 = {hour(80, 120, fix=0, **H)[0]:,.0f}$", f"the solution has $u = {hour(80, 120, **H)[1]:.2f}$", f"With $M = 600$ it has $u = {hour(80, 600, **H)[1]:.2f}$")
near(hour(80, 120, whole=True, **H)[0], 3600), near(hour(80, 600, whole=True, **H)[0], 3600)

# exercise 2: the projects W, S, B, C, and the two numbers M
rules = {"a": lambda w, s, b, c: b <= w + s, "b": lambda w, s, b, c: b + c == 1, "c": lambda w, s, b, c: w + s + b + c <= 2, "d": lambda w, s, b, c: w + s - c <= 1}
allowed = lambda which: {v for v in itertools.product((0, 1), repeat=4) if all(rules[k](*v) for k in which)}
P.answers("p-projects", [len(allowed("abcd")), smallest([1], 0, [(0, 80)]), smallest([-1], -30, [(0, 50)])])
assert allowed("abc") == allowed("abcd") and all(allowed("abcd".replace(k, "")) != allowed("abcd") for k in "abc")
assert sorted(sum(1 for v in allowed("abcd") if v[2] == k) for k in (0, 1)) == [2, 3]

# exercise 3: an M that is too small
H = dict(cost=(45, 25), fixed=600, most=(150, 150), least=50)
P.answers("p-gapzero", [hand(120, **H)[0], smallest([0, 1], 0, [(0, 150), (50, 150)], [[1, 1]], [120])])
z, u, p = hour(120, 100, **H)
near(z, 4000), near(u, 1), near(p, 100), near(hour(120, 100, whole=True, **H)[0], 4000), near(hour(120, 120, **H)[0], 3600), near(hour(120, 120, **H)[1], 1)
P.says(f"$600 + 2{{,}}500 + 900 = {z:,.0f}$ dollars", f"with H off the hour costs ${hour(120, 150, fix=0, **H)[0]:,.0f}", f"$600 + 120 \\cdot 25 = {hour(120, 150, fix=1, **H)[0]:,.0f}$ dollars")

# exercise 4: ten units, 660 MW, two rules, all 1,024 states
ten, i = list(range(10)), {n: k for k, n in enumerate(name)}
costs = {s: state(660, s, ten) for s in itertools.product((0, 1), repeat=10)}
A = lambda s: s[i["M1"]] + s[i["M2"]] - 1 <= sum(s[i[p]] for p in ("P1", "P2", "P3", "P4"))
B = lambda s: s[i["M3"]] <= s[i["M4"]]
assert all(A(s) == (not (s[i["M1"]] and s[i["M2"]]) or any(s[i[p]] for p in ("P1", "P2", "P3", "P4"))) for s in costs)
found = {}
for key, label, ok in (("none", "none", lambda s: True), ("b", "(b)", B), ("a", "(a)", A), ("ab", "(a) and (b)", lambda s: A(s) and B(s))):
    first, second = sorted((v, s) for s, v in costs.items() if ok(s))[:2]
    assert second[0] > first[0] + 100                                  # the optimal states are unique
    found[key] = first[0]
    P.says(f"| {label} | ${first[0]:,.0f} | {', '.join(n for n in name[2:] if first[1][i[n]])} |")
    assert first[1][:2] == (1, 1)
P.answers("p-fleet", [found["none"], found["a"], found["ab"]])
near(found["b"], found["none"])
P.says(f"brings in a peaker for ${found['a'] - found['none']:.0f}", f"this costs another ${found['ab'] - found['a']:.0f}")

# exercise 5: two units like B, 250 MW
def pairs(M=200, extra=()):
    A2 = [[-1, 0, 60, 0], [0, -1, 0, 60], [1, 0, -M, 0], [0, 1, 0, -M]]
    return linprog([20, 20, 1000, 1000], A_ub=A2 + list(extra), b_ub=[0] * 4 + [-2] * len(extra), A_eq=[[1, 1, 0, 0]], b_eq=[250], bounds=[(0, 200)] * 2 + [(0, 1)] * 2)


relaxed = pairs()
whole = min(20 * 250 + 1000 * n for n in (1, 2) if 60 * n <= 250 <= 200 * n)
P.answers("p-hull", [relaxed.fun, whole])
near(relaxed.x[2:].sum(), 1.25), near(pairs(extra=[[0, 0, -1, -1]]).fun, whole)
need = max(p for p in range(60, 201) if 250 - p == 0 or 60 <= 250 - p <= 200)    # the largest output of a unit that is on, over the plans
assert need == 190 and pairs(1000).fun < relaxed.fun < pairs(need).fun < whole
P.says(f"A gap of ${whole - relaxed.fun:.0f} remains", f"$M = {need}$ is valid, and the bound rises to ${pairs(need).fun:,.0f}")
P.says(f"have an optimum of ${whole:,.0f}. The bound is ${relaxed.fun:,.0f} with $M = 200$, and ${pairs(need).fun:,.0f} with $M = {need}$, the smallest valid value")
rng = np.random.default_rng(17)
for c in rng.normal(size=(2000, 2)):                                   # one unit alone: every linear objective has an optimum at u = 0 or 1
    r = linprog(c, A_ub=[[60, -1], [-200, 1]], b_ub=[0, 0], bounds=[(0, 1), (0, None)])
    near(min(0, *(c[0] + c[1] * q for q in (60, 200))), r.fun, 1e-7)

# questions: the tolerance of a solver, a limit from a known plan, the price with u fixed
assert 70 / 1e8 < 1e-6 and abs(20 * 70 + 1000 * 70 / 1e8 - 1400) < 0.01
for presolve, reported in ((False, 1400), (True, 2400)):                # HiGHS, here the copy in SciPy
    r = milp([50, 20, 1000], constraints=LinearConstraint([[1, 1, 0], [0, 1, -1e8], [0, -1, 60]], [70, -np.inf, -np.inf], [70, 0, 0]), integrality=[0, 0, 1], bounds=([0, 0, 0], [100, 200, 1]), options=dict(presolve=presolve))
    near(r.fun, reported, 1e-2)
P.says("HiGHS reports this for the model of this session when its presolve is switched off. With presolve it repairs this $M$ first")
P.says("unit B can produce 70 MW at $u = 7 \\cdot 10^{-7}$", "the plan seems to cost $1,400", f"$2{{,}}500/20 = {(3500 - 1000) / 20:.0f}$ MW")
r = linprog([50, 20], A_eq=[[1, 1]], b_eq=[70], bounds=[(0, 100), (60, 200)])
near(r.eqlin.marginals[0], 20)
P.says("At 70 MW its multiplier is 20")
P.done()
