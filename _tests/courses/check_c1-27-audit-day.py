"""Numbers of session 27: each is computed here from the statement of the problem, then looked for on the page. The battery and the farm are solved as linear
programs of my own, the study of the lab as a mixed-integer program (the lab itself uses a dynamic program), and the code of the solutions is run as it stands
on the page. The program of the farm is repaired in all 32 ways: each check of the solution has to fail exactly as long as its own defect is there."""
import contextlib
import io
import itertools
import re

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near
from scipy.optimize import linprog

P = Page("energy-optimization/27-audit-day")
usd = lambda v: ("−" if v < 0 else "") + f"\\${abs(v):,.0f}"


def cell(name):
    """the code of a Python cell of the page"""
    return re.search(r"\{\.cx-py[^}]*#%s\b.*?```\{\.python\}\n(.*?)```" % name, P.raw, re.S).group(1)


def solution(problem):
    """the code in the solution of a problem"""
    part = re.search(r"\{#%s\}(.*?)(?=\n### |\n## |\Z)" % problem, P.raw, re.S).group(1)
    return re.search(r"::: cx-sol.*?```\{\.python\}\n(.*?)```", part, re.S).group(1)


def run(code, space):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code, space)
    return out.getvalue()


# ---------------------------------------------------------------- the battery: vote, example, memo
def battery(price, start=1.0, refill=False):
    """buy, sell, stored in four hours; scipy, independent of the cell. Returns the profit and the plan, and proves that the plan is the only best one."""
    price = np.array(price, float)
    c = np.concatenate([price, -price, np.zeros(4)])
    A = np.zeros((4, 12))
    for t in range(4):
        A[t, t], A[t, 4 + t], A[t, 8 + t] = -0.8, 1, 1
        if t:
            A[t, 7 + t] = -1
    b = np.array([start, 0, 0, 0], float)
    bounds = [(0, 1)] * 8 + [(0, 2)] * 3 + [(start if refill else 0, 2)]
    r = linprog(c, A_eq=A, b_eq=b, bounds=bounds)
    assert r.status == 0
    if len(set(price)) == 4:
        for k in range(8):
            for sign in (1, -1):
                e = np.zeros(12)
                e[k] = sign
                q = linprog(e, A_ub=[c], b_ub=[r.fun + 1e-9], A_eq=A, b_eq=b, bounds=bounds)
                near(q.x[k], r.x[k], 1e-6)
    return -r.fun, r.x[:4], r.x[4:8], r.x[8:]


DAY = [20, 10, 60, 50]
bad, buy, sell, stored = battery(DAY)
near(bad, 95)
assert np.allclose(buy, [0.25, 1, 0, 0]) and np.allclose(sell, [0, 0, 1, 1]) and np.allclose(stored, [1.2, 2, 1, 0])
P.says("a profit of \\$95", "It buys 0.25 MWh at 20 and 1 MWh at 10, and sells 1 MWh at 60 and 1 MWh at 50", "$60 + 50 - 5 - 10 = 95$", "The store holds 1.2, 2.0, 1.0 and 0 MWh")
P.says(f"sales of at most $0.8 \\cdot {buy.sum():.2f} = {0.8 * buy.sum():.1f}$ MWh. Found: {sell.sum():.1f} MWh")
flat, fb, fs, _ = battery([50] * 4)
near(flat, 50)
P.says("Expected: \\$0. Found: \\$50. Failed.")
good, buy1, sell1, _ = battery(DAY, refill=True)
near(good, 45)
assert np.allclose(buy1, buy) and np.allclose(sell1, [0, 0, 1, 0])
near(battery([50] * 4, refill=True)[0], 0)
P.says("the battery buys the same 1.25 MWh, sells 1 MWh at 60 and keeps the rest: $60 - 5 - 10 = 45$ dollars")
near(bad - good, 50)                                       # the megawatt-hour of the start, sold at 50
assert good < 60 < bad
P.says("The day earns \\$45, not \\$95. A battery that costs \\$60 a day does not pay.")

# ---------------------------------------------------------------- the study of the lab
PRICE, H = np.array([20, 15, 45, 30, 70, 40.0]), 4


