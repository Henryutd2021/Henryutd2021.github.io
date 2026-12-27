"""Numbers of session 26: each is computed here from the statement of the problem, then looked for on the page. The capacity example is solved as a linear
program and on a grid of plans, the island's year as a linear program and by merit order, and the order of the three values is tested on random programs."""
import cvxpy as cp
import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/26-two-stage")
FIX, BUY = 10.0, 30.0
usd = lambda v: f"\\${v:,.0f}"


def cost(x, d, buy=BUY):
    return FIX * x + buy * max(d - x, 0)


def mean(x, demand, chance, buy=BUY):
    return sum(p * cost(x, d, buy) for d, p in zip(demand, chance))


def program(demand, chance, buy=BUY, plan=None):
    """the extensive form; its value is compared with the best plan among all tenths of a megawatt and the demands"""
    x, s = cp.Variable(nonneg=True), cp.Variable(len(demand), nonneg=True)
    p = cp.Problem(cp.Minimize(FIX * x + buy * np.array(chance) @ s), [s >= np.array(demand) - x] + ([] if plan is None else [x == plan]))
    p.solve(solver=cp.HIGHS)
    grid = np.append(np.arange(0, 1301) / 10, demand) if plan is None else [plan]
    near(p.value, min(mean(g, demand, chance, buy) for g in grid), 1e-6)
    return p.value, float(x.value)


def three(demand, chance, buy=BUY):
    rp, best = program(demand, chance, buy)
    m = float(np.dot(demand, chance))
    ev, bar = program([m], [1.0], buy)
    near(bar, m, 1e-6)
    eev = mean(bar, demand, chance, buy)
    ws = sum(p * program([d], [1.0], buy)[0] for d, p in zip(demand, chance))
    return dict(rp=rp, best=best, ev=ev, bar=bar, eev=eev, ws=ws, vss=eev - rp, evpi=rp - ws)


# the vote, the recall, the example, the audit, the ledger
D, HALF = [60.0, 100.0], [0.5, 0.5]
v = three(D, HALF)
assert [round(v[k], 6) for k in ("rp", "best", "ev", "bar", "eev", "ws", "vss", "evpi")] == [1000, 100, 800, 80, 1100, 800, 100, 200]
P.says(f"With 80 MW the mild winter costs {usd(cost(80, 60))} and the cold one {usd(cost(80, 100))}, on average {usd(mean(80, D, HALF))}")
near(mean(80, D, HALF) - mean(81, D, HALF), 15 - 10)
P.says("saves \\$30 in the cold winter, or \\$15 on average", f"that plan costs {usd(cost(100, 60))} in either winter")
near(cost(100, 60), cost(100, 100))
short = [max(d - 80, 0) for d in D]
P.says(f"| mild | ½ | 60 | {short[0]:.0f} |", f"| cold | ½ | 100 | {short[1]:.0f} |", f"| expectation | | {np.dot(D, HALF):.0f} | {np.dot(short, HALF):.0f} |")
for x in (60, 80, 100):
    P.says(f"| {x} | {usd(cost(x, 60))} | {usd(cost(x, 100))} | {usd(mean(x, D, HALF))} |")
near(mean(50, D, HALF) - mean(51, D, HALF), 30 - 10)
near(mean(100, D, HALF) - mean(101, D, HALF), -10)
P.says("$\\mathrm{RP} = 1{,}000$", "$\\mathrm{EEV} = 1{,}100$", "$\\mathrm{WS} = 800$", "$1{,}100 - 1{,}000 = 100$", "$1{,}000 - 800 = 200$")
P.says(f"regret of {usd(cost(80, 60) - cost(60, 60))} in the mild winter and {usd(cost(80, 100) - cost(100, 100))} in the cold one")
P.says("instead of 100 and saves \\$400", "the forecast is worth \\$200", "shortfall of \\$1,200", "It costs \\$150")
near(cost(100, 60) - cost(60, 60), 400)
near(BUY * (100 - 60), 1200)
assert 100 < 150 < v["evpi"]
P.says("$x = 80$, which costs \\$800 at that demand", "it costs \\$800 and \\$1,400, on average \\$1,100", "the expected value of perfect information is \\$200",
       "makes the plan for the mean \\$200 cheaper than the stochastic plan", "In fact it is \\$100 more expensive", "The expected value of perfect information, 200", "already saves 100")

# Benders at 80 MW: cost and saving of each winter, weighted
q = [BUY * max(d - 80, 0) for d in D]
s = [BUY * (d > 80) for d in D]
P.says(f"they are \\${q[0]:.0f} with a saving of \\${s[0]:.0f}, and \\${q[1]:.0f} with a saving of \\${s[1]:.0f}: in expectation \\${np.dot(q, HALF):.0f} and \\${np.dot(s, HALF):.0f}")

