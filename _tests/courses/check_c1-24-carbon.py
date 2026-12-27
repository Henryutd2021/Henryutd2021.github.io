"""Numbers of session 24, from the statement of each problem. Toy systems: small linear programs, a shadow price as the slope of the
least cost on both sides of a cap, and the least and the most emissions over all optimal dispatches of a tax. Island: the planning
problem of session 22 with a cap, a tax or a share as sparse matrices for HiGHS. Every printed number is proved to be the same for all
optimal plans, and the edges of the frontier are counted by bisection on the tax."""
import contextlib
import io
import re

import cvxpy as cp
import highspy
import numpy as np
import scipy.sparse as sp
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import linprog

P = Page("energy-optimization/24-carbon")
INF = highspy.kHighsInf


# ---------------------------------------------------------------- one hour, a few plants
class Toy:
    """rows of (running cost, t/MWh, limit); `rows` holds further rows (coefficients, right side) of the form coefficients @ p <= right"""
    def __init__(s, plants, demand, rows=()):
        s.c, s.e, s.top = np.array(plants, float).T
        s.demand, s.rows = demand, list(rows)

    def solve(s, cost, rows=()):
        rows = s.rows + list(rows)
        r = linprog(cost, A_ub=[a for a, _ in rows] or None, b_ub=[b for _, b in rows] or None, A_eq=[np.ones(len(s.c))], b_eq=[s.demand], bounds=list(zip(0 * s.top, s.top)), method="highs")
        return (r.x, r.fun) if r.status == 0 else (None, np.inf)

    def cap(s, limit, tax=0):
        """dispatch, cost and shadow price; the slopes on both sides have to agree, so the limit lies inside an edge"""
        f = lambda x: s.solve(s.c + tax * s.e, [(s.e, x)])[1]
        x, least = s.solve(s.c + tax * s.e, [(s.e, limit)])
        left, right = (f(limit - 1e-3) - least) / 1e-3, (least - f(limit + 1e-3)) / 1e-3
        near(left, right, 1e-3)
        near(np.ptp([s.ends(s.c + tax * s.e, u, [(s.e, limit)]) for u in np.eye(len(s.c))], axis=1).max(), 0, 1e-4)      # one optimal dispatch
        return x, s.c @ x, left

    def ends(s, cost, what, rows=()):
        """least and most of what @ p over all optimal dispatches"""
        _, least = s.solve(cost, rows)
        rows = list(rows) + [(cost, least + 1e-7)]
        return [s.solve(what, rows)[1], -s.solve(-np.array(what), rows)[1]]

    def tax(s, tax):
        """emissions and cost of the plan at each end of the optimal set"""
        a, b = s.ends(s.c + tax * s.e, s.e), s.ends(s.c + tax * s.e, s.c)
        return a, b[::-1]


def dispatch(toy, x, *want):
    for a, b in zip(x, want):
        near(a, b, 1e-4)


COAL, GAS, CLEAN = (20, 1.0, 80), (50, 0.4, 80), (100, 0, 40)
two, three = Toy([COAL, GAS], 100), Toy([COAL, GAS, CLEAN], 100)
x, cost, price = two.cap(70)
dispatch(two, x, 50, 50); near(cost, 3500, 1e-6); near(price, 50, 1e-3); near(price, (50 - 20) / (1 - 0.4), 1e-3)
P.says("The cheapest dispatch is $(50, 50)$, 50 MW from each plant, for \\$3,500. The cap has a shadow price of \\$50 per tonne", "**Cap of 70 t.** The dispatch is $(50, 50)$ for \\$3,500", "70 t with coal 50 and gas 50 MW", "50 $ for one tonne less")
for tax, tonnes, dollars in ((49, 88, 2600), (51, 52, 4400)):
    (a, b), (c, d) = two.tax(tax)
    near(a, tonnes, 1e-4); near(b, tonnes, 1e-4); near(c, dollars, 1e-3); near(d, dollars, 1e-3)
    P.says(f"A megawatt-hour costs \\${20 + tax:.2f} from coal and \\${50 + 0.4 * tax:.2f} from gas.", f"emits {tonnes} t and costs \\${dollars:,}.")
