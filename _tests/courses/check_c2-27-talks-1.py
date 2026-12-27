"""Numbers of session 27. The example talk uses paper 1 of the project page (G. Infanger, Technical Report SOL 92-8, 1992): its Table 2.1 is typed in
below, and everything that the page prints is computed from it. Second methods: the optimum of the whole model against the bounds of Benders
decomposition; the ends of the range against the least cost with the first capacity fixed there. The plan of both days is counted, and the
points of the talk are compared with those of the project page."""
import os
import re
from itertools import product

import numpy as np
import scipy.sparse as sp
from meridia import lp
from page_numbers import SITE, Page, near

P = Page("large-scale-optimization/27-talks-1")

# ---- Table 2.1 of the paper: costs in 100,000 dollars per MW per year, probabilities of demand (MW) and of the available share of each plant
BUILD, RUN = np.array([4.0, 2.5]), [4.3, 2.0, 0.5, 8.7, 4.0, 1.0, 10, 10, 10]
DEMAND = {900: 0.15, 1000: 0.45, 1100: 0.25, 1200: 0.15}
FIRST, SECOND = {1.0: 0.2, 0.9: 0.3, 0.5: 0.4, 0.1: 0.1}, {1.0: 0.1, 0.9: 0.2, 0.7: 0.5, 0.1: 0.1, 0.0: 0.1}
PRINTED = 24642.3                                              # Table 2.2, column "correct"
TABLES = [FIRST, SECOND, DEMAND, DEMAND, DEMAND]
CASES = np.array(list(product(*TABLES)))
PROB = np.prod(list(product(*[t.values() for t in TABLES])), axis=1)
N = len(CASES)
near(N, 1280)
near(PROB.sum(), 1)

# one scenario: output of both plants in three load levels, then the load not served
block = np.vstack([np.kron(np.eye(2, 3), -np.ones(3)), np.kron(np.ones(3), np.eye(3))])
W, Q = sp.kron(sp.eye(N), block), np.kron(PROB, RUN)
T = np.vstack([np.vstack([np.diag(c[:2]), np.zeros((3, 2))]) for c in CASES])
H = np.hstack([[0, 0, *c[2:]] for c in CASES])
COST, ROWS, LEAST = np.r_[BUILD, Q], sp.hstack([T, W]).tocsr(), np.r_[1000, 1000, np.zeros(9 * N)]

best = lp(COST, ROWS, H, lb=LEAST)
near(best.cost, 24642.32, 0.005)
near(best.cost, PRINTED, 0.05)
P.says("least yearly cost of 24,642.3, in units of 100,000 dollars, for 1,280 scenarios", "before the first run we set a tolerance of half a unit of the last digit, 0.05. We got 24,642.32",
       "least cost of a year, 100,000 dollars | 24,642.3 | 24,642.32 | 0.05 | 0% |", "Table 2.2")


def benders(group, start=(1000, 1000), gap=1e-4):
    """lower and upper bound of every round, with one cut for each group of scenarios"""
    size, x, rows, right, log = group.max() + 1, np.array(start, float), [], [], []
    pool = sp.csr_matrix((np.ones(N), (group, range(N))), (size, N))
    upper = np.inf
    while not log or upper - log[-1][0] > gap * upper:
        reply = lp(Q, W, H - T @ x)
        upper = min(upper, BUILD @ x + reply.cost)
        price = reply.dual.reshape(N, 5)
        rows.append(sp.hstack([pool @ (CASES[:, :2] * price[:, :2]), sp.eye(size)]))
        right.append(pool @ (CASES[:, 2:] * price[:, 2:]).sum(axis=1))
        master = lp(np.r_[BUILD, np.ones(size)], sp.vstack(rows), np.hstack(right), lb=np.r_[1000, 1000, np.zeros(size)])
        x = master.x[:2]
        log.append((master.cost, upper))
        assert master.cost <= best.cost + 1e-6 <= upper + 2e-6
    return np.array(log)


state = np.arange(N) // 64                                     # scenarios with the same state of both plants stand together
assert all(len({tuple(c) for c in CASES[state == g][:, :2]}) == 1 for g in range(20))
mean = PROB @ CASES
plan = lp(np.r_[BUILD, RUN], np.hstack([np.vstack([np.diag(mean[:2]), np.zeros((3, 2))]), block]), np.r_[0, 0, mean[2:]], lb=np.r_[1000, 1000, np.zeros(9)]).x[:2]
one, twenty, better = benders(np.zeros(N, int)), benders(state), benders(np.zeros(N, int), plan)
near(len(one), 15)
near(len(twenty), 7)
near(len(better), 13)
near(twenty[-1, 1] - twenty[-1, 0], 0, 1e-5)                   # a gap of 0%, at the optimum of the whole model
near(twenty[-1, 0], best.cost, 1e-5)
P.says("20 cuts: 7 rounds", "1 cut: 15", ">gap 0%</text>", ">only 2 of 15 rounds</text>", "20 cuts a round need 7 rounds, one cut needs 15", "a better start saves only 2 of the 15 rounds",
       "Slide 5 shows a range for the first capacity", '"Seven rounds instead of 15" is a claim about a method')

