"""Numbers of session 28. The figure, the example and the vote use paper 1 of the project page (G. Infanger, Technical Report SOL 92-8, 1992): its Table 2.1
is typed in below, and every number is computed from it. Second method everywhere: the bounds of Benders decomposition against the optimum of the whole
model, also for the two wrong models of the vote. Then the plan of the day is counted and compared with session 27, the project page and the syllabus.
Of the twelve questions only the given numbers are checked. Their answers are not public, so they do not belong into this file."""
import math
import os
import re
from itertools import product

import numpy as np
import scipy.sparse as sp
from meridia import lp
from page_numbers import SITE, Page, near
from scipy.stats import norm, t as student

P = Page("large-scale-optimization/28-talks-2")
COURSE = os.path.join(SITE, "learn", "courses", "large-scale-optimization")
source = lambda name: open(os.path.join(COURSE, name), encoding="utf8").read()

# ---- Table 2.1 of the paper: costs in 100,000 dollars per MW per year, probabilities of demand (MW) and of the available share of each plant
BUILD, RUN = np.array([4.0, 2.5]), np.array([4.3, 2.0, 0.5, 8.7, 4.0, 1.0, 10, 10, 10])
DEMAND = {900: 0.15, 1000: 0.45, 1100: 0.25, 1200: 0.15}
FIRST, SECOND = {1.0: 0.2, 0.9: 0.3, 0.5: 0.4, 0.1: 0.1}, {1.0: 0.1, 0.9: 0.2, 0.7: 0.5, 0.1: 0.1, 0.0: 0.1}
PRINTED = 24642.3                                              # Table 2.2, column "correct"
BLOCK = np.vstack([np.kron(np.eye(2, 3), -np.ones(3)), np.kron(np.ones(3), np.eye(3))])      # output of both plants in three load levels, load not served


class Model:
    def __init__(self, demand=DEMAND, same=False):
        """three independent demands, or the same demand in all three load levels"""
        levels = [demand] if same else [demand] * 3
        cases = np.array(list(product(FIRST, SECOND, *levels)))
        self.cases = np.hstack([cases, cases[:, 2:], cases[:, 2:]]) if same else cases
        self.prob = np.prod(list(product(FIRST.values(), SECOND.values(), *[d.values() for d in levels])), axis=1)
        self.n = n = len(cases)
        near(self.prob.sum(), 1)
        self.W, self.q = sp.kron(sp.eye(n), BLOCK), np.kron(self.prob, RUN)
        self.T = np.vstack([np.vstack([np.diag(c[:2]), np.zeros((3, 2))]) for c in self.cases])
        self.h = np.hstack([[0, 0, *c[2:]] for c in self.cases])
        self.c, self.rows, self.least = np.r_[BUILD, self.q], sp.hstack([self.T, self.W]).tocsr(), np.r_[1000, 1000, np.zeros(9 * n)]
        self.best = lp(self.c, self.rows, self.h, lb=self.least)

    def plan_for_means(self):
        mean = self.prob @ self.cases
        rows = np.hstack([np.vstack([np.diag(mean[:2]), np.zeros((3, 2))]), BLOCK])
        return lp(np.r_[BUILD, RUN], rows, np.r_[0, 0, mean[2:]], lb=np.r_[1000, 1000, np.zeros(9)]).x[:2]

    def benders(self, start=(1000, 1000), gap=1e-4, cuts=1, most=99):
        """one row for each round: the plan tried, its cost, the lower and the upper bound after the round, the estimate of the master"""
        group = np.arange(self.n) * cuts // self.n
        pool = sp.csr_matrix((np.ones(self.n), (group, range(self.n))), (cuts, self.n))
        x, rows, right, log, upper = np.array(start, float), [], [], [], np.inf
        while not log or (upper - log[-1][3] > gap * upper and len(log) < most):
            reply = lp(self.q, self.W, self.h - self.T @ x)
            cost, price = BUILD @ x + reply.cost, reply.dual.reshape(self.n, 5)
            upper = min(upper, cost)
            rows.append(sp.hstack([pool @ (self.cases[:, :2] * price[:, :2]), sp.eye(cuts)]))
            right.append(pool @ (self.cases[:, 2:] * price[:, 2:]).sum(axis=1))
            master = lp(np.r_[BUILD, np.ones(cuts)], sp.vstack(rows), np.hstack(right), lb=np.r_[1000, 1000, np.zeros(cuts)])
            log.append((*x, cost, master.cost, upper, master.x[2:].sum()))
            assert master.cost <= self.best.cost + 1e-6 <= upper + 2e-6
            x = master.x[:2]
        return np.array(log)