(a, b), (c, d) = two.tax(50)
near(a, 52, 1e-4); near(b, 88, 1e-4); near(c, 4400, 1e-2); near(d, 2600, 1e-2); near(two.solve(two.c + 50 * two.e)[1], 7000, 1e-6)
P.says("Every way to split the load costs \\$7,000, from $(80, 20)$ with 88 tonnes to $(20, 80)$ with 52", "Every mix of the two dispatches costs \\$7,000 with the tax and is optimal. The emissions range from 52 to 88 t")
P.says("7,000 $ with the tax, between", "52 t with coal 20 and gas 80 MW", "88 t with coal 80 and gas 20 MW", "The results are 52 and 88 t")
near(two.solve(two.e)[1], 52)                                                    # no dispatch emits less: the answer to "How long does the price hold?"
more = Toy([COAL, GAS], 101).cap(70)
near(more[1] - cost, 70, 1e-3); near(more[0][1] - 50, 5 / 3, 1e-4); near(more[0][0] - 50, -2 / 3, 1e-4)
P.says("The price of energy is $\\lambda = 20 + 50 \\cdot 1.0 = 70$", "gas produces 1.67 MWh more and coal 0.67 MWh less")
P.says(f"In the toy system they pay \\${70*100:,}, and the plants cost \\${cost:,.0f} to run. The other \\${7000-cost:,.0f} is for 70 tonnes at \\$50")


def middle(tax):
    """what an interior-point solver returns"""
    p = cp.Variable(2, nonneg=True)
    cp.Problem(cp.Minimize((two.c + tax * two.e) @ p), [cp.sum(p) >= 100, p <= 80]).solve(solver=cp.CLARABEL)
    return p.value


dispatch(two, middle(50), 50, 50)
near(two.cap(60)[2], 50, 1e-3)
P.says("At a tax of \\$50, an interior-point solver returns $(50, 50)$", "For a cap of 60 t the tax is again \\$50, but the solver still returns $(50, 50)$")

# the lab's table, its clean plant, the two drawings of the figure
x, c, t = two.cap(60)
P.says(f"<tr><td>Cap of 60 t</td><td>{x[0]:.1f}, {x[1]:.1f} MW</td><td>60 t</td><td>${c:,.0f}</td><td>${t:.0f}</td></tr>")
corners = sorted({(round(three.tax(t)[0][0], 3), round(three.tax(t)[1][0], 2)) for t in np.arange(1, 200, 7.3)}, reverse=True)
assert corners == [(88, 2600), (52, 4400), (32, 6000), (24, 7000)], corners
slopes = [(b[1] - a[1]) / (a[0] - b[0]) for a, b in zip(corners, corners[1:])]
for a, b in zip(slopes, (50, 80, 125)):
    near(a, b, 1e-3)
P.says("here 52 t for every tax from \\$50 to \\$80", "up to 40 MW at \\$100/MWh")
near(three.solve(three.e)[1], 24)
P.says("nine caps from 24 to 88 t give nine points", "nine weights from 15 to 135 dollars per tonne give four")
caps = [(e, three.solve(three.c, [(three.e, e)])[1]) for e in range(24, 89, 8)]
found = {}
for w in range(15, 136, 15):
    (a, b), (c, d) = three.tax(w)
    near(a, b, 1e-4); found.setdefault((round(a), round(c)), []).append(w)
figure = P.raw[P.raw.index('id="fig-frontier"'):P.raw.index("</figure>", P.raw.index('id="fig-frontier"'))]
first, second = figure.split("<svg ")[1:]
spot = lambda e, c: (68 + 4 * (e - 24), 212 - 0.0363 * (c - 2000))
for svg, points in ((first, caps), (second, list(found))):
    dots = [tuple(map(float, d)) for d in re.findall(r'<circle class="dt ink" cx="([\d.]+)" cy="([\d.]+)"', svg)]
    near(len(dots), len(points))
    for q in points:
        near(min(np.hypot(d[0] - spot(*q)[0], d[1] - spot(*q)[1]) for d in dots), 0, 0.08)
    line = [tuple(map(float, q.split())) for q in re.search(r'<path class="ln cx thick" d="M([^"]+)"', svg).group(1).split("L")]
    for a, b in zip(line, [spot(*q) for q in corners]):
        near(a[0], b[0], 0.06); near(a[1], b[1], 0.06)
assert [", ".join(map(str, v)) for v in found.values()] == ["15, 30, 45", "60, 75", "90, 105, 120", "135"]
for v in found.values():
    assert ">" + ", ".join(map(str, v)) + "</text>" in second