# ---- the first capacity if the cost may rise by 0.1%: both ends on the whole model, then the least cost with the capacity fixed at each end
limit = 1.001 * best.cost
within, right = sp.vstack([ROWS, sp.csr_matrix(-COST)]), np.r_[H, -limit]
unit = np.zeros(len(COST))
unit[0] = 1
ends = [lp(unit, within, right, lb=LEAST).cost, -lp(-unit, within, right, lb=LEAST).cost]
for end, side in zip(ends, (-1, 1)):
    for shift, sign in ((0, 0), (1, 1)):
        fixed = lp(COST, sp.vstack([ROWS, sp.csr_matrix(-unit), sp.csr_matrix(unit)]), np.r_[H, -end - side * shift, end + side * shift], lb=LEAST).cost
        assert abs(fixed - limit) < 1e-4 if not sign else fixed > limit + 1e-3, (end, fixed, limit)
low, high = ("%s" % format(round(v), ",") for v in ends)
P.says("%s MW" % high, ">%s</text>" % low, "the first capacity lies anywhere between %s and %s MW" % (low, high), "if the cost may rise by 0.1%")

# ---- the drawing: both bounds from round 3 on, and the bar of the last slide
lines = re.findall(r'<path class="ln cx" d="M(\d+ [\d.]+(?:L\d+ [\d.]+){4})"/>', P.raw)
assert len(lines) == 2, lines
for line, bound in zip(lines, (twenty[2:, 1], twenty[2:, 0])):
    points = np.array([p.split() for p in line.split("L")], float)
    np.testing.assert_allclose(points[:, 0], 26 + 31 * np.arange(5))
    np.testing.assert_allclose(points[:, 1], 130 - (bound - 24380) * 82 / 340, atol=0.06)
place = lambda mw: 12 + (mw - 1000) * 156 / 1400
left, stop = map(float, re.search(r'<path class="ln cx thick" d="M([\d.]+) 116H([\d.]+)"/>', P.raw).groups())
near(left, place(ends[0]), 0.06)
near(stop, place(ends[1]), 0.06)
near(float(re.search(r'<circle class="dt cx" cx="([\d.]+)" cy="116"', P.raw).group(1)), place(best.x[0]), 0.06)

# ---- the plan of both days: who speaks and who listens, scores and questions for each talk
days = [{}, {}]
for room, *cells in re.findall(r"^\| Room (\d) \| (.+?) \| (.+?) \|$", P.raw, re.M):
    for day, cell in zip(days, cells):
        speak, listen = (set(map(int, re.findall(r"\d+", part))) for part in re.match(r"teams (.+?) speak, teams (.+?) listen", cell).groups())
        assert len(speak) == len(listen) == 3 and not speak & listen
        day[room] = (speak, listen)
teams = set(range(1, 13))
for role in (0, 1):
    seen = [set().union(*(rooms[role] for rooms in day.values())) for day in days]
    assert seen[0] | seen[1] == teams and not seen[0] & seen[1]    # every team speaks on one day and listens on the other
assert all(day["1"][0] | day["1"][1] | day["2"][0] | day["2"][1] == teams for day in days)
near(2 * 3 * 2 / 3, 4)                                         # six listeners in a room, two scores each, three talks
near(2 * 3 * 1 / 3, 2)
P.says("Working in pairs, 24 students give twelve talks, three in each room on each day", "every talk gets four scores and two questions", "One talk in 17 minutes")

# ---- minutes: three talks fill their part, five slides fill the ten minutes, the clocks fit into their parts
parts = [int(m) for m in re.findall(r'data-min="(\d+)"', P.raw)]
near(sum(parts), 75)
clocks = [sum(int(m) for m in re.findall(r"(\d+) ", c)) for c in re.findall(r'data-clock="([^"]+)"', P.raw)]
near(3 * clocks[1], parts[1])
near(clocks[2], parts[2])
assert clocks[0] < parts[0]
slides = [tuple(map(int, s)) for s in re.findall(r">(\d+) to (\d+) min</text>", P.raw)]
assert slides == [(0, 2), (2, 4), (4, 6), (6, 8), (8, 10)], slides

# ---- the rubric: ten points, and the points of the project page
points = lambda text: [int(p) for p in re.findall(r"^\| (?:Claim and tolerance|Structure and method|Bounds and limits|Questions) \|.*\| (\d+) \|$", text, re.M)]
mine = points(P.raw)
near(len(mine), 4)
near(sum(mine), 10)
project = os.path.join(SITE, "learn", "courses", "large-scale-optimization", "project.qmd")
if os.path.exists(project):
    assert points(open(project, encoding="utf8").read()) == mine, "the points of the talk are not those of the project page"
P.done()