def day(lost, line=10.0):
    """the best day as a mixed-integer program. lost: the conditions that are missing, among line, starts, end"""
    pump, out, store = cp.Variable(6, nonneg=True), cp.Variable(6, nonneg=True), cp.Variable(7, nonneg=True)
    on, start = cp.Variable(6, boolean=True), cp.Variable(6, boolean=True)
    rules = [pump <= 12 * (1 - on), out <= 12 * on, out >= 5 * on, out <= line, store <= 120, store[0] == 20, store[1:] == store[:-1] + H * (0.8 * pump - out)]
    if "line" not in lost:
        rules.append(pump <= line)
    if "starts" not in lost:
        rules += [start[0] >= on[0], start[1:] >= on[1:] - on[:-1]]
    if "end" not in lost:
        rules.append(store[6] >= 20)
    p = cp.Problem(cp.Maximize(H * PRICE @ (out - pump) - 500 * cp.sum(start)), rules)
    p.solve(solver=cp.HIGHS, mip_rel_gap=0.0)
    return p.value, pump.value, out.value, store.value, on.value


COND = ("line", "starts", "end")
value = {}
for n in range(4):
    for lost in itertools.combinations(COND, n):
        value[lost] = day(lost)[0]
for lost, v in value.items():                              # a condition that returns never raises the optimum
    for k in lost:
        assert value[tuple(x for x in lost if x != k)] <= v + 1e-6
annuity = lambda r: (1 - (1 + r) ** -40) / r
nominal = 1.04 * 1.025 - 1
npv = lambda profit, rate, invest: 365 * profit * annuity(rate) - invest
right, unit = 1900 * 12 * 1000, 1900 * 12
mio = lambda v: ("−" if v < 0 else "") + f"\\${abs(v) / 1e6:.1f} million"
rows = [("as reported, six defects", COND, nominal, unit), ("investment in the right unit", COND, nominal, right), ("and the real rate", COND, 0.04, right),
        ("and the store as full at the end of the day as at the start", ("line", "starts"), 0.04, right), ("and all other repairs", (), 0.04, right)]
advice = []
for name, lost, rate, invest in rows:
    v = npv(value[lost], rate, invest)
    advice.append("build" if v > 0 else "do not build")
    P.says(f"<tr><td>{name}</td><td>${value[lost]:,.0f}</td><td>{mio(v)}</td><td>{advice[-1]}</td></tr>")
assert advice == ["build", "do not build", "build", "do not build", "do not build"]
P.says(f"net present value of {mio(npv(value[COND], nominal, unit))} and recommends building")
P.says(f"the lost conditions of this study raise the profit of the best day from {usd(value[()])} to {usd(value[COND])}", "after one repair the study gives the right advice, with five defects left")
P.says("A machine of 12 MW", "a reservoir of 120 MWh", "A line of 10 MW", "365 such days a year for 40 years", "six known prices")
found = {" ".join(k): round(v) for k, v in value.items()}   # the lab's test expects the same eight days
assert found == {"": 1900, "line": 2100, "starts": 2620, "end": 2600, "line starts": 2888, "line end": 2876, "starts end": 3440, "line starts end": 3650}, found
near(day((), 11.0)[0] - value[()], 240, 1e-3)              # one more megawatt of line, solved again: the last line of the lab's program
near(day(COND, 11.0)[0] - value[COND], 170, 1e-3)

# ---------------------------------------------------------------- 27.1 three programs of an assistant
near(365 * 300, 109500)
assert 71000 - 60 * 5 > 0 > 71000 - 365 * 60 * 5           # the program builds nothing, the right one all it can
P.says("$365 \\cdot 300 = 109{,}500$ dollars a year", f"A megawatt earns {usd(109500 - 71000)} a year more than it costs", f"builds 2 MW and gains {usd(2 * (109500 - 71000))} a year")


def unit3(paid):
    lam = np.array([35, 30, 10.0])
    p, u, v = cp.Variable(3), cp.Variable(3, boolean=True), cp.Variable(3, boolean=True)
    rules = [100 * u <= p, p <= 200 * u, v[1] >= u[1] - u[0], v[2] >= u[2] - u[1]] + ([v[0] >= u[0]] if paid else [])
    m = cp.Problem(cp.Maximize((lam - 20) @ p - 6000 * cp.sum(v)), rules)
    m.solve(solver=cp.HIGHS)
    return m.value, np.round(u.value)


v0, u0 = unit3(False)
v1, u1 = unit3(True)
near(v0, 5000, 1e-4)
near(v1, 0, 1e-4)
assert list(u0) == [1, 1, 0] and u1.sum() == 0
P.says("on in hours 1 and 2, profit \\$5,000", "$15 \\cdot 200 + 10 \\cdot 200 = 5{,}000$ dollars, less than the start costs")
near(15 * 200 + 10 * 200, 5000)

L = load("island_2025")["load"]
ends = np.cumsum([0] + [24 * d for d in (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)])
means = np.array([L[a:b].mean() for a, b in zip(ends[:-1], ends[1:])])
assert means.argmax() == 6 and means.max() < 800
P.says("That leaves 800 MW: Base 400, Mid 300 and Peaker 100", f"The largest one, in July, is {means.max():.0f} MW")
P.says(f"the load exceeds 800 MW in {(L > 800).sum()} hours, and in the highest hour {L.max() - 800:.0f} MW is missing")
near(400 + 300 + 100, 800)

