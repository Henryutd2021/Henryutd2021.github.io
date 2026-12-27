"""Numbers of session 28: the poster of the town is solved again from the values of the project page (a linear program with 8,760 hours), with its prices,
its curve and its plan in the weather of 2024. The eight changed assumptions of the lab are solved, too, and compared with the plans stored in the lab, the
page's table and the two rules for the estimate. The minutes, the routes and the rubric are added up and compared with the project page."""
import itertools
import json
import os
import re
import subprocess

import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import SITE, Page, near

P, PROJECT = Page("energy-optimization/28-project-fair"), Page("energy-optimization/project")
Y25, Y24, SHEET = load("island_2025"), load("island_2024"), load("cost_sheet")
FIX = {p: 1000 * v for p, v in zip(SHEET["plant"], SHEET["fixed"])}       # $ per MW per year
T, R = 8760, np.sqrt(0.85)


def town(share=0.9, line=None, grow=1.0, wind=1.0, battery=1.0, buy=60.0, year=Y25, limit=None, aim=None, below=None, more=0.0):
    """Least cost of the town in million $ a year. limit: MWh bought at most, in place of the share. aim, below: smallest value of aim(wind, solar, battery)
    among the plans that cost at most `below`. more: MWh of further use, hour by hour. Returns the value, the plan (MW, MW, MW, GWh) and the multipliers of the balance and of the limit in $/MWh."""
    use = year["load"] / 10 * grow + more
    w, s, b = (cp.Variable(1, nonneg=True) for _ in range(3))
    bought, used, charge, discharge, stored = (cp.Variable(T, nonneg=True) for _ in range(5))
    balance = bought + used + discharge - charge >= use
    most = cp.sum(bought) <= ((1 - share) * use.sum() if limit is None else limit)
    rules = [balance, most, used <= w * year["wind"] + s * year["solar"], charge <= b, discharge <= b, stored <= 4 * b,
             stored == cp.hstack([stored[-1:], stored[:-1]]) + R * charge - discharge / R]
    if line is not None:
        rules.append(bought <= line)
    cost = (FIX["Wind"] * wind * w[0] + FIX["Solar"] * s[0] + FIX["Battery"] * battery * b[0] + buy * cp.sum(bought)) / 1e6
    if aim:
        rules.append(cost <= below)
    q = cp.Problem(cp.Minimize(aim(w[0], s[0], b[0]) if aim else cost), rules)
    q.solve(solver=cp.CLARABEL)
    assert q.status == "optimal", q.status
    plan = [w.value[0], s.value[0], b.value[0], bought.value.sum() / 1000]
    return q.value, plan, None if aim else balance.dual_value * 1e6, None if aim else most.dual_value * 1e6, bought.value


# ---------------------------------------------------------------- the poster
USE = Y25["load"].sum() / 10                            # MWh a year
V, PLAN, PRICE, LIMIT, BOUGHT = town()
near(Y25["load"].max() / 10, 100, 1e-9)                  # the line of 100 MW can never be full
POINT = LIMIT * USE / 100 / 1e6                         # million $ a year for one more point of the share
PARTS = [0.138 * PLAN[0], 0.071 * PLAN[1], 0.124 * PLAN[2], 0.06 * PLAN[3]]
near(sum(PARTS), V, 1e-3)
for aim, k in ((lambda w, s, b: w, 0), (lambda w, s, b: -w, 0), (lambda w, s, b: s, 1), (lambda w, s, b: -s, 1), (lambda w, s, b: b, 2), (lambda w, s, b: -b, 2)):
    near(town(aim=aim, below=V + 1e-5)[1][k], PLAN[k], 0.06)                                            # the plan is the only best one
DRAWN = re.findall(r"<svg.*?</svg>", re.search(r'<figure class="cx-fig" id="fig-poster">(.*?)</figure>', P.raw, re.S).group(1), re.S)      # for a wide window, for a phone
WORDS = [" ".join(re.findall(r"<text[^>]*>([^<]*)</text>", svg)) for svg in DRAWN]
bag = lambda w: sorted(x.strip(".") for x in w.split())
assert len(DRAWN) == 2 and bag(WORDS[0]) == bag(WORDS[1]), "the two drawings of the poster do not say the same"
words = WORDS[0]
for name, mw, cost in zip(("Wind", "Solar", "Battery"), PLAN, PARTS):
    assert all(f"{name} {mw:.0f} {cost:.1f}" in w for w in WORDS), (name, mw, cost)