# the table that stands in for the lab
for n in (3, 4, 6):
    w = three(D, [1 - n / 12, n / 12])
    best = "60 to 100 MW" if n == 4 else f"{w['best']:.0f} MW"
    P.says(f"<tr><td>{n}</td><td>{best}</td><td>${w['ws']:,.0f}</td><td>${w['rp']:,.0f}</td><td>${w['eev']:,.0f}</td><td>${abs(w['vss']):,.0f}</td><td>${w['evpi']:,.0f}</td></tr>")
near(mean(60, D, [2 / 3, 1 / 3]), mean(100, D, [2 / 3, 1 / 3]))
near(mean(77, D, [2 / 3, 1 / 3]), mean(100, D, [2 / 3, 1 / 3]))

# the critical ratio for random data: the best plan by the rule against a grid; the figure of the three graphs
rng = np.random.default_rng(26)
for _ in range(200):
    d1, d2 = np.sort(rng.uniform(0, 100, 2))
    f, p = rng.uniform(1, 20), rng.uniform(0.02, 0.98)
    big = f * rng.uniform(1.05, 6)
    grid = np.concatenate([[d1, d2], np.linspace(0, 130, 800)])
    c = f * grid + big * ((1 - p) * np.maximum(d1 - grid, 0) + p * np.maximum(d2 - grid, 0))
    near(grid[c.argmin()], d2 if p > f / big else d1)
    # several demands: the smallest one that is enough with chance 1 - F/V, the form of the rule in many books
    many, ch = np.sort(rng.uniform(0, 100, 5)), rng.dirichlet(np.ones(5))
    best_plan = many[np.argmin([f * x + big * ch @ np.maximum(many - x, 0) for x in many])]
    near(best_plan, many[np.searchsorted(np.cumsum(ch), 1 - f / big)])
P.says("Many books call $1 - F/V$ the critical ratio, here $2/3$")
near(1 - FIX / BUY, 2 / 3)
for p, cls, top in ((1 / 2, "s1", 4), (1 / 3, "s3", 3), (1 / 4, "s2", 3)):
    pts = [(x, mean(x, D, [1 - p, p])) for x in (40, 60, 100, 120)][:top]
    P.says(f'<path class="ln {cls}" d="M' + "L".join(f"{54 + (x - 40) * 4:.0f} {238 - (c - 800) * 0.27:.0f}" for x, c in pts) + '"/>')

# the order of the three values on random programs, for whole units as well, and with every solution of the mean-value problem
for _ in range(60):
    N = rng.integers(2, 5)
    pr = rng.dirichlet(np.ones(N))
    d = rng.integers(20, 120, (N, 3)).astype(float)                      # loads of three hours in N scenarios
    run, buy = rng.uniform(1, 20, N), rng.uniform(30, 90, N)
    grid = np.arange(0, 121, 10 if rng.random() < 0.5 else 1)            # plans in units of ten megawatts, or of one
    C = np.array([[15 * x + sum(run[w] * min(x, h) + buy[w] * max(h - x, 0) for h in d[w]) for x in grid] for w in range(N)])
    dm, rm, bm = pr @ d, pr @ run, pr @ buy
    cm = np.array([15 * x + sum(rm * min(x, h) + bm * max(h - x, 0) for h in dm) for x in grid])
    rp, ws = (pr @ C).min(), pr @ C.min(axis=1)
    for k in np.flatnonzero(cm < cm.min() + 1e-9):
        assert ws <= rp + 1e-9 <= (pr @ C)[k] + 2e-9

# exercise: three winters
w = three([60.0, 80.0, 100.0], [0.3, 0.3, 0.4])
P.answers("p-three", [w["rp"], w["eev"], w["vss"], w["evpi"]])
P.says(f"$0.3 \\cdot 60 + 0.3 \\cdot 80 + 0.4 \\cdot 100 = {w['bar']:.0f}$", f"$820 + 30 \\cdot 18 = {cost(82, 100):,.0f}$", f"0.6 \\cdot 820 + 0.4 \\cdot 1{{,}}360 = {w['eev']:,.0f}",
       f"0.4 \\cdot 1{{,}}000 = {w['ws']:.0f}$", "this chance is 0.7", "it is 0.4")
near(cost(82, 60), 820)
near(cost(82, 80), 820)

# exercise: the store
noon, evening = np.array([10.0, 60.0]), np.array([70.0, 40.0])


def store(p, noon, evening, size=None):
    E, y, z = cp.Variable(nonneg=True), cp.Variable(len(p), nonneg=True), cp.Variable(len(p), nonneg=True)
    c = 25 * E + np.array(p) @ (cp.multiply(noon, y) + cp.multiply(evening, z))
    pr = cp.Problem(cp.Minimize(c), [y <= E, y + z >= 10] + ([] if size is None else [E == size]))
    pr.solve(solver=cp.HIGHS)
    return pr.value, float(E.value)