# ---------------------------------------------------------------- 27.2 two offers and a lost limit


def town(plant, limit):
    """far: 10 $/MWh without end, X 5 $/MWh up to 100; town: 50 $/MWh without end, Y 20 $/MWh up to 40"""
    c = [10, 5, 50, 20]
    b = [(0, None), (0, 100 if plant == "X" else 0), (0, None), (0, 40 if plant == "Y" else 0)]
    r = linprog(c, A_ub=[[1, 1, 0, 0]] if limit else None, b_ub=[60] if limit else None, A_eq=[[1, 1, 1, 1]], b_eq=[100], bounds=b)
    return r.fun


a = {x: town(x, True) for x in ("", "X", "Y")}
w = {x: town(x, False) for x in ("", "X", "Y")}
assert [round(a[x]) for x in a] == [2600, 2300, 1400] and [round(w[x]) for x in w] == [1000, 500, 1000]
assert all(w[x] <= a[x] for x in a)
P.answers("p-lost", [a[""] - a["Y"], w[""] - w["X"]])
P.says("$60 \\cdot 10 + 40 \\cdot 50 = 2{,}600$", "$60 \\cdot 5 + 40 \\cdot 50 = 2{,}300$", "and with Y it is $60 \\cdot 10 + 40 \\cdot 20 = 1{,}400$", "Plant X saves \\$300, and plant Y saves \\$1,200")
P.says("The costs are 1,000, 500 and 1,000 dollars. X seems to save \\$500 and Y nothing")
near(a[""] - a["X"], 300)

# ---------------------------------------------------------------- 27.3 the farm
USE = np.array([20, 10, 20, 70, 40, 50, 30, 20, 30, 80, 40, 30.0])
CENTS = np.array([5, 4, 8, 16, 11, 8, 7, 10, 20, 30, 13, 9.0])


def farm(use, bad=()):
    """the farm with the defects in bad (hours, cable, end), as a linear program in scipy: engine, grid, charge, discharge, stored"""
    n, h = 12, 1.0 if "hours" in bad else 2.0
    c = np.concatenate([np.full(n, 0.24), 2 * CENTS / 100, np.zeros(3 * n)])
    A, b = np.zeros((2 * n, 5 * n)), np.zeros(2 * n)
    for t in range(n):
        A[t, [t, n + t, 3 * n + t]], A[t, 2 * n + t], b[t] = 1, -1, use[t]
        A[n + t, 4 * n + t], A[n + t, 2 * n + t], A[n + t, 3 * n + t] = 1, -0.9 * h, h
        if t:
            A[n + t, 4 * n + t - 1] = -1
        else:
            b[n] = 40
    bounds = [(0, 60)] * n + [(None if "cable" in bad else -40, 40)] * n + [(0, 20)] * (2 * n) + [(0, 80)] * (n - 1) + [(0 if "end" in bad else 40, 80)]
    r = linprog(c, A_eq=A, b_eq=b, bounds=bounds)
    assert r.status == 0
    return r.fun, dict(zip(("engine", "grid", "charge", "discharge", "stored"), r.x.reshape(5, n)))


def tests(bad):
    """four of the checks on my own program with these defects (the fifth, a second call, needs the program of the page): True means passed"""
    cost, x = farm(USE, bad)
    before = np.append(40, x["stored"][:-1])
    gap = abs(x["stored"] - before - 2 * (0.9 * x["charge"] - x["discharge"])).max()
    more = USE.copy()
    more[9] += 0.5
    extra = farm(more, bad)[0] - cost
    tiny = USE.copy()
    tiny[9] += 1e-3
    rate = (farm(tiny, bad)[0] - cost) / 1e-3               # $ per kW of the step
    told = rate if "kWh" in bad else rate / 2
    return dict(hours=gap < 1e-6, cable=max(abs(x["grid"])) <= 40 + 1e-6, end=x["stored"][-1] >= 40 - 1e-6, kWh=abs(told - extra) < 1e-4), cost, x, gap, extra, told


for n in range(5):
    for bad in itertools.combinations(("hours", "cable", "end", "kWh"), n):
        passed = tests(bad)[0]
        assert all(passed[k] == (k not in bad) for k in passed), (bad, passed)
        near.count += 4