for phrase in (f"Bought {PARTS[3]:.1f} A year {V:.1f}", f"Bought ≤ {round(0.1 * USE, -1):,.0f} MWh, a tenth of the use", f"${POINT:.2f} million a year", "One more MW of line: $0", "Battery of 4 hours, 85% round trip"):
    assert all(phrase in w for w in WORDS), phrase
rounded = sum(round(x, 1) for x in PARTS)
P.says(f"add up to {rounded:.1f} and not to {V:.1f}")
buying = BOUGHT > 1e-3
near(PRICE[buying].max(), PRICE[buying].min(), 1e-2)     # the same price in every hour in which the town buys
near(PRICE[buying].mean(), 60 + LIMIT, 1e-2)
assert all(f"One more MWh to supply while the town buys, same allowance: ${PRICE[buying].mean():.0f}" in w for w in WORDS)
# the price of the balance holds with the megawatt-hours that the town may buy unchanged. The allowance is a tenth of the use, so use that grows brings a tenth
# of a megawatt-hour of allowance with it and costs less. Both are solved again, with one more MWh in each of 200 hours in which the town buys.
HOURS = np.zeros(T)
HOURS[np.flatnonzero(buying)[::len(np.flatnonzero(buying)) // 200][:200]] = 1
SAME, GROWN, USE_PRICE = (town(limit=0.1 * USE, more=HOURS)[0] - V) * 1e6 / 200, (town(more=HOURS)[0] - V) * 1e6 / 200, PRICE[buying].mean() - 0.1 * LIMIT
assert PRICE[buying].mean() - 1e-2 <= SAME < PRICE[buying].mean() + 1 and USE_PRICE - 1e-2 <= GROWN < USE_PRICE + 1         # never below the estimate, and close to it
assert f"{GROWN:.0f}" == f"{USE_PRICE:.0f}" and GROWN < SAME - 10
P.says(f"one more megawatt-hour to supply costs \\${60 + LIMIT:.0f}, as long as the {round(0.1 * USE, -1):,.0f} MWh that it may buy stays the same. The energy costs \\$60.",
       f"that costs \\${LIMIT:.0f}", f"the allowance grows by a tenth of the increase, and the megawatt-hour costs about \\${USE_PRICE:.0f}",
       f"\\${PRICE[buying].mean():.0f} for one more megawatt-hour to supply, in hours when the town buys and with the allowance unchanged", f"150 MW of wind for \\${PARTS[0]:.1f} million")
LAB_TEXT = open(os.path.join(SITE, "assets", "learn", "courses", "energy-optimization", "28-project-fair.js")).read()
assert 'mwh: "One more MWh to supply while the town buys, same allowance"' in LAB_TEXT and f"mwh: {PRICE[buying].mean():.0f}," in LAB_TEXT
near(round(0.1 * USE, -1), 0.1 * USE, 1)

# the plan of the poster in the weather of 2024: least purchase with the same plants
use = Y24["load"] / 10
grid, used, ch, dis, e = (cp.Variable(T, nonneg=True) for _ in range(5))
q = cp.Problem(cp.Minimize(cp.sum(grid)), [grid + used + dis - ch >= use, used <= PLAN[0] * Y24["wind"] + PLAN[1] * Y24["solar"], ch <= PLAN[2], dis <= PLAN[2],
                                           e <= 4 * PLAN[2], e == cp.hstack([e[-1:], e[:-1]]) + R * ch - dis / R])
q.solve(solver=cp.CLARABEL)
assert all(f"With the data of 2024 the plan covers {100 * (1 - q.value / use.sum()):.0f}%" in w for w in WORDS)

# the curve: five points are solved here, and all of them are those of Figure 1 of the project page, whose axes are inverted
def points(text, x0, width, y0, height):
    d = re.search(r'<path class="ln cx thick" d="M([^"]+)"', text).group(1)
    return [(70 + 30 * (float(a) - x0) / width, 70 * (y0 - float(b)) / height) for a, b in (p.split() for p in d.split("L"))]


mine, small = points(DRAWN[0], 236, 166, 322, 176), points(DRAWN[1], 48, 220, 598, 176)
theirs = points(re.search(r'id="fig-example">(.*?)</figure>', PROJECT.raw, re.S).group(1), 34, 234, 250, 216)
assert len(mine) == len(small) == len(theirs) == 14
for line in (mine, small):
    for (a, b), (c, d) in zip(line, theirs):
        near(a, c, 0.03)
        near(b, d, 0.06)
SHARE = {s: town(share=s / 100) for s in (70, 85, 95, 100)} | {90: (V, PLAN, PRICE, LIMIT, BOUGHT)}
for s, r in SHARE.items():
    near(min(abs(v - r[0]) for x, v in mine if abs(x - s) < 0.05), 0, 0.03)
first, last = SHARE[90][0], SHARE[100][0] - SHARE[90][0]
assert last > first and all({f"{last:.0f}", f"{first:.0f}"} <= set(re.findall(r">(\d+)</text>", svg)) for svg in DRAWN)

# ---------------------------------------------------------------- the eight changes of the lab
LAB = os.path.join(SITE, "assets", "learn", "courses", "energy-optimization", "28-project-fair.js")
code = "const K=require(%s);console.log(JSON.stringify(K.CASES.map(c=>({key:c.key,kind:c.kind,guess:c.guess,why:c.why,change:K.change(c),run:K.PARTS.map(k=>c.run[k])}))))" % json.dumps(LAB)
lab = {c["key"]: c for c in json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)}
RUNS = {"share95": SHARE[95], "share85": SHARE[85], "use": town(grow=1.1), "line": town(line=40), "wind": town(wind=1.2), "dear": town(battery=2), "cheap": town(battery=0.5), "buy": town(buy=90)}
printed = {"share95": 5 * round(POINT, 2), "share85": -5 * round(POINT, 2), "use": 0.1 * round(V, 1), "line": 0, "wind": 0.2 * round(PARTS[0], 1), "dear": round(PARTS[2], 1),
           "cheap": -0.5 * round(PARTS[2], 1), "buy": 0.5 * round(PARTS[3], 1)}
exact = {"share95": 5 * POINT, "share85": -5 * POINT, "use": 0.1 * V, "line": 0, "wind": 0.2 * PARTS[0], "dear": PARTS[2], "cheap": -0.5 * PARTS[2], "buy": 0.5 * PARTS[3]}
assert list(lab) == list(RUNS)
signed = lambda v: "0" if abs(v) < 0.005 else ("−" if v < 0 else "+") + f"{abs(v):.2f}"
rows = re.findall(r"<tr><td>[^<]*</td><td>([^<]*)</td><td>([^<]*)</td></tr>", P.raw)
assert len(rows) == 8
for (key, run), row in zip(RUNS.items(), rows):
    change = run[0] - V
    near(lab[key]["change"], change, 2.5e-3)
    near(lab[key]["guess"], printed[key], 1e-9)
    for a, b in zip(lab[key]["run"], run[1]):
        near(a, b, 0.06)
    assert row == (signed(printed[key]), signed(change)), (key, row, printed[key], change)
    # the two rows of the page's rule: a limit or a need never below its estimate, a price never above
    assert change >= exact[key] - 1e-4 if lab[key]["kind"] == "limit" else change <= exact[key] + 1e-4, key

# the reasons that the lab gives
why = {k: c["why"].replace("\u00a0", " ") for k, c in lab.items()}
assert f"${RUNS['share95'][3] * USE / 1e8:.2f} million" in why["share95"] and f"${RUNS['share85'][3] * USE / 1e8:.2f} million" in why["share85"]
near(RUNS["use"][3], LIMIT, 0.05)                        # a larger town has the same prices
near(town(line=60)[0], V, 1e-4)                          # a line of 60 MW is enough, a smaller one is not
assert town(line=58)[0] > V + 1e-3 and "60 MW" in why["line"]
near(town(battery=4)[0], RUNS["dear"][0], 1e-4)          # without a battery its price does not matter
near(RUNS["dear"][1][2], 0, 1e-2)
assert RUNS["dear"][1][0] > PLAN[0] and RUNS["wind"][1][0] < PLAN[0] and RUNS["wind"][1][1] > PLAN[1] and RUNS["wind"][1][2] > PLAN[2]
assert 3.9 < RUNS["cheap"][1][2] / PLAN[2] < 4.3 and RUNS["cheap"][1][0] < PLAN[0]

# the vote and the question about a rough size
P.says(f"by 5%, or \\${0.05 * V:.1f} million", f"\\${5 * round(POINT, 2):.1f} million, because each of the five points costs \\${POINT:.2f} million", f"The model gives \\${RUNS['share95'][0] - V:.1f} million",
       f"At most \\${PARTS[2]:.1f} million", f"when the model says \\${RUNS['dear'][0] - V:.1f} million")

# ---------------------------------------------------------------- with on-off decisions only the row of the prices holds: all plans of small programs, one by one
rng, below = np.random.default_rng(28), 0
for _ in range(300):
    size, fixed, unit = rng.integers(2, 9, 3), rng.integers(1, 12, 3), rng.integers(1, 9, 3)      # three units: capacity, cost of a start, cost per MWh

    def best(need, unit):
        """least cost, plan and price of the need with the units of the best plan"""
        found = (np.inf, None, None)
        for on in itertools.product((0, 1), repeat=3):
            if np.dot(on, size) < need:
                continue
            left, out, price = need, np.zeros(3), 0.0
            for k in np.argsort(unit):
                out[k] = min(left, size[k] * on[k])
                left -= out[k]
                price = unit[k] if out[k] > 0 else price
            cost = np.dot(on, fixed) + out @ unit
            found = min(found, (cost, tuple(out), price), key=lambda f: f[0])
        return found

    need = rng.integers(1, size.sum())
    v, out, price = best(need, unit)
    new = unit + rng.integers(-1, 4, 3)
    near(max(best(need, new)[0] - (v + np.dot(new - unit, out)), 0), 0, 1e-9)                      # a changed cost: never above the estimate
    below += best(need - 1, unit)[0] < v - price - 1e-9                                            # a smaller need: sometimes below it
assert below > 10

# ---------------------------------------------------------------- minutes, routes and rubric
parts = [int(m) for m in re.findall(r'::: \{\.cx-seg data-min="(\d+)"', P.raw)]
clocks = [[int(n) for n in re.findall(r"\d+", c)] for c in re.findall(r'data-clock="([^"]*)"', P.raw)]
assert parts == [6, 28, 31, 10] and sum(parts) == 75 and [sum(c) for c in clocks] == parts[1:]
ends = [0, 6, 34, 37, 65, 75]
P.says(*(f"| {a}&nbsp;to&nbsp;{b} |" for a, b in zip(ends, ends[1:])))
assert ends[2] - ends[1] == ends[4] - ends[3] == 4 * 7 == 4 * (3 * 2 + 1)      # four visits; four posters with three questions of two minutes and one minute to move
near(sum(int(m) for m in re.findall(r"\| (\d)&nbsp;min \|", P.raw)), 7, 0)
route = lambda k: [(k + step) % 4 + 1 for step in range(4)]                     # the visiting team that starts at poster k + 1
assert all(sorted(route(k)) == [1, 2, 3, 4] for k in range(4)) and all(len({route(k)[step] for k in range(4)}) == 4 for step in range(4))
P.says("Team 5 starts at poster 1, team 6 at poster 2, team 7 at poster 3 and team 8 at poster 4", "Team 1 starts at poster 5, team 2 at poster 6, team 3 at poster 7 and team 4 at poster 8")
fair = re.search(r"### Poster fair \{#fair\}(.*?)\n### ", PROJECT.raw, re.S).group(1)
rubric = lambda text: [(r[0], r[-1]) for r in ([c.strip() for c in line.strip("| \n").split("|")] for line in text.split("\n") if re.match(r"\| .*\| \d+ \|$", line))]
card = re.search(r"\*\*The card of the visiting team\*\*(.*?)\n:::", P.raw, re.S).group(1).replace("&nbsp;", " ")
assert [n for _, n in rubric(card)] == [n for _, n in rubric(fair)] == ["3", "2", "5"] and [a for a, _ in rubric(card)][:2] == [a for a, _ in rubric(fair)][:2] == ["Main figure", "Model"]
for phrase in ("the title states the finding; the axes have units", "the figure is right, but the finding is missing", "parts are missing"):
    P.says(phrase)
    PROJECT.says(phrase)
PROJECT.says("In [session 28](28-project-fair.html) each of you answers one question alone", "`poster.pdf`", "every audit finding is answered")
P.done()