paper = Model()
near(paper.n, 1280)
near(paper.best.cost, PRINTED, 0.05)
usual, start = paper.benders(), paper.plan_for_means()
better = paper.benders(start)
gap = lambda log: 100 * (1 - log[:, 3] / log[:, 4])
extra = 100 * (better[:, 2] / paper.best.cost - 1)
near(len(usual), 15)
near(len(better), 13)

# ---- example 28.1: the strong answer
assert abs(extra[0] - 0.2) < 0.05 and "%.2f" % extra[0] == "0.23"
low, high = better[-1, 3:5]
assert 24641.7 <= low <= paper.best.cost <= high and 100 * (high / 24641.7 - 1) < 0.003
P.says("it costs only 0.2% more than the best plan", "This saved no more than two of the 15 rounds", "after its first cut the master asked for %s MW of plant 2" % format(round(better[1, 1]), ","),
       "No plan of this model costs less than 24,641.7, in 100,000 dollars a year, and ours is at most 0.003% above that", "The gap is 0.003%")
near(round(gap(better)[-1], 3), 0.003)
limit, unit, ends = 1.001 * paper.best.cost, np.zeros(len(paper.c)), []
unit[0] = 1
for sign in (1, -1):
    ends.append(sign * lp(sign * unit, sp.vstack([paper.rows, sp.csr_matrix(-paper.c)]), np.r_[paper.h, -limit], lb=paper.least).cost)
    near(lp(paper.c, sp.vstack([paper.rows, sp.csr_matrix(-unit), sp.csr_matrix(unit)]), np.r_[paper.h, -ends[-1], ends[-1]], lb=paper.least).cost, limit, 1e-4)
P.says("For 0.1%% more cost, plant 1 can have anything between %s and %s MW" % tuple(format(round(e), ",") for e in ends))

# ---- the figure: both lines of the gap, the extra cost of the plans tried, and what caption, note and drawing say about them
near(better[0, 5], 0)                                          # after the first cut the master believes that operation costs nothing
near(better[1, 0], 1000)
near(better[0, 3], BUILD @ better[1, :2])
P.says("7,596 MW of plant 2</text>", "at 7,596 MW of plant 2. A good start", ">0.23%</text>", ">47%</text>", "until its estimate of the operating cost is zero",
       "The gap falls below 0.01% in round 13 instead of round 15", "the start costs 0.23% more than the least cost, but the plan of the next round costs 47% more",
       "The usual start needs 15 rounds to a gap of 0.01 percent, the better start 13", "From round 4 to round 8 the two lines are close, and in round 7 the better start is behind",
       "Round 2: 47 percent, with 7,596 megawatts of the second plant. Round 3: 31 percent, round 4: 5 percent, round 5: 2 percent, then less than 1 percent")
assert [round(e) for e in extra[1:5]] == [47, 31, 5, 2] and max(extra[5:]) < 1
assert gap(better)[6] > gap(usual)[6] and gap(usual)[13] > 0.01 > gap(usual)[14] and gap(better)[11] > 0.01 > gap(better)[12]
assert max(abs(np.log10(gap(better)[3:8] / gap(usual)[3:8]))) < 0.2       # rounds 4 to 8, on the logarithmic axis
drawn = [np.array([p.split() for p in d.split("L")], float) for d in re.findall(r'<path class="ln (?:soft|cx thick)" d="M([\d. L]+)"/>', P.raw)]
near(len(drawn), 3)
for line, values, x, y in zip(drawn, (gap(usual), gap(better), extra), (lambda r: 66 + 16.5 * r, lambda r: 66 + 16.5 * r, lambda r: 102 + 15 * r),
                              (lambda g: 30 + 44 * (2 - np.log10(g)),) * 2 + (lambda e: 246 - 4.2 * e,)):
    np.testing.assert_allclose(line, np.c_[x(np.arange(len(values))), y(values)], atol=0.06)