ALL = ("hours", "cable", "end", "kWh")
_, cost, x, gap, extra, told = tests(ALL)
fixed = farm(USE)[0]
P.says(f"called again | \\${cost:.2f} | \\$8.07 |", f"gap 0 kWh | gap {gap:.0f} kWh", f"| 40 kW | {-x['grid'].min():.0f} kW |", "| 40 kWh | 0 kWh |", f"| \\${extra:.2f} | \\${told:.2f} |")
near(x["stored"][-1], 0)
P.says(f"The repaired program costs \\${fixed:.2f} a day, so the report is {100 * (1 - cost / fixed):.0f}% too low")
one = {k: fixed - farm(USE, (k,))[0] for k in ("end", "hours", "cable")}
P.says(f"In an otherwise correct program, the missing end condition lowers the cost by \\${one['end']:.2f}, the missing hours by \\${one['hours']:.2f}, and the missing limit on sales by \\${one['cable']:.2f}")
assert fixed - cost > sum(one.values()) + 1
P.says(f"Together they lower it by \\${fixed - cost:.2f}, more than the sum")
assert x["grid"][9] < 40 - 1e-6 and farm(USE)[1]["grid"][9] < 40 - 1e-6    # the cable has room at 6 p.m., so one more kilowatt-hour costs its price
near(CENTS[9] / 100, 0.30)
P.says("A value of \\$0.60 cannot be right", "for \\$0.30")
# the program of the page, and the code of its solution, as they stand
space = {}
run(cell("cell-battery"), space)
run(cell("cell-check"), space)
said = run(cell("cell-farm"), space)
assert said.split() == f"{cost:.2f} $ for the day, optimal {told:.2f} $ for 1 kWh more at 6 p.m.".split(), said
lines = run(solution("p-farm"), space).strip().split("\n")
want = [("failed", cost, 8.07), ("failed", 0, gap), ("failed", 40, 50), ("failed", 40, 0), ("failed", extra, told)]
assert len(lines) == 5
for line, (word, a_, b_) in zip(lines, want):
    got = line.split()
    assert got[0] == word
    near(got[1], a_, 0.0051)
    near(got[2], b_, 0.0051)
# the same lines on the 32 programs with some of the defects repaired: each check fails exactly when its own defect is still there
text = cell("cell-farm")
REPAIR = (("price /= 100 ", "price = price / 100 "), ("+ 0.9 * charge - discharge]", "+ 2 * (0.9 * charge - discharge)]"), ("grid <= 40,", "grid <= 40, grid >= -40,"),
          ("stored <= 80,", "stored <= 80, stored[11] >= 40,"), ("-balance.dual_value,", "-balance.dual_value / 2,"))      # in the order of the five lines
for made in itertools.product((False, True), repeat=5):
    code = text
    for yes, (old, new) in zip(made, REPAIR):
        assert code.count(old) == 1, old
        code = code.replace(old, new) if yes else code
    again = dict(space)
    said = run(code, again)
    words = [q.split()[0] for q in run(solution("p-farm"), again).strip().split("\n")]
    assert words == ["passed" if yes else "failed" for yes in made], (made, words)
    near.count += 5
near(float(said.split()[0]), fixed, 0.0051)                 # the last of them has no defect left

# ---------------------------------------------------------------- 27.4 a case by hand


def small(d1, d2):
    r = linprog([100, 20], A_ub=[[-1, 1 / 0.8], [0, -1]], b_ub=[-d1, -d2], bounds=[(0, None)] * 2)
    return r.fun, r.x


base, plan = small(10, 10)
near(plan[0], 22.5)
near(plan[1], 10)
near(small(11, 10)[0] - base, 100)
near(small(10, 11)[0] - base, 145)
P.says("which takes $10/0.8 = 12.5$ MWh in hour 1", "$10 + 12.5 = 22.5$ MW", "$22.5 \\cdot 100 + 10 \\cdot 20 = 2{,}450$", "needs 1.25 MW of solar and 1 MWh of store: \\$145")
near(base, 2450)

# ---------------------------------------------------------------- 27.5 three asserts
code = solution("p-asserts")
assert run(code, dict(space)) == ""
for k, words in ((0, "at most 1.00 MWh can be sold, found 2.00"), (1, "expected 0 $, found 50.00 $")):
    parts = code.split("refill=True")
    planted = "refill=True".join(parts[:k + 1]) + "refill=False" + "refill=True".join(parts[k + 1:])
    try:
        run(planted, dict(space))
        raise SystemExit("the planted defect was not found")
    except AssertionError as e:
        assert str(e) == words, str(e)
        near.count += 1
P.says("at most 1.00 MWh can be sold, found 2.00", "expected 0 \\$, found 50.00 \\$")

# ---------------------------------------------------------------- questions
near(1e-4 * 20e6, 2000)
P.says("within 0.01% of the best possible one. On a cost of \\$20 million that is \\$2,000")
P.done()
