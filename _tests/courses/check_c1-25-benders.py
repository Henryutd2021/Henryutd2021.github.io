"""Numbers of session 25: each is computed here from the statement of the problem, then looked for on the page. The operator is a linear program, the
master problem is solved twice (as a linear program and on a grid of plans), and the island's exchange is compared with a single program."""
import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/25-benders")
D, H, BUY = np.array([100.0, 60.0]), np.array([1.0, 3.0]), 30.0


def operate(x, run=None):
    """cost of a plan and what one more megawatt saves, from a solver; run: $ per MWh of the capacity's own output"""
    short, out = cp.Variable(2, nonneg=True), cp.Variable(2, nonneg=True)
    row = short >= D - x if run is None else out <= x
    more = [] if run is None else [out + short >= D]
    p = cp.Problem(cp.Minimize(BUY * H @ short + (0 if run is None else run * H @ out)), [row] + more)
    p.solve(solver=cp.HIGHS)
    return p.value, float(row.dual_value.sum())


def master(F, cuts, sign=-1, value=False):
    x, t = cp.Variable(nonneg=True), cp.Variable(nonneg=True)
    p = cp.Problem(cp.Minimize(F * x + t), [t >= q + sign * b * (x - a) for a, q, b in cuts])
    p.solve(solver=cp.HIGHS)
    if value:                                             # only the lower bound: several plans may share it
        return p.value
    xs = np.arange(0, 300.001, 0.5)                       # the second method: every half megawatt
    low = F * xs + np.maximum(0, np.max([q + sign * b * (xs - a) for a, q, b in cuts], axis=0) if cuts else 0 * xs)
    near(p.value, low.min(), 1e-5)
    near(float(x.value), xs[low.argmin()], 1e-5)
    return float(x.value), p.value


def rounds(F, run=None):
    cuts, upper, log = [], np.inf, []
    while True:
        x, lower = master(F, cuts)
        q, b = operate(x, run)
        upper = min(upper, F * x + q)
        log.append((x, lower, q, b, upper))
        if upper - lower < 1e-6:
            return log
        cuts.append((x, q, b))


total = lambda F, x, run=None: F * x + operate(x, run)[0]

# the vote: two winters in which operation with 70 MW costs $900
cost = lambda x, load, hours: BUY * sum(h * max(d - x, 0) for d, h in zip(load, hours))
for load_, hours, says in (((100, 60), (1, 3), "saves $30"), ((80,), (3,), "saves $90")):
    near(cost(70, load_, hours), 900)
    P.says(f"One more megawatt saves \\${cost(70, load_, hours) - cost(71, load_, hours):.0f}")
near(min(range(121), key=lambda x: 50 * x + cost(x, (100, 60), (1, 3))), 60)      # build less than 70
near(min(range(121), key=lambda x: 50 * x + cost(x, (80,), (3,))), 80)            # build more than 70

# the example, the table behind the lab and the output of the cell
ex = rounds(50)
assert [round(r[0]) for r in ex] == [0, 70, 60]
for x, lower, q, b, upper in ex:
    P.says(f"<tr><td>{x:.0f} MW</td><td>${q:,.0f}</td><td>${b:.0f}</td><td>${lower:,.0f}</td><td>${upper:,.0f}</td></tr>")
    P.says(f"plan {x:3.0f} MW, bounds {lower:6,.0f} and {upper:6,.0f} $")
P.says(f"$Q(0) = 30\\,(100 + 3 \\cdot 60) = {ex[0][2]:,.0f}$", f"$\\beta_1 = {ex[0][3]:.0f}$", f"$Q(70) = {ex[1][2]:,.0f}$ and $\\beta_2 = {ex[1][3]:.0f}$",
       f"$Q(60) = 30 \\cdot 40 = {ex[2][2]:,.0f}$", f"$\\mathrm{{LB}} = 50 \\cdot 70 = {ex[1][1]:,.0f}$", f"$\\mathrm{{UB}} = {ex[1][4]:,.0f}$", f"= {ex[1][2] + 70*ex[1][3]:,.0f} - 30x$")
near(min(total(50, x) for x in range(0, 121)), ex[-1][4], 1e-6)
P.says("no plan costs less than \\$4,200")

# the figure of the box: the four corners, their lines, and where each is the highest
box = {"A": (30, 90), "B": (30, 0), "C": (0, 0), "D": (0, 90)}
line = {k: (100*p + 60*r, p + r) for k, (p, r) in box.items()}
assert line == {"A": (8400, 120), "B": (3000, 30), "C": (0, 0), "D": (5400, 90)}
for x in np.arange(0, 121, 2.5):
    v = {k: c - s*x for k, (c, s) in line.items()}
    near(max(v.values()), operate(x)[0], 1e-6)
    if x not in (60, 100):
        assert max(v, key=v.get) == ("A" if x < 60 else "B" if x < 100 else "C")
P.says("line is $8{,}400 - 120x$", "A up to 60 MW, B up to 100 MW, C beyond")

# forecast and bound: the reply at 70 MW is exact from 60 to 100 MW and a bound outside
q, b = operate(70)
for x in range(0, 121, 5):
    gap = operate(x)[0] - (q - b*(x - 70))
    assert gap >= -1e-9 and (abs(gap) < 1e-9) == (60 <= x <= 100)
P.says(f"at 0 MW it gives \\${q + 70*b:,.0f}, while operation costs \\${operate(0)[0]:,.0f}")
near(operate(59)[0] - operate(60)[0], 120)
P.says("one more megawatt saves \\$30, and one less costs \\$120 more")