assert "; ".join(f"{e} t for {c:,.0f} dollars" for e, c in caps).replace("; ", ", ") in first

# gas at 35 or 65 dollars
both = []
for gas in (35, 65):
    s = Toy([COAL, (gas, 0.4, 80)], 100)
    _, c, t = s.cap(70)
    (a, b), (d, _) = s.tax(50)
    near(a, b, 1e-4); both.append((c, a, d))
    P.says(f"| Gas at \\${gas} | 70 t for \\${c:,.0f}, a tonne costs \\${t:.0f} | {a:.0f} t for \\${d:,.0f} |")
mean = np.mean(both, axis=0)
P.says(f"| On average | 70 t for \\${mean[0]:,.0f} | {mean[1]:.0f} t for \\${mean[2]:,.0f} |", f"the tax saves \\${mean[0]-mean[2]:.0f} an hour on average", f"the emissions lie {both[1][1]-70:.0f} t above or below")
near((mean[0] - mean[2]) / ((both[1][1] - both[0][1]) / 4), 50, 1e-3)            # the extra damage above 70 t at which the two rules cost the same
near(70 - both[0][1], both[1][1] - 70, 1e-4); P.says("at least \\$50 more damage than a tonne below")

# a full line between two plants: coal behind a line of 50 MW, gas and a clean plant for $62 with the load. All three run below their limits
line = Toy([COAL, GAS, (62, 0, 80)], 100, [((1, 0, 0), 50)])
x, _, t = line.cap(60)
dispatch(line, x, 50, 25, 25); near(t, 30, 1e-3)                                  # not the $50 of the formula for coal and gas
near(50 + 0.4 * t, 62, 1e-3); near(20 + 1.0 * t, 50, 1e-3)                        # the energy prices with the load and behind the line
near(Toy([COAL, GAS, (62, 0, 80)], 100).cap(70)[2], 42, 1e-3)                     # without the line the formula holds, for the two plants that then run between their limits
P.says("If a full line separates two plants, each has its own energy price, and the formula does not hold")

# a cap on top of a tax
_, _, t = two.cap(70, tax=20)
near(t, 30, 1e-3); P.says("With a tax of \\$20 per tonne in the toy system, the cap of 70 t has a shadow price of \\$30")
near(two.tax(50.5)[0][1], 52, 1e-4); P.says("With a tax above \\$50, the emissions are at 52 t")

# ---------------------------------------------------------------- exercise 1: three plants
s = Toy([(18, 0.9, 120), (42, 0.5, 100), (90, 0.1, 40)], 160)
x, c = s.solve(s.c)
dispatch(s, x, 120, 40, 0); P.says(f"= {c:,.0f}$ dollars and emits $108 + 20 = {s.e @ x:.0f}$ t")
a, b = s.cap(110), s.cap(90)
dispatch(s, a[0], 75, 85, 0); dispatch(s, b[0], 42.5, 100, 17.5); near(a[2], 60, 1e-3); near(b[2], 90, 1e-3)
near(s.solve(s.c, [(s.e, 104)])[1], 5280, 1e-4)
one = Toy([(18, 0.9, 120), (42, 0.5, 100), (90, 0.1, 40)], 161).cap(90)
P.answers("p-three", [a[1], b[1], one[1] - b[1]])
dispatch(s, one[0] - b[0], -0.125, 0, 1.125)
for tax, tonnes in ((59, 128), (61, 104), (89, 104), (91, 72), (500, 72)):
    near(s.tax(tax)[0][0], tonnes, 1e-4); near(s.tax(tax)[0][1], tonnes, 1e-4)
near(s.solve(s.e)[1], 72)
P.says("128 t for a tax below \\$60, 104 t between \\$60 and \\$90, and 72 t above \\$90")