dots = [tuple(map(float, d)) for d in re.findall(r'<circle class="dt \w+" cx="([\d.]+)" cy="([\d.]+)"', P.raw)]
assert dots == [tuple(p) for line in drawn for p in line]

# ---- the vote: the failed start after ten rounds, one demand for all load levels, two probabilities in the wrong order
second, third = Model(same=True), Model({900: 0.15, 1000: 0.25, 1100: 0.45, 1200: 0.15})
near(second.n, 80)
runs = [paper.benders(start, most=10)[-1, 3:5]] + [m.benders(gap=1e-9, cuts=20)[-1, 3:5] for m in (second, third)]
for (lower, upper), m in zip(runs, (paper, second, third)):
    assert lower <= m.best.cost + 1e-6 <= upper + 2e-6
for number, (lower, upper) in enumerate(runs, 1):
    share = 100 * (1 - lower / upper)
    assert share < 0.1
    P.says(r"| Run\ %d | %s | %s | %s%% |" % (number, format(lower, ",.2f"), format(upper, ",.2f"), "%.2f" % share if share > 1e-6 else "0"))
assert runs[0][1] < runs[1][0] and runs[1][1] < runs[2][0]     # the three intervals do not overlap
assert [lower <= PRINTED <= upper for lower, upper in runs] == [True, False, False]
P.says("Each run ends with a gap below 0.1%", "The paper prints 24,642.3, and only run 1 has this value between its bounds", "stopped after ten rounds",
       "It misses the published value by %.1f, whereas the tolerance was 0.05" % (second.best.cost - PRINTED), "80 scenarios, whereas the paper has 1,280",
       "The two wrong models have the smaller gaps")

# ---- who speaks and who listens: session 27 with the roles exchanged
numbers = lambda text: tuple(map(int, re.findall(r"\d+", text)))
today = {room: (numbers(speak), numbers(listen)) for room, speak, listen in re.findall(r"^\| Room (\d) \| teams ([\d, ]+) \| teams ([\d, ]+) \|$", P.raw, re.M)}
assert today == {"1": ((7, 8, 9), (4, 5, 6)), "2": ((10, 11, 12), (1, 2, 3))}, today
announced = {room: (numbers(speak), numbers(listen)) for room, speak, listen in
             re.findall(r"^\| Room (\d) \| [^|]+ \| teams ([\d, ]+) speak, teams ([\d, ]+) listen \|$", source("27-talks-1.qmd"), re.M)}
assert today == announced, "the rooms are not those that session 27 announces"
listened = {n for speak, listen in re.findall(r"^\| Room \d \| teams ([\d, ]+) speak, teams ([\d, ]+) listen \|", source("27-talks-1.qmd"), re.M) for n in numbers(listen)}
assert listened == {n for speak, _ in today.values() for n in speak} == set(range(7, 13))
P.says("The teams that listened in session 27 speak today", "A listener scores two talks and questions the third in writing", "If you listen, two scores and one written question")

# ---- minutes
parts = [int(m) for m in re.findall(r'data-min="(\d+)"', P.raw)]
near(sum(parts), 75)
talk, cards, rehearsal = [sum(int(m) for m in re.findall(r"(\d+) ", c)) for c in re.findall(r'data-clock="([^"]+)"', P.raw)]
assert parts == [5, 51, 12, 7], parts
near(talk, 17)
near(3 * talk, parts[1])
near(1 + 3 + cards, parts[2])                                   # one minute back from the rooms, three for the vote
near(2 + rehearsal, parts[3])                                   # two minutes for the rule of the exam
P.says("One talk in 17 minutes")