# exercises
c = rounds(20)
P.answers("p-cheap", [c[1][1], c[-1][0], c[-1][4]])
assert [round(r[0]) for r in c] == [0, 70, 100]
P.says(f"$\\mathrm{{UB}} = 1{{,}}400 + 900 = {c[1][4]:,.0f}$")
P.answers("p-words", [q + 30*b, operate(40)[0]])
near(operate(39)[0] - operate(40)[0], 120)

cuts = [(70, *operate(70))]
x2, _ = master(50, cuts, sign=+1)
near(x2, 0)
cuts.append((x2, *operate(x2)))
x3, wrong = master(50, cuts, sign=+1)
near(x3, 0)
P.answers("p-sign", [wrong, min(total(50, 70), total(50, x2))])
P.says("again at 0 MW")

r = rounds(50, run=10)
P.answers("p-running", [r[0][3], r[-1][0], r[-1][4]])
for k, (x, lower, q, b, upper) in enumerate(r, 1):
    P.says(f"| {k} | {x:.0f} | {lower:,.0f} | {q:,.0f} | " + (f"{b:.0f} | " if k < 4 else "| ") + f"{upper:,.0f} |")

proves = [b for b in range(30, 121) if abs(master(50, [(60, 1200, b)], value=True) - 4200) < 1e-6]
assert len(proves) == 1
P.answers("p-one-reply", proves)
for b in (30, 40, 60, 120):
    near(master(50, [(60, 1200, b)], value=True), 1200 + 60*b if b < 50 else 3000 + 60000/b, 1e-5)

# the island: twelve blocks of the year 2025
year = np.sort(load("island_2025")["load"])[::-1]
edges = [0, 24, 120, 360, 720, 1200, 2000, 3000, 4000, 5200, 6400, 7600, 8760]
length = np.diff(edges)
block = np.array([year[a:b].mean() for a, b in zip(edges, edges[1:])])
run, fixed = np.array([10.0, 40.0, 100.0]), np.array([339.0, 159.0, 99.0]) * 1000


def island(K):
    """the island's year as a linear program: cost and the price of each capacity, in dollars"""
    out, short = cp.Variable((3, 12), nonneg=True), cp.Variable(12, nonneg=True)
    caps = [out[i] <= K[i] for i in range(3)]
    p = cp.Problem(cp.Minimize(length @ (run @ out + 10_000 * short)), [cp.sum(out, axis=0) + short >= block] + caps)
    p.solve(solver=cp.HIGHS)
    return p.value, np.array([c.dual_value.sum() for c in caps])


def merit(K):
    """the same by merit order, one block after the other; at a tie the megawatt used last sets the value"""
    cost, saves = 0.0, np.zeros(3)
    for load_, hours in zip(block, length):
        left, last = load_, 0.0
        for k, r in zip(K, run):
            used = min(k, left)
            left -= used
            cost += hours * r * used
            last = r if used > 1e-6 else last
        cost += hours * 10_000 * left
        last = 10_000 if left > 1e-6 else last
        saves += hours * np.maximum(last - run, 0)
    return cost, saves


def exchange(first=None):
    notes, upper, plan, totals = [], np.inf, first, []
    while True:
        K, theta = cp.Variable(3, nonneg=True), cp.Variable(nonneg=True)
        p = cp.Problem(cp.Minimize(fixed / 1e6 @ K + theta), [theta >= c - s @ (K - k) for k, c, s in notes])
        p.solve(solver=cp.HIGHS)
        plan = np.array(K.value) if plan is None or notes else plan
        c, s = merit(plan)
        totals.append(fixed @ plan / 1e6 + c / 1e6)
        near(c, island(plan)[0], 1e-6 * max(c, 1))        # the merit order costs what the linear program says
        upper = min(upper, totals[-1])
        if upper - p.value <= 1e-3:
            return plan, totals
        notes.append((plan, c / 1e6, s / 1e6))


q, b = island(np.array([400.0, 300.0, 200.0]))
P.says(f"400, 300, 200 MW: operation costs {q/1e6:.1f} M$ a year", f"one more MW of Peaker saves ${b[2]:,.0f} a year")

K, theta = cp.Variable(3, nonneg=True), cp.Variable(nonneg=True)
out, short = cp.Variable((3, 12), nonneg=True), cp.Variable(12, nonneg=True)
whole = cp.Problem(cp.Minimize(fixed @ K / 1e6 + length @ (run @ out + 10_000 * short) / 1e6),
                   [cp.sum(out, axis=0) + short >= block] + [out[i] <= K[i] for i in range(3)])
whole.solve(solver=cp.HIGHS)
best = np.array(K.value)
P.says(f"one program: {whole.value:.2f} M$ a year with {best.round()} MW", f"rounds: {whole.value:.2f} M$ a year with {best.round()} MW")
_, path = exchange()
P.says(f"{len(path)} rounds: {min(path):.2f} M$", f"round 6 finds a plan for \\${path[5]:.0f} million a year, and the plan of round 7 costs \\${path[6]:.0f} million", "the nineteen rounds")
assert len(path) == 19
assert len(exchange(best)[1]) - 1 > 10                    # started from the best plan itself
P.says("needs more than ten further rounds")
q, b = island(best)
near((fixed @ best + q) / 1e6, whole.value, 1e-5)          # the plan costs what the single program says
P.done()