by_hand = lambda E, p, noon, evening: 25 * E + sum(q * (10 * b - min(E, 10) * max(b - a, 0)) for q, a, b in zip(p, noon, evening))
rp, size = store(HALF, noon, evening)
near(rp, min(by_hand(E, HALF, noon, evening) for E in np.arange(0, 15.1, 0.1)), 1e-6)
_, none = store([1.0], np.array([noon.mean()]), np.array([evening.mean()]))
near(none, 0)
eev = store(HALF, noon, evening, none)[0]
P.answers("p-store", [size, rp, eev])
P.says(f"mean prices are \\${noon.mean():.0f} at noon and \\${evening.mean():.0f} in the evening", "$\\tfrac12 \\cdot 60 = 30$", "$\\mathrm{RP} = 250 + \\tfrac12 \\cdot 100 + \\tfrac12 \\cdot 400 = 500$",
       "$(60 - 20)/2 = 20$", "the mean of that is \\$30", f"$\\mathrm{{EEV}} = {eev:.0f}$")
near(np.maximum(evening - noon, 0).mean(), 30)


# exercise: one copy too many
def copies(delta=None):
    x, sh = cp.Variable(2, nonneg=True), cp.Variable(2, nonneg=True)
    tie = [] if delta is None else [x[1] <= x[0] + delta]
    pr = cp.Problem(cp.Minimize(np.array(HALF) @ (10 * x + 30 * sh)), [sh >= np.array(D) - x] + tie)
    pr.solve(solver=cp.HIGHS)
    return pr.value, x.value, (float(tie[0].dual_value) if tie else None)


near(copies()[0], v["ws"])
for delta in range(0, 41, 5):
    near(copies(delta)[0], 1000 - 5 * delta, 1e-6)
near(copies(60)[0], 800)
near(copies(20)[2], 5, 1e-6)
P.answers("p-copies", [copies(0)[0], copies(20)[2]])
P.says("reports an expected cost of \\$800", "$5 \\cdot 40 = 200$", "= 1{,}000 - 5\\delta$")

# the island: twelve blocks of the year 2025, three possible years
year = np.sort(load("island_2025")["load"])[::-1]
edges = [0, 24, 120, 360, 720, 1200, 2000, 3000, 4000, 5200, 6400, 7600, 8760]
hours = np.diff(edges)
block = np.array([year[a:b].mean() for a, b in zip(edges, edges[1:])])
fixed = np.array([339.0, 159.0, 99.0]) / 1000
YEARS = [(0.25, 0.9, 20.0), (0.5, 1.0, 40.0), (0.25, 1.1, 60.0)]


def merit(K, level, mid):
    """cost of a plan in one year by merit order, and the energy that is not served; Mid stays between Base and Peaker for 10 < mid < 100"""
    c, lost = float(fixed @ K), 0.0
    for b, h in zip(level * block, hours):
        left = b
        for k, r in zip(K, (10.0, mid, 100.0)):
            use = min(k, left)
            left -= use
            c += h * r * use / 1e6
        c += h * 10_000 * left / 1e6
        lost += h * left
    return c, lost


def expand(years, plan=None, narrow=None):
    """the extensive form; narrow: also check that no other plan is as good"""
    K, total, rules = cp.Variable(3, nonneg=True), 0, []
    for p, level, mid in years:
        G, sh = cp.Variable((3, 12), nonneg=True), cp.Variable(12, nonneg=True)
        rules += [cp.sum(G, axis=0) + sh >= level * block] + [G[i] <= K[i] for i in range(3)]
        total = total + p * (fixed @ K + hours @ (np.array([10, mid, 100]) @ G + 10_000 * sh) / 1e6)
    pr = cp.Problem(cp.Minimize(total), rules + ([] if plan is None else [K == plan]))
    pr.solve(solver=cp.HIGHS)
    value, best = pr.value, np.array(K.value)
    near(value, sum(p * merit(best, level, mid)[0] for p, level, mid in years), 1e-5)      # the second method
    if narrow:
        for i in range(3):
            for sense in (cp.Minimize, cp.Maximize):
                cp.Problem(sense(K[i]), rules + [total <= value + 1e-7]).solve(solver=cp.HIGHS)
                near(K.value[i], best[i], 0.01)
    return value, best


ev, mean_plan = expand([(1, 1.0, 40.0)], narrow=True)
rp, best = expand(YEARS, narrow=True)
eev, _ = expand(YEARS, plan=mean_plan)
least = [expand([(1, level, mid)])[0] for _, level, mid in YEARS]
ws = sum(y[0] * c for y, c in zip(YEARS, least))
assert ws <= rp <= eev
P.says(f"{mean_plan.round()} MW, mean year", f"{best.round()} MW, all years", f"VSS {eev - rp:.1f} M$ a year", f"EVPI {rp - ws:.1f} M$ a year",
       "{:.0f} MW of Base, {:.0f} MW of Mid and {:.0f} MW of Peaker".format(*mean_plan))