# exercise 2: a share of clean energy; its right side grows with the load
share = lambda d: Toy([COAL, GAS, CLEAN], d, [((0, 0, -1), -0.3 * d)])
x, c = share(100).solve(three.c)
dispatch(s, x, 70, 0, 30); near(three.e @ x, 70)
sigma = (Toy([COAL, GAS, CLEAN], 100, [((0, 0, -1), -30.01)]).solve(three.c)[1] - c) / 0.01
near(sigma, (Toy([COAL, GAS, CLEAN], 100, [((1, 1, 0), 69.99)]).solve(three.c)[1] - c) / 0.01, 1e-3)      # the limit on the other plants has the same multiplier here
P.answers("p-share", [c, sigma, share(101).solve(three.c)[1] - c])
P.says(f"The cap costs \\$3,500, and the standard costs \\${c - 3500:.0f} more", "Clean energy replaces all 20 MWh from gas first", "only 10 MWh from coal")
x, c = three.cap(70)[:2]; dispatch(s, x, 50, 50, 0); near(c, 3500, 1e-3)         # the clean plant changes nothing under the cap
near(three.solve(three.c)[1], 2600)

# exercise 4: weights and points
points = {tuple(np.round([two.tax(w)[0][0], two.tax(w)[1][0]], 2)) for w in (10, 20, 30, 40, 49.9, 50.1, 60, 70, 80, 90)}
assert points == {(88, 2600), (52, 4400)}, points
x, c, _ = two.cap(61); dispatch(s, x, 35, 65); P.answers("p-weights", [c])

# exercise 5: three plans, one of them to choose
plans = np.array([(1000, 100), (2500, 60), (3000, 40)], float)
taxes = np.linspace(0, 200, 200001)
taxed = plans[:, :1] + plans[:, 1:] * taxes
assert (taxed.argmin(axis=0) != 1).all() and (taxed[1] > taxed.min(axis=0) + 1).all()        # no tax makes B optimal
bound = (taxed - 60 * taxes).min(axis=0)
P.answers("p-blocks", [bound.max()])
near(taxes[bound.argmax()], 100 / 3, 1e-3); near(2500 - bound.max(), 166.67, 0.01)
P.says("only for $\\tau \\ge 37.5$", "only for $\\tau \\le 25$", "at $\\tau = 33.33$. The bound is \\$2,333.33, which is \\$166.67 below $Z(60)$")
near(np.interp(60, [40, 100], [3000, 1000]), 2333.33, 0.01)

# ---------------------------------------------------------------- the island: the planning problem of session 22 with one more row
T, V = 8760, 1e4
F, C, E = np.array([339, 159, 99, 138, 71, 124.0]), np.array([10.0, 40, 100, 0, 0]), np.array([0, 0.37, 0.55, 0, 0])
isl = load("island_2025")
D, W, Z = isl["load"], isl["wind"], isl["solar"]
P.says("Mid emits 0.37 t/MWh and Peaker 0.55 t/MWh. Base, wind and solar emit nothing")


