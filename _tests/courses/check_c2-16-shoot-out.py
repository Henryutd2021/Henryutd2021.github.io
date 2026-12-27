"""Numbers of session 16: each is computed here from the statement of the problem or from the recorded runs, then looked for on the page.
With --record the script makes the recorded runs again, with the code cells of the page, and writes assets/learn/courses/data/race_runs.json."""
import contextlib
import io
import json
import os
import re
import sys
import time

import numpy as np
import scipy.sparse as sp
from meridia import lp, mini, whole
from page_numbers import Page, near, SITE

P = Page("large-scale-optimization/16-shoot-out")
FILE = os.path.join(SITE, "assets", "learn", "courses", "data", "race_runs.json")
STOPS = (0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001)
TEAMS = [("Benders", "benders"), ("Columns", "columns"), ("ADMM", "admm"), ("First order", "first_order")]


def page_code():
    """the namespace after the six cells that define the referee and the four methods"""
    ns = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for code in re.findall(r"^```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)[:6]:
            exec(code, ns)
    return ns


def put(ns, **kw):
    m = mini(**kw)
    ns.update(m=m, c=m.cx, weeks=m.blocks, n=len(m.cx), B=len(m.blocks))
    ns["board"].clear()
    return m


def record(repeat=5, limit=10):
    ns, four = page_code(), lambda v: float("%.4g" % v)
    cases = [(r, w) for r in (2, 3, 4, 5) for w in (4, 8, 12)]
    best, size, cost = {}, {}, {}
    for k in range(repeat):                                       # whole passes, so that a disturbance does not hit one method only
        for i, (r, w) in enumerate(cases):
            m = put(ns, regions=r, weeks=w, step=6)
            t = time.perf_counter()
            A = whole(m)
            s = lp(*A)
            t = time.perf_counter() - t
            size[i], cost[i] = (A[1].shape[0], len(m.cx)), s.cost
            if (i, 4) not in best or t < best[i, 4][0][0]:
                best[i, 4] = [(t, s.cost, s.cost)]
            for j, (team, f) in enumerate(TEAMS):
                ns[f](0.001, limit)
                run = ns["board"][team]
                if (i, j) not in best or (len(run), -run[-1][0]) > (len(best[i, j]), -best[i, j][-1][0]):
                    best[i, j] = list(run)
            print("pass", k + 1, (r, w), [round(best[i, j][-1][0], 3) for j in range(5)], flush=True)
    big = {k: [] for k in ("scenarios", "rows", "whole", "pivots", "benders", "rounds")}
    for S in (1, 2, 4, 8, 16, 32):
        t_whole, t_benders = [], []
        for _ in range(3):
            m = put(ns, regions=3, weeks=12, scenarios=S, step=6)
            t = time.perf_counter()
            A = whole(m)
            s = lp(*A)
            t_whole.append(time.perf_counter() - t)
            ns["benders"](0.001, 300)
            run = ns["board"]["Benders"]
            t_benders.append(run[-1][0])
            assert run[-1][1] - 0.1 <= s.cost <= run[-1][2] + 0.1
        for key, v in zip(big, (S, A[1].shape[0], four(min(t_whole)), s.iterations, four(min(t_benders)), len(run))):
            big[key].append(v)
        print("scenarios", S, [big[k][-1] for k in big], flush=True)
    long = {k: [] for k in ("case", "method", "seconds", "lower", "upper")}
    for (i, j), run in sorted(best.items()):
        for t, a, b in run:
            for key, v in zip(long, (i, j, four(t), round(float(a), 2), round(float(b), 2))):
                long[key].append(v)
    names = [t for t, _ in TEAMS] + ["Whole model"]
    out = {"about": "Runs recorded for session 16 of Large-Scale Optimization for Energy Systems, on 25 December 2026. Twelve instances mini(regions, weeks, step=6), solved by the code "
           "of the session page until the gap is 0.1% or 10 seconds have passed. case and method: row numbers, from 0, in regions, weeks, rows and capacities, and in methods. "
           "seconds: since the start of the run. lower, upper: best bounds after a round, million $ a year; the whole model has one row, at its optimum. The settings of ADMM and of "
           "the first-order method were chosen on two other instances (2 and 4 regions, 6 weeks). big_: three regions, twelve weeks and 1 to 32 random scenarios; big_whole: seconds "
           "of the simplex method for the whole model, big_pivots: its iterations, big_benders and big_rounds: seconds and rounds of Benders decomposition to a gap of 0.1%. "
           "One thread of an Apple M6, Python 3.14, HiGHS 1.13.1, Clarabel 0.11.1, NumPy 2.4.6, SciPy 1.18.0. The fastest of five repetitions, of three for big_. "
           "© 2026 Honglin Li, all rights reserved (https://henryutd2021.github.io/copyright.html).",
           "columns": dict(methods=names, regions=[r for r, _ in cases], weeks=[w for _, w in cases], rows=[size[i][0] for i in range(12)],
                           capacities=[size[i][1] for i in range(12)], **long, **{"big_" + k: v for k, v in big.items()})}
    for (i, j), run in best.items():                              # rounding must not move the round in which a gap is reached
        for g in STOPS:
            hit = [[(b - a) <= g * b for _, a, b in q] for q in (run, [(0, round(float(a), 2), round(float(b), 2)) for _, a, b in run])]
            assert hit[0] == hit[1], (i, j, g)
    with open(FILE, "w", encoding="utf8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("written:", os.path.getsize(FILE), "bytes,", len(long["case"]), "rounds")


if "--record" in sys.argv:
    record()
    sys.exit()

mean, geo = lambda r: float(np.mean(r)), lambda r: float(np.exp(np.mean(np.log(r))))
back = lambda r: 1 / np.asarray(r, float)

# the vote and the audit
r = np.array([0.5, 2, 2, 0.5])
near(mean(r), 1.25), near(mean(back(r)), 1.25), near(geo(r), 1), near(1 / 1.25, 0.8)
a = np.array([0.5, 0.5, 0.5, 4])
P.says(f"arithmetic mean of the ratios B/A is {mean(a):.3f}. By this mean B takes {mean(a) - 1:.1%} more time", "The ratios A/B are 2, 2, 2 and 0.25", f"Their arithmetic mean must be 1/{mean(a):.3f} = {1 / mean(a):.2f}")
assert back(a).tolist() == [2, 2, 2, 0.25] and abs(mean(back(a)) - 1 / mean(a)) > 0.8                              # line 3 is wrong, and the only wrong line
P.says(f"geometric mean of the ratios B/A is {geo(a):.2f}. By this mean B takes {1 - geo(a):.0%} less time", f"(2 + 2 + 2 + 0.25)/4 = {mean(back(a)):.2f}", f"the arithmetic mean gives A {mean(back(a)) - 1:.0%} more time")
assert (a == 0.5).sum() == 3 and a[3] == 4                                                                            # "half the time on three of them and four times the time on the fourth"
b = np.array([1.1, 1.1, 1.1, 0.1])
assert geo(b) < 0.61 and (b < 1).mean() == 0.25                                                                       # a small geometric mean does not mean "usually faster"

# session 7: the master problem 25 x + theta after the first cut; the plans are priced with Q(x) = max(3600 - 30 x, 900) for x >= 30
Q = lambda x: max(3600 - 30 * x, 900)
master = lp([25, 1], [[1, 0], [30, 1]], [30, 3600])
costs = [25 * x + Q(x) for x in (30, 120)]
best = lp([25, 1], [[1, 0], [30, 1], [0, 1]], [30, 3600, 900])
gap = (min(costs) - master.cost) / min(costs)
P.says(f"30 MW at a total cost of ${costs[0]:,.0f} and then 120 MW at ${costs[1]:,.0f}", f"reached the value {master.cost:,.0f}")
P.says(f"= {gap:.1%}".replace("%", r"\%"), f"3{{,}}450 - 3{{,}}000 = {min(costs) - master.cost:.0f}$ dollars more than the optimum, {gap:.1%} of its own cost", f"optimum is {best.cost:,.0f}, so the plan is in fact {min(costs) - best.cost:.0f} dollars too expensive, which is {1 - best.cost / min(costs):.1%} of its cost")
P.says(f"With bounds of 750 and {costs[0]:,.0f} dollars that is {1 - 750 / costs[0]:.1%}", f"Divided by the lower bound it would be {costs[0] / 750 - 1:.0%}", "1.00% against 1.01%")
near(0.01 / 0.99, 0.0101, 5e-5)

# the race: the four methods of the page, the model with copies, and the facts about T_b and the limits of the variables
ns = page_code()
m = put(ns, regions=3, weeks=4, step=6)
A = whole(m)
opt = lp(*A).cost
near(lp(*A, solver="ipm").cost, opt, 1e-3)
assert all((b.T.data >= 0).all() for b in m.blocks)
n, B = len(m.cx), len(m.blocks)
W, T = [b.W for b in m.blocks], [b.T for b in m.blocks]
rows = [[None] * (B + 1) + [None] * B for _ in range(2 * B)]
I = sp.identity(n)
for b in range(B):
    rows[b][1 + b], rows[b][1 + B + b] = T[b], W[b]
    rows[B + b][0], rows[B + b][1 + b] = I, -I
copies = lp(np.concatenate([m.cx, np.zeros(n * B)] + [b.q for b in m.blocks]), sp.bmat(rows), np.concatenate([b.h for b in m.blocks] + [np.zeros(n * B)]),
            np.concatenate([np.tile(m.ux, B + 1), np.full(sum(len(b.q) for b in m.blocks), np.inf)]))
near(copies.cost, opt, 1e-3)
boxed = lp(A[0], A[1], A[2], np.minimum(A[3], max(m.ux)))
near(boxed.cost, opt, 1e-6)
P.says(f"{A[1].shape[0]:,} rows, {A[1].shape[1]:,} columns", f"{opt:,.1f} M$ is the optimal cost")
to = lambda run, g: next((k for k, (_, x, y) in enumerate(run, 1) if y - x <= g * y), None)
table = {"Benders, one cut per week": "1 master problem, 4 weeks", "Column generation": "1 master problem, 4 weeks",
         "ADMM": "4 weeks with a quadratic penalty, 8 for the bounds", "First order": "500 steps, 4 weeks"}
with contextlib.redirect_stdout(io.StringIO()):
    for (team, f), (name, work) in zip(TEAMS, table.items()):
        calls = {"lp": 0, "qp": 0}
        real = {k: ns[k] for k in calls}
        for k in calls:
            ns[k] = lambda *a, k=k, **kw: (calls.__setitem__(k, calls[k] + 1), real[k](*a, **kw))[1]
        ns[f](0.001)
        run = ns["board"][team]
        ns.update(real)
        assert run[-1][1] <= opt + 1e-3 and run[-1][2] >= opt - 1e-3, team
        P.says(f"| {name} | {work} |", f"{team:<12}" + "".join(f"{to(run, g):>6}" for g in (0.05, 0.01, 0.001)))
        K = len(run)
        assert calls == {"Benders": {"lp": 5 * K, "qp": 0}, "Columns": {"lp": 5 * K, "qp": 0}, "ADMM": {"lp": 8 * K + 4, "qp": 4 * K}, "First order": {"lp": 4 * K, "qp": 0}}[team], (team, calls, K)
cells = re.findall(r"^```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)
out = io.StringIO()
with contextlib.redirect_stdout(out):                               # the board with its times: building the model counts for the referees as for the teams
    exec(cells[6].replace("show_seconds = False", "show_seconds = True"), ns)
clock = re.findall(r"^(\d+\.\d{3}) s (.*)$", out.getvalue(), re.M)
assert [name for _, name in clock] == [t for t, _ in TEAMS] + ["whole model"] and all(float(v) > 0 for v, _ in clock) and ns["seconds"] > ns["answer"].seconds
half = to(ns["board"]["Benders"], 0.01) / to(ns["board"]["ADMM"], 0.01)
near(half, 2, 0.01)                                                # "ADMM needs half the rounds"

# the recorded runs: the figure, the notes, the table behind the lab
C, about = (json.load(open(FILE, encoding="utf8"))[k] for k in ("columns", "about"))
P.says(*re.findall(r"(?:Python|HiGHS|Clarabel|NumPy|SciPy) \d+(?:\.\d+)+", about), "on one thread of an Apple M6 on 25 December 2026", "the fastest of five repetitions counts", "with two and four regions and six weeks",
       "The settings of ADMM and of the first-order method appear in the cells of the race")
assert all(t in about for t in ("One thread of an Apple M6", "on 25 December 2026", "The fastest of five repetitions", "The settings of ADMM and of the first-order method were chosen on two other instances (2 and 4 regions, 6 weeks)"))
assert len(re.findall(r"(?:Python|HiGHS|Clarabel|NumPy|SciPy) \d", about)) == 5 and "rho=0.3" in P.raw and "weight=3, steps=500" in P.raw
N, col = len(C["regions"]), {k: np.array(C[k]) for k in ("case", "method", "seconds", "lower", "upper")}


def time_to(i, s, g):
    hit = (col["case"] == i) & (col["method"] == s) & (col["upper"] - col["lower"] <= g * col["upper"])
    return col["seconds"][hit].min() if hit.any() else np.inf


times = {g: np.array([[time_to(i, s, g) for s in range(5)] for i in range(N)]) for g in (*STOPS, 0)}
race = [i for i in range(N) if (C["regions"][i], C["weeks"][i]) == (3, 4)][0]
whole_time = times[0][race, 4]
assert list(np.argsort(times[0.001][race, :4])) == [0, 3, 1, 2]    # the order of the second drawing
word = {7: "a seventh", 8: "an eighth", 9: "a ninth", 10: "a tenth"}[round(times[0.001][race, :4].min() / whole_time)]
P.says(f"solved the whole model in {word} of the time of the fastest team")
assert all((times[g][:, :4].min(axis=1) > times[0][:, 4]).all() for g in STOPS)      # the whole model wins on every instance
for g, name in ((0.1, "10%"), (0.01, "1%"), (0.001, "0.1%")):
    t = np.minimum(times[g][:, :4], 10)
    cells = "".join(f"<td>{geo(t[:, s] / t[:, 0]):.1f}" + (f", {np.isinf(times[g][:, s]).sum()} missed" if np.isinf(times[g][:, s]).any() else "") + "</td>" for s in (1, 2, 3))
    P.says(f"<tr><td>{name}</td>{cells}</tr>")
assert sorted(set(C["regions"])) == [2, 3, 4, 5] and sorted(set(C["weeks"])) == [4, 8, 12] and N == 12
P.says("two to five regions with four, eight and twelve weeks")
ratio, rounds, pivots = np.array(C["big_benders"]) / C["big_whole"], C["big_rounds"], np.array(C["big_pivots"])
P.says(f"{min(rounds)} to {max(rounds)} rounds at every size", "The recorded runs cross between 16 and 32 scenarios")
assert C["big_scenarios"] == [1, 2, 4, 8, 16, 32] and ratio[4] > 1 > ratio[5] and (pivots[1:] / pivots[:-1] > 1.9).all() and (pivots[1:] / pivots[:-1] < 2.2).all()
assert (np.diff(np.array(C["big_whole"])[1:] / pivots[1:]) > 0).all()                 # seconds for a pivot
growth = np.array(C["big_benders"][5]) / C["big_benders"][0]
assert 16 < growth < 64 < C["big_whole"][5] / C["big_whole"][0]                       # 32 times the blocks: about in proportion, and much faster

# the examples on means and profiles
tA, tB = np.array([1, 1, 1, 100.]), np.array([2, 2, 2, 50.])
r = tB / tA
P.says(f"It is {mean(r):.3f} for B to A and {mean(back(r)):.3f} for A to B", f"A saves {1 - 1 / mean(r):.0%} of B's time, by the second {1 - mean(back(r)):.1%}", f"The product is ${mean(r) * mean(back(r)):.2f}")
P.says(f"$4^{{1/4}} = {geo(r):.2f}$ for B to A and $1/1.41 = {geo(back(r)):.2f}$", f"B takes {geo(r) - 1:.0%} longer", f"A needs {tA.sum():.0f} s in all, B {tB.sum():.0f} s. Their ratio of {tB.sum() / tA.sum():.2f}")
near(4 ** 0.25, geo(r), 1e-12)
inf = np.inf
E = np.array([[10, 20, inf], [60, 30, 15], [80, 60, 20], [32, 24, 8]])
P.says("| 1 | 10 | 20 | fails | 10 |", "| 2 | 60 | 30 | 15 | 15 |", "| 3 | 80 | 60 | 20 | 20 |", "| 4 | 32 | 24 | 8 | 8 |")
R = E / E.min(axis=1, keepdims=True)
assert R.tolist() == [[1, 2, inf], [4, 2, 1], [4, 3, 1], [4, 3, 1]]
F = lambda R, s, tau: float((R[:, s] <= tau).mean())
assert [F(R, 0, 1), F(R, 0, 3.99), F(R, 0, 4)] == [0.25, 0.25, 1] and [F(R, 1, 1.99), F(R, 1, 2), F(R, 1, 2.99), F(R, 1, 3)] == [0, 0.5, 0.5, 1] and [F(R, 2, 1), F(R, 2, 1e9)] == [0.75, 0.75]
two = E[:, :2] / E[:, :2].min(axis=1, keepdims=True)
assert E[:, :2].min(axis=1).tolist() == [10, 30, 60, 24] and [F(two, 0, 1), F(two, 1, 1)] == [0.25, 0.75]

# practice
E = np.array([[4, 8, 2], [12, 6, 18], [90, 30, 45], [20, 40, inf]])
P.says("| 1 | 4 | 8 | 2 |", "| 2 | 12 | 6 | 18 |", "| 3 | 90 | 30 | 45 |", "| 4 | 20 | 40 | fails |")
R = E / E.min(axis=1, keepdims=True)
assert R.T.tolist() == [[2, 2, 3, 1], [4, 1, 1, 2], [1, 3, 1.5, inf]]
q = E[:, 1] / E[:, 0]
P.answers("p-profile", [100 * F(R, 0, 2), 100 * F(R, 1, 1), geo(q)])
near(np.prod(q), 2 / 3), P.says(f"its fourth root is {geo(q):.3f}", f"Q takes {1 - geo(q):.0%} less time than P")
assert [F(R, s, 3) for s in range(3)] == [1, 0.75, 0.75] and [F(R, 0, 1), F(R, 1, 1), F(R, 1, 2), F(R, 1, 4), F(R, 2, 1), F(R, 2, 1.5)] == [0.25, 0.5, 0.75, 1, 0.25, 0.5]
warm = lambda k: 20 + 4 * (k - 1)
P.answers("p-warm", [20 / 12, next(k for k in range(1, 11) if warm(k) < 12 * k)])
P.says(f"needs {warm(10) / 10:.1f} s on average"), near(warm(2), 24)
near(mean([0.5, 2]) * mean([2, 0.5]), 1.25 * 1.25)
assert all(mean([0.5, 2] + [1] * n) > 1 for n in range(50))                                                            # with ones added

# the learner's own record: the code of the solution, on its four instances
own = [i for i in range(N) if C["regions"][i] in (2, 3) and C["weeks"][i] in (4, 8)]
t = times[0.01][own, :4]
P.says("%.0f for Benders decomposition, %.1f for column generation, %.1f for ADMM and %.1f for the first-order method" % tuple(geo(t[:, s] / t[:, 0]) for s in range(4)))
code = re.search(r"\{#p-own\}.*?```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M).group(1)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    exec(code, ns)
P.answers("p-own", [to(ns["board"]["Benders"], 0.01)])                             # the last of its instances: three regions, eight weeks
assert len(re.findall(r"[\d.]+", out.getvalue())) == 4 and np.array(ns["times"]).shape == (4, 4)
for i, row in zip(own, ns["ratio"]):                                               # its times rank the slow and the fast methods as the record does
    assert max(row[0], row[3]) < min(row[1], row[2]) and max(times[0.01][i, [0, 3]]) < min(times[0.01][i, [1, 2]])
P.done()