a = [merit(mean_plan, *y[1:]) for y in YEARS]
b = [merit(best, *y[1:]) for y in YEARS]
for name, (c1, _), (c2, _), c3, chance in zip(("low", "average", "high"), a, b, least, "¼½¼"):
    P.says(f"{c1:.1f} {c2:.1f} {c3:.1f} {name}", f"| {name} | {chance} | {c1:.1f} | {c2:.1f} |")
assert sum(c2 > c1 for (c1, _), (c2, _) in zip(a, b)) == 2                                   # dearer in two of the three years
near(mean_plan.sum(), block[0], 1e-3)
near(a[1][1], 0, 1e-3)
more, open_mw = best - mean_plan, 1.1 * block[0] - best.sum()
P.says(f"It has {mean_plan.sum():.0f} MW in total, exactly the highest block of the average year. The stochastic plan adds {more[2]:.0f} MW of Peaker, the plant that is cheapest to build, and replaces {more[0]:.0f} MW of Mid with Base",
       f"Its {best.sum():,.0f} MW is still {open_mw:.0f} MW less than the highest block of the high year")
near(more[0] + more[1], 0, 0.01)
assert more[0] > 20 and more[2] > 40
one = sum(y[0] * (merit(best + [0, 0, 1], *y[1:])[0] - merit(best, *y[1:])[0]) for y in YEARS) * 1e6            # one more megawatt of Peaker
near(one, 99_000 - 59_400, 1e-3)
P.says("Peaker costs \\$99,000 a year and saves \\$9,900 per megawatt-hour in 24 hours of one year in four, \\$59,400 on average")
near(a[1][0], least[1], 1e-5)
P.says(f"its regret in the other two years is {a[0][0] - least[0]:.0f} and {a[2][0] - least[2]:.0f} million dollars")
P.says(f"island the two values differ, {ev:.1f} and {ws:.1f} million dollars")

# which uncertainty matters
for name, years in (("cost of Mid", [(0.25, 1.0, 20.0), (0.5, 1.0, 40.0), (0.25, 1.0, 60.0)]), ("load", [(0.25, 0.9, 40.0), (0.5, 1.0, 40.0), (0.25, 1.1, 40.0)]), ("both", YEARS)):
    r, _ = expand(years, narrow=True)
    e, _ = expand(years, plan=mean_plan)
    u = sum(y[0] * expand([(1, *y[1:])])[0] for y in years)
    P.says(f"{abs(e - r):.1f} and {r - u:4.1f} {name}")
    if name.startswith("cost"):
        near(e, r, 1e-5)
        near(r, ev, 1e-5)
        P.answers("p-promise", [u])
        P.says(f"worth \\${r - u:.1f} million a year", f"({u:.1f} without rounding)")
        for K in ([571, 196, 220], [300, 400, 250], [100, 100, 700]):                         # the expected cost of any plan is its cost at the mean
            near(sum(y[0] * merit(np.array(K, float), *y[1:])[0] for y in years), merit(np.array(K, float), 1.0, 40.0)[0], 1e-9)

# exercise: judge a plan, with the numbers of its table
t = np.array([[300.2, 309.0], [323.9, 329.4], [438.5, 378.9]])
p = np.array([0.25, 0.5, 0.25])
near(eev - rp, 9.9, 0.05)
extra = (t[0, 1] - t[0, 0] + 2 * (t[1, 1] - t[1, 0])) / 3
saved = t[2, 0] - t[2, 1]
exact = (b[0][0] - a[0][0] + 2 * (b[1][0] - a[1][0])) / 3
tie = exact / (exact + a[2][0] - b[2][0])
near(tie, extra / (extra + saved), 0.002)
P.answers("p-verdict", [eev - rp, 100 * tie])
P.says(f"{p @ t[:, 0]:.1f} and {p @ t[:, 1]:.1f} million dollars", f"= {extra:.1f}$ million dollars more; in a high year it costs {saved:.1f} less", f"$q = 6.6/66.2 = {extra / (extra + saved):.2f}$",
       f"wasted \\${t[0, 1] - t[0, 0]:.1f} million")

# questions: a quarter for the cold winter
q4 = [0.75, 0.25]
P.says(f"the plan of 60 MW has the least expected cost, {usd(mean(60, D, q4))}, but it costs {usd(cost(60, 100))} in a cold winter",
       f"the stochastic plan of 100 MW costs {usd(mean(100, D, q4))}, while the plan for the assumed mean, 80 MW, costs only {usd(mean(80, D, q4))}")
near(program(D, q4)[1], 60)
P.done()