class Plan:
    """Least-cost plan in k$. Columns: 6 capacities, then for every hour 5 outputs, unserved load, charge, discharge, level.
    `cap` in t, `tax` in $ per tonne, `share` of wind and sun in the load of the year, as a limit on the other plants and the load that is not
    served (`output`: as a row for what wind and sun produce, wasted or not), `fix` for given capacities."""
    def __init__(s, hours, weight, period, cap=None, tax=0, share=None, output=None, fix=None, ipm=False):
        n, dem = len(hours), D[hours]
        eye, unit = sp.identity(n, format="csr"), np.eye(6)
        block = lambda i, a: sp.csr_matrix(np.outer(a, unit[i]))
        row = lambda first, **k: [first] + [k.get("c%d" % j) for j in range(9)]
        before = np.arange(n) - 1
        before[::period] += period
        table = [row(sp.csr_matrix((n, 6)), c0=eye, c1=eye, c2=eye, c3=eye, c4=eye, c5=eye, c6=-eye, c7=eye, c8=0 * eye)]
        table += [row(block(i, a), **{"c%d" % i: -eye}) for i, a in enumerate([np.ones(n)] * 3 + [W[hours], Z[hours]])]
        table += [row(block(5, np.full(n, h)), **{"c%d" % j: -eye}) for j, h in ((6, 1.0), (7, 1.0), (8, 4.0))]
        table += [row(None, c6=0.85 * eye, c7=-eye, c8=eye[before] - eye)]
        s.n, s.weight, zero = n, weight, np.zeros(6 + 9 * n)
        s.tonnes = np.concatenate([np.zeros(6)] + [weight * e for e in E] + [np.zeros(4 * n)])
        s.free = np.concatenate([np.zeros(6 + 3 * n), weight, weight, np.zeros(4 * n)])
        s.others = np.concatenate([np.zeros(6), weight, weight, weight, np.zeros(2 * n), weight, np.zeros(3 * n)])
        s.lost = np.concatenate([np.zeros(6 + 6 * n), weight, -weight, np.zeros(n)])                     # what the battery takes and does not give back
        extra = [(-s.tonnes, -cap)] if cap is not None else []
        extra += [(-s.others, -(1 - share) * (weight @ dem))] if share is not None else []
        extra += [(s.free, output * (weight @ dem))] if output is not None else []
        s.M = sp.vstack([sp.bmat(table)] + [sp.csr_matrix(a) for a, _ in extra], format="csc")
        s.own = np.concatenate([F] + [weight * c / 1e3 for c in C] + [weight * V / 1e3, np.zeros(3 * n)])
        s.cost = s.own + tax / 1e3 * s.tonnes
        s.lo = np.concatenate([dem, np.zeros(9 * n), [b for _, b in extra]])
        s.hi = np.concatenate([np.full(9 * n, INF), np.zeros(n), np.full(len(extra), INF)])
        s.lb, s.ub = zero, np.full(6 + 9 * n, INF)
        if fix is not None:
            s.lb[:6] = s.ub[:6] = fix
        h = s.run(s.cost, s.lb, s.ub, s.hi, ipm=ipm)
        x = h.getSolution()
        s.x, s.y, s.d, s.basis = np.array(x.col_value), np.array(x.row_dual), np.array(x.col_dual), h.getBasis()
        s.K, s.value, s.price = s.x[:6], s.own @ s.x, s.y[-1] * 1e3

    def run(s, cost, lb, ub, hi, start=None, ipm=False):
        h, m = highspy.Highs(), highspy.HighsLp()
        h.setOptionValue("output_flag", False)
        if ipm:
            h.setOptionValue("solver", "ipm"), h.setOptionValue("run_crossover", "off")
        m.num_col_, m.num_row_ = s.M.shape[1], s.M.shape[0]
        m.col_cost_, m.col_lower_, m.col_upper_, m.row_lower_, m.row_upper_ = cost, lb, ub, s.lo, hi
        m.a_matrix_.format_, m.a_matrix_.start_, m.a_matrix_.index_, m.a_matrix_.value_ = highspy.MatrixFormat.kColwise, s.M.indptr, s.M.indices, s.M.data
        h.passModel(m)
        if start is not None:
            h.setBasis(start)
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal and (ipm or start is not None):
            return s.run(cost, lb, ub, hi)                                       # no clean end from a warm start or without crossover: once more, cold
        assert h.getModelStatus() == highspy.HighsModelStatus.kOptimal
        return h

    def span(s, v):
        """least and most of v @ x over all optimal solutions: columns with a reduced cost stay at their bound, rows with a price stay tight"""
        lb, ub, hi = s.lb.copy(), s.ub.copy(), s.hi.copy()
        ub[s.d > 1e-7], lb[s.d < -1e-7], hi[s.y > 1e-7] = lb[s.d > 1e-7], ub[s.d < -1e-7], s.lo[s.y > 1e-7]
        return [k * s.run(k * v, lb, ub, hi, s.basis).getInfo().objective_function_value for k in (1, -1)]

    def only(s, v, tol):
        """v @ x, after a proof that all optimal solutions have the same"""
        a, b = s.span(v)
        near(a, b, tol)
        return a

    def energy(s, i):
        v = np.zeros(len(s.x))
        v[6 + i * s.n:6 + (i + 1) * s.n] = s.weight
        return v

    def capacities(s):
        return np.array([s.only(np.eye(1, len(s.x), i)[0], 1e-3) for i in range(6)])


chosen, count = [5, 23, 30, 50, 29], [13, 13, 12, 13, 1]
hours = np.concatenate([np.arange(168 * w, 168 * (w + 1)) for w in chosen])
weight = np.repeat(np.array(count, float), 168) * T / 8736
five = lambda **k: Plan(hours, weight, 168, **k)
near(weight.sum(), T, 1e-6)