# ---- points: the talk as on the project page, the oral exam as in the record of the graded work (the syllabus is built from it)
mine = [int(p) for p in re.search(r"The points: claim and tolerance (\d), structure and method (\d), bounds and limits (\d), questions (\d)\.", P.text).groups()]
near(sum(mine), 10)
theirs = [int(p) for p in re.findall(r"^\| (?:Claim and tolerance|Structure and method|Bounds and limits|Questions) \|.*\| (\d+) \|$", source("project.qmd"), re.M)]
assert mine == theirs, "the points of the talk are not those of the project page"
rubric = [int(p) for p in re.findall(r"^\| [^|]+ \| (\d) \|$", P.raw[P.raw.index("{#oral}"):P.raw.index("{#rehearsal}")], re.M)]
assert len(rubric) == 4
near(sum(rubric), 10)
record = re.search(r'- id: "oral"\n(.*?)(?=\n- id:|\Z)', source("_work.yml"), re.S).group(1)
field = lambda name: re.search(r"^  %s: \"?([^\"\n]+)" % name, record, re.M).group(1)
minutes = int(re.search(r"(\d+) minutes", field("when")).group(1))
near(2 + 8 + 2 + 8, minutes)
P.says("takes %d minutes in finals week and counts for %s%% of the grade" % (minutes, field("weight")), "Each half is worth ten points, and the rubric is the same for both",
       "Two minutes are for reading and thinking, eight for your answer at the board, two for follow-up questions. The last eight minutes belong to your project")
assert field("ai") == "closed" and "A simple calculator is allowed. Books, notes, computers and AI assistants are not." in P.text
near(12 * 0.5, int(field("hours")))
P.says("Allow about six hours, or half an hour for each question")

# ---- the pool: twelve questions in the order of the sessions, each with three parts, and a row of the table for each
pool = re.findall(r'::: \{\.cx-discuss data-label="Question (\d+)"\}\n### (.+?) \{#(oral-\w+)\}\n(.*?)\n:::', P.raw, re.S)
sessions = [*range(16, 27), "all"]
assert [(int(n), i) for n, _, i, _ in pool] == [(k, "oral-%s" % s) for k, s in enumerate(sessions, 1)]
rows = re.findall(r"^\| \[(\d+)\. (.+?)\]\(#(oral-\w+)\) \| (.+?) \|$", P.raw, re.M)
assert [r[:3] for r in rows] == [q[:3] for q in pool]
for (_, title, ident, text), row in zip(pool, rows):
    assert re.findall(r"^\((\w)\) ", text, re.M) == ["a", "b", "c"], title
    links = re.findall(r"\[(?:Definition|Theorem|Proposition|Algorithm|Assumption|Lemma) (\d+)\.\d+\]\((\d+)-[\w-]+\.html#[\w-]+\)\{\.cx-ref\}", row[3])
    assert links and len(links) == row[3].count("]("), title
    if ident != "oral-all":
        s = ident[-2:]
        also = {"17"} if s == "20" else set()                  # a risk measure on a sample needs the theorem on sampled problems
        assert text.strip().startswith("[Session %s](%s-" % (s, s)) and {n for pair in links for n in pair} == {s} | also, title
    else:
        assert text.strip().startswith("Sessions 17 to 23.") and all(a == b and 17 <= int(a) <= 23 for a, b in links)
P.says("There is one question for each session from 16 to 26, and one that combines sessions 17 to 23")

# given numbers of the questions: probabilities add up to one, quantiles and the bound of the budget set are those of the sessions
text = {q[2]: q[3] for q in pool}
for ident, count in (("oral-18", 2), ("oral-all", 2)):
    given = re.findall(r"with probability (0\.\d+)", text[ident])
    near(len(given), count)
    near(sum(map(float, given)), 1)
near(sum(map(float, re.search(r"with probabilities ([\d., and]+)\.", text["oral-20"]).group(1).replace(" and", ",").split(","))), 1)
assert "with the quantiles 2.3 for the lower and 2 for the upper one" in text["oral-17"] and "Nine samples" in text["oral-17"]
near(student.ppf(0.975, 9 - 1), 2.3, 0.05)
near(norm.ppf(0.975), 2, 0.05)
assert "with a probability of at most 10%" in text["oral-23"] and "with $z = 1.28$" in text["oral-23"]
near(norm.ppf(0.9), 1.28, 0.005)
assert r"For four coefficients and $\Gamma = 2$ the probability bound of the budget set is 61%" in text["oral-21"]
near(math.exp(-2 ** 2 / (2 * 4)), 0.61, 0.005)
P.done()