free = five()
K0, tonnes0 = free.capacities(), free.only(free.tonnes, 1)
P.says(f"Without a rule the plan costs {free.value/1e3:.1f} million dollars a year and emits {round(tonnes0, -3):,.0f} tonnes", f"{tonnes0/1e3:.1f} thousand t without a rule")
frontier = {}
for kt in range(10, 101, 10):
    p = five(cap=1e3 * kt)
    left, right = (five(cap=1e3 * kt - 1).value - p.value) * 1e3, (p.value - five(cap=1e3 * kt + 1).value) * 1e3
    near(left, right, 1e-3); near(left, p.price, 1e-3)                             # one shadow price, so every solver returns it
    frontier[kt] = p
assert all(a.price > b.price and a.value > b.value for a, b in zip(list(frontier.values()), list(frontier.values())[1:]))
for kt in (100, 60, 30, 10):
    p = frontier[kt]
    P.says(f"{kt}: {p.value/1e3:.1f} million $, {p.price:3.0f} $/t")
sixty = frontier[60]
P.says(f"The cap of 60,000 t raises the cost by {100*(sixty.value/free.value-1):.1f}%, the cap of 10,000 t by {100*(frontier[10].value/free.value-1):.1f}%")
ends = []
for step in (-0.01, 0.01):
    p = five(tax=sixty.price + step)
    ends.append(p.only(p.tonnes, 1))
    P.says(f"{ends[-1]/1e3:.1f} thousand t, tax ${sixty.price + step:.2f}")
assert ends[1] < 60000 < ends[0] and max(abs(x / 6e4 - 1) for x in ends) < 0.01
P.says("A tax one cent below or above the shadow price misses 60,000 t by less than 1%")

# the edges: for two corners, a tax with the slope of the line between them finds a corner below that line, or shows that there is none
state = {"basis": free.basis}


def corner(tax):
    h = free.run(free.own + tax / 1e3 * free.tonnes, free.lb, free.ub, free.hi, state["basis"])
    state["basis"], x = h.getBasis(), np.array(h.getSolution().col_value)
    return free.tonnes @ x, free.own @ x


def edges(a, b):
    todo, out = [(a, b)], []
    while todo:
        a, b = todo.pop()
        if a[0] - b[0] < 1e-3:
            continue
        slope = (b[1] - a[1]) / (a[0] - b[0])
        m = corner(slope * 1e3)
        if a[1] + slope * a[0] - m[1] - slope * m[0] < 1e-6 or min(a[0] - m[0], m[0] - b[0]) < 1e-3:
            out.append(a[0] - b[0])
        else:
            todo += [(a, m), (m, b)]
    return out


length = edges(corner(1e-6), corner(2e4))
assert len(length) > 300 and max(length) < 3000, (len(length), max(length))
P.says("this frontier has hundreds of short edges, while the toy system has one long edge")

# the plants for 60,000 t in all hours of the year
year = np.arange(T)
K = sixty.capacities()
under = {"cap": Plan(year, np.ones(T), T, cap=6e4, fix=K), "tax": Plan(year, np.ones(T), T, tax=sixty.price, fix=K), "none": Plan(year, np.ones(T), T, fix=K)}
lost = {k: p.only(p.energy(5), 0.05) for k, p in under.items()}
tonnes = {k: p.only(p.tonnes, 0.5) for k, p in under.items()}
P.says(f"{under['cap'].value/1e3:.1f} million $ under the cap {tonnes['cap']/1e3:.1f} thousand tonnes {lost['cap']:,.0f} MWh not served {under['tax'].value/1e3:.1f} million $ under the tax {tonnes['tax']/1e3:.1f} thousand tonnes {lost['tax']:,.0f} MWh not served")
P.says(f"| Island, rule | 60,000 t | \\${sixty.price:.0f} per tonne |", f"| The whole year | 60,000 t for \\${under['cap'].value/1e3:.0f} million, \\${lost['cap']*V/1e6:.0f} million of it for {round(lost['cap'], -2):,.0f} MWh not served | {round(tonnes['tax'], -2):,.0f} t for \\${under['tax'].value/1e3:.0f} million, \\${lost['tax']*V/1e6:.0f} million of it for {round(lost['tax'], -2):,.0f} MWh not served |")
near(under["cap"].price, (V - 100) / 0.55, 0.01); P.says(f"$(10{{,}}000 - 100)/0.55 = {under['cap'].price:,.0f}$", f"cut off {round(lost['cap'], -2):,.0f} MWh of load")
near(tonnes["tax"], tonnes["none"], 0.5); near(under["tax"].value, under["none"].value, 0.1); near(lost["tax"], lost["none"], 0.1)       # with the plants given, this tax changes no hour

# half of the load from wind and sun
half = five(share=0.5)
K1, tonnes1 = half.capacities(), half.only(half.tonnes, 1)
P.answers("p-island", [tonnes1 / 1e3, half.value / 1e3])
for name, k, p, t in (("None", K0, free, tonnes0), ("Cap of 60,000 t", K, sixty, 6e4), ("Half from wind and sun", K1, half, tonnes1)):
    P.says(f"| {name} | " + " | ".join(f"{abs(x):.0f}" for x in k) + f" | {p.value/1e3:.1f} | {t/1e3:.1f} |")
P.says(f"They rise, by {100*(tonnes1/tonnes0-1):.0f}%", f"Wind grows by {K1[3]-K0[3]:.0f} MW and solar by {K1[4]-K0[4]:.0f} MW, and Base shrinks by {K0[0]-K1[0]:.0f} MW")
assert K[3] < 1e-6 < K0[3] and K[0] > K0[0]; P.says("Its plan has more Base and no wind plant")
base = [p.only(p.energy(0), 5) for p in (free, half)]
other = [t + 0.9 * b for t, b in zip((tonnes0, tonnes1), base)]
P.says(f"Base produces {base[0]/1e3:,.0f} GWh without the standard and {base[1]/1e3:,.0f} GWh with it. At 0.9 t/MWh the emissions fall from {other[0]/1e6:.2f} to {other[1]/1e6:.2f} million tonnes, by {100*(1-other[1]/other[0]):.0f}%")

# the row for the output of wind and sun counts what the battery loses, and its plan looks cheaper and cleaner
wrong = five(output=0.5)
assert wrong.value < half.value - 100 and wrong.only(wrong.tonnes, 1) < tonnes1 - 5_000
P.says(f"would give {wrong.only(wrong.tonnes, 1)/1e3:.1f} thousand t and {wrong.value/1e3:.1f} million dollars, because it counts the {wrong.lost @ wrong.x/1e3:.0f} GWh that the battery loses")

# the solution's own code: the same row in cvxpy, on the names of the page's cells, with HiGHS and with Clarabel
cells = re.findall(r"::: \{\.cx-py #(cell-model|cell-rules)[^}]*\}\n```\{\.python\}\n(.*?)\n```", P.raw, re.S)
code = re.search(r"::: cx-sol\n```\{\.python\}\n(others = .*?)\n```", P.raw, re.S).group(1)
for solver in ("cp.HIGHS", "cp.CLARABEL"):
    said = io.StringIO()
    assert "solver=cp.HIGHS" in code
    with contextlib.redirect_stdout(said):
        exec("import cvxpy as cp\nimport numpy as np\n" + "\n".join(c for _, c in cells) + "\n" + code.replace("cp.HIGHS", solver), {})
    assert f"{tonnes1/1e3:.1f} thousand t, {half.value/1e3:.1f} million $" in said.getvalue(), said.getvalue()

# the frontier of all 8,760 hours. Two taxes whose plans emit more and less than 60,000 t enclose the shadow price of this cap;
# the line through the two plans lies above the least cost at 60,000 t, and the lines with the slopes of the taxes lie below it
whole = lambda tax: Plan(year, np.ones(T), T, tax=tax, ipm=True)
none, high, low = whole(0), whole(122.6), whole(123.4)
at = lambda p: (p.tonnes @ p.x, p.value)
near(at(none)[0], 212000, 500); assert at(high)[0] > 60000 > at(low)[0]
above = np.interp(60000, [at(low)[0], at(high)[0]], [at(low)[1], at(high)[1]])
below = max(at(p)[1] + t / 1e3 * (at(p)[0] - 60000) for p, t in ((high, 122.6), (low, 123.4)))
assert below <= above and f"{below/1e3:.1f}" == f"{above/1e3:.1f}", (below, above)
P.says(f"With all 8,760 hours the plan without a rule emits 212,000 t instead of {round(tonnes0, -3):,.0f}", f"The cap of 60,000 t costs {above/1e3:.1f} million dollars instead of {sixty.value/1e3:.1f}, and its shadow price is \\$123 instead of \\${sixty.price:.0f}")
P.done()
