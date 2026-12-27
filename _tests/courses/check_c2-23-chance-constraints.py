"""Numbers of session 23: each is computed here from the statement of the problem, then looked for on the page.
Risks come from quadrature or from the covariance matrix of all errors, the worst distribution from a linear program over the probabilities
of many values, and the dispatch from a linear program or from a search over the shares. The closed forms of the page are second methods."""
import io
import re
from contextlib import redirect_stdout
from datetime import date
from math import comb, exp, pi, sqrt

import numpy as np
from course_tools import load
from meridia import lp
from page_numbers import Page, near
from scipy.integrate import quad
from scipy.stats import norm

P = Page("large-scale-optimization/23-chance-constraints")
inf, S = np.inf, np.array([30., 40])
bell = lambda x: exp(-x * x / 2) / sqrt(2 * pi)
beyond = lambda z: quad(bell, z, 40, epsabs=1e-14)[0] if z >= 0 else 1 - quad(bell, -z, 40, epsabs=1e-14)[0]     # Pr of a standard normal number above z


def level(e):
    """the number that a standard normal one exceeds with probability e, by bisection on the integral"""
    a, b = -8., 8.
    for _ in range(60): m = (a + b) / 2; a, b = (m, b) if beyond(m) > e else (a, m)
    return (a + b) / 2


def cov(sd, rho): sd = np.array(sd, float); return np.outer(sd, sd) * (np.eye(len(sd)) + (1 - np.eye(len(sd))) * rho)
def spread(C, w=None): w = np.ones(len(C)) if w is None else np.array(w, float); return sqrt(w @ C @ w)


def worst(t, even=False):
    """largest probability of a value of at least t > 0, over all distributions on a grid of values with mean 0 and standard deviation 50;
    even: each value u has the same probability as -u, so half of the probability of the pair lies above"""
    v = np.linspace(-1000, 1000, 801); v = np.unique(np.r_[np.abs(v), t] if even else np.r_[v[np.abs(v) > 1e-9], t, 0, -2500 / t])
    rows = np.array([v ** 0, (v / 50) ** 2] if even else [v ** 0, (v / 50) ** 2, v / 50]); rhs = np.array([1., 1, 0][:len(rows)])
    return -lp(np.where(v >= t - 1e-9, -.5 if even else -1., 0), np.vstack([rows, -rows]), np.r_[rhs, -rhs] - 1e-10).cost


def safe(e, even=False):
    """smallest number of standard deviations that is safe at the level e for every (symmetric) distribution, by bisection"""
    a, b = 1e-3, 2000.
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if worst(m, even=even) > e else (a, m)
    return (a + b) / 100


# the vote: two standard deviations, 199 hours, and the reserve of the pair
eps = beyond(2); C = cov(S, 0); pair = spread(C)
near(eps, 0.02275, 1e-6); near(60 / 2, S[0]); near(80 / 2, S[1]); near(level(eps) * pair, 100, 1e-6)
P.says(f"more than 60 MW are missing in {eps:.3%} of the hours", f"A risk of {eps:.3%} means {8760 * eps:.0f} hours a year, or one hour in {1 / eps:.0f}", f"70 MW, because this is the average need", f"too small in only {beyond(140 / pair):.2%} of the hours, a ninth of the accepted risk")
near((60 + 80) / 2, 70); near(eps / beyond(140 / pair), 9, 0.2)
rng = np.random.default_rng(23); draw = rng.multivariate_normal([0, 0], C, 2_000_000); near((draw.sum(1) > 100).mean(), eps, 5e-4)

# a constraint that may fail: the two suppliers, and two rows that never fail together
out = [(a, b, (.15 if a else .85) * (.15 if b else .85)) for a in (0, 1) for b in (0, 1)]
full = lambda x: sum(p for a, b, p in out if not (a and x[0]) and not (b and x[1]))
P.says(f"| All from supplier 1 | {full((1, 0)):.0%} | yes |", f"| All from supplier 2 | {full((0, 1)):.0%} | yes |", f"| Half from each | {full((.5, .5)):.2%} | no |", f"one of them fails in {2 * eps:.2%} of the hours")
assert full((1, 0)) >= .8 > full((.5, .5))

# the theorem, on vectors drawn at random: the row holds with the probability that the formula promises
for k in range(4):
    A = rng.normal(size=(3, 3)); V, mean, x, e = A.T @ A, rng.normal(size=3), rng.normal(size=3), (.02, .1, .3, .7)[k]
    b = mean @ x + level(e) * np.linalg.norm(A @ x); near((rng.multivariate_normal(mean, V, 1_000_000) @ x <= b).mean(), 1 - e, 2e-3)
z = level(.7); assert z < 0 and all((beyond(1 / abs(x)) >= .3 - 1e-9) == (abs(x) >= 1 / abs(z) - 1e-9) for x in np.linspace(-5, -.05, 60))      # line 7: Pr[a x <= -1] >= 1 - 0.7

# Example 1 and the figure of the arrows: 1.1 units of the drawing for each megawatt
one, other = spread(cov(S, 1)), spread(cov(S, -.5)); P.says(f"For $\\rho = 1$ the standard deviation is {one:.0f} MW, and the pair needs the full {2 * one:.0f} MW", f"For $\\rho = -0.5$ it is {other:.2f} MW, and the pair needs {2 * other:.1f} MW")
near(spread(cov(S, .3)) ** 2, 2500 + 2400 * .3, 1e-9); P.says("$2{,}500 + 2\\rho \\cdot 30 \\cdot 40$, that is $2{,}500 + 2{,}400\\rho$", "has the norm 50, and the pair needs $2 \\cdot 50 = 100$ MW")
for r, x0, y0 in ((0, 52, 150), (1, 15, 104), (-.5, 62, 150)):
    x1 = x0 + 66; x2, y2 = x1 + 88 * r, y0 - 88 * sqrt(1 - r * r); near(np.hypot(x2 - x0, y2 - y0) / 1.1, 2 * spread(cov(S, r)), 1e-6)
    P.says(f'class="hd s1" d="M{x1} {y0}L', f'class="hd s3" d="M{x2:.4g} {round(y2, 1):g}L')

# the ellipse of radius 2, and the table without JavaScript
near(1 - exp(-2), quad(lambda u: u * exp(-u * u / 2), 0, 2)[0], 1e-9); P.says(f"contains only {1 - exp(-2):.1%} of all cases, and yet the row holds in {1 - eps:.1%}")
free = safe(eps); near(free, sqrt((1 - eps) / eps), 1e-4)
short = lambda v: f"{v:.1f}".removesuffix(".0")
for r in (1, .5, 0, -.5, -1):
    s = spread(cov(S, r)); P.says(f"<tr><td>{'−' if r < 0 else ''}{abs(r):g}</td><td>{f'{s:.2f}'.removesuffix('.00')} MW</td><td>{short(2 * s)} MW</td><td>{short(free * s)} MW</td></tr>")
thr = np.linspace(-1, 1, 200001); thr = thr[np.argmin(np.abs(np.sqrt(2500 + 2400 * thr) - 40))]; near(thr, -.375, 1e-5); P.says(f"if ${{2{{,}}500 + 2{{,}}400\\rho = 40^2}}$, at ${{\\rho = {thr:.3f}}}$")

# the worst distribution: linear program against Cantelli's inequality, the table of factors, the two values
for t in (50., 100, 217.9, 400): near(worst(t), 2500 / (2500 + t * t), 1e-6)
for e, name in ((.2, "20%"), (.05, "5%"), (eps, "2.275%")):
    g, k = level(e), safe(e); near(k, sqrt((1 - e) / e), 1e-4); digits = 3 if e == eps else 4
    P.says(f"| {name} | {f'{g:.4f}'.removesuffix('.0000')} | {short(50 * g)} | {f'{k:.{digits}f}'.removesuffix('.0000')} | {short(50 * k)} |")
near(.2 * 100 - .8 * 25, 0); near(.2 * 100 ** 2 + .8 * 25 ** 2, 2500); near(worst(100.), .2, 1e-6); P.says("just above 100 MW in almost 20% of the hours and of about −25 MW", "in almost one hour out of five")
P.says(f"uses {level(.025):.2f}, because an error can leave it at either end", f"a risk of 5% uses {level(.05):.3f}")

# samples: the smallest number for 99%, the average of the largest one, the formula of the scenario approach for one variable
N = next(n for n in range(1, 999) if (1 - eps) ** n < .01); near(N, 201); near(sum(comb(N, i) * eps ** i * (1 - eps) ** (N - i) for i in range(1)), (1 - eps) ** N, 1e-12)
top = 50 * quad(lambda x: x * N * norm.pdf(x) * norm.cdf(x) ** (N - 1), -6, 9, epsabs=1e-11)[0]; near(rng.normal(0, 50, (40000, N)).max(1).mean(), top, .5); P.says(f"{N} independent errors have been observed", f"this reserve is {top:.0f} MW on average")


def dispatch(m, share=None, fixed=0.):
    """cheapest schedule and shares when unit i keeps a margin of m times its share: a linear program in g1, g2, a1, a2"""
    A = [[1, 1, 0, 0], [-1, -1, 0, 0], [0, 0, 1, 1], [0, 0, -1, -1], [-1, 0, -m, 0], [0, -1, 0, -m], [1, 0, -m, 0], [0, 1, 0, -m]]; b = [250, -250, 1, -1, -200, -200, 0, 0]
    if share is not None: A += [[0, 0, 1, 0], [0, 0, -1, 0]]; b += [share, -share]
    return lp([20, 50, 0, 0], np.array(A, float), np.array(b, float))


# the vote on the shares and Example 2
best = dispatch(100); near(np.abs(best.x - [175, 75, .25, .75]).max(), 0, 1e-6); near(best.cost, 7250, 1e-6); none, both = dispatch(0), dispatch(140)
near(none.cost, 6500, 1e-6); near(none.x[0], 200, 1e-6); near(both.cost, 7850, 1e-6); near(both.x[0], 155, 1e-6); alone2, alone1, equal = (dispatch(100, a).cost for a in (0, 1, .5)); assert best.cost < min(alone1, alone2, equal) - 1
P.says(f"That dispatch costs \\${alone2:,.0f} for the hour, against \\${best.cost:,.0f} for the best one", f"it has to stay 100 MW below its limit, at a cost of \\${alone1:,.0f}", f"for \\${none.cost:,.0f} an hour", f"costs \\${best.cost - none.cost:,.0f} an hour",
       "$g_1 = 175$ MW. Unit 2 runs at 75 MW with $\\alpha_2 = 0.75$", f"$g_1 = {both.x[0]:.0f}$ MW, and the hour costs \\${both.cost:,.0f}. The wrong sum costs \\${both.cost - best.cost:,.0f} an hour", "$20 \\cdot 175 + 50 \\cdot 75 = 7{,}250$ dollars", "$g_1 \\le 250 - 100(1 - \\alpha_1)$, that is $g_1 \\le 150 + 100\\alpha_1$", "$12{,}500 - 30 g_1$")
step = dispatch(101); near(step.cost - best.cost, 15, 1e-6); near(best.x[0] - step.x[0], .5, 1e-6); near(best.cost - dispatch(98).cost, 30, 1e-6); P.says("moves half a megawatt from unit 1 to unit 2 and costs \\$15", "saves two megawatts of margin, or \\$30 an hour", "Both hold for margins from 50 to 150 MW. The first 50 MW cost nothing")
for m, c in ((40, 6500), (50, 6500), (51, 6515), (150, 8000)): near(dispatch(m).cost, c, 1e-6)

# the line: the change of the flow is a weighted sum of the two errors, then a search over the shares
flow = lambda a: 2 * spread(C, [a - 1, a]); shares = np.linspace(0, 1, 100001); room = np.array([flow(a) for a in shares]); a0 = shares[room.argmin()]; near(a0, .36, 1e-4); near(room.min(), 48, 1e-6)
d = rng.normal(0, S, (500, 2)); near(np.abs((.36 * d.sum(1) - d[:, 0]) - (.36 * d[:, 1] - .64 * d[:, 0])).max(), 0, 1e-9)
high = np.minimum.reduce([200 - room, 200 - 100 * shares, 150 + 100 * shares]); near(high.max(), 152, 1e-6); near(shares[high.argmax()], .36, 1e-4); cost = 12500 - 30 * high.max()
P.says(f"smallest at $\\alpha_1 = {a0:.2f}$, with {room.min():.0f} MW", f"$g = ({high.max():.0f}, {250 - high.max():.0f})$ MW for \\${cost:,.0f}")
spot = lambda a, g: f"{round(44 + 260 * a, 1):g} {round(20 + (200 - g) * 16 / 15, 1):g}"
trace = lambda *pts: "M" + "L".join(spot(a, g) for a, g in pts)
low = np.maximum(150 - 100 * shares, 100 * shares); top = np.minimum(200 - 100 * shares, 150 + 100 * shares)        # the limits of the two units
near(shares[(top - low).argmin()] % 1, 0, 1e-9); near(low.min(), 75, 1e-6); near(shares[low.argmin()], .75, 1e-9); first = 11 / 172
near(200 - flow(first), 150 - 100 * first, 1e-9); assert ((high >= low - 1e-9) == (shares >= first - 1e-9)).all() and 143.5 < 200 - flow(first) < 144.5
curve = [(first, 200 - flow(first))] + [(k / 25, 200 - flow(k / 25)) for k in range(2, 13)] + [(.5, 150)]
P.says(trace((0, 150), (.25, 175), (1, 100), (.75, 75)) + 'Z"/>', trace((0, 150), (.25, 175)) + '"/>', trace((.25, 175), (1, 100)) + '"/>', trace((1, 100), (.75, 75)) + '"/>', trace((.75, 75), (0, 150)) + '"/>',
       trace(*curve, (1, 100), (.75, 75)) + 'Z"/>', 'd="' + trace(*curve) + '"/>', trace((.5, 150), (1, 100), (.75, 75)) + '"/>', trace((.75, 75), curve[0]) + '"/>')
near(200 - flow(.5), 150, 1e-9); near(200 - flow(0), 140, 1e-9)

# the first two cells: costs from the linear program, rates from the integral, the factor for any distribution at 12.5%
line = lambda r, a, g: f"[{g[0]:.0f}.{' ' if a == .25 else ''} {g[1]:3.0f}.] MW, shares [{a:.2f} {1 - a:.2f}], line {r}"
P.says("$7,250: [175. 75.] MW, shares [0.25 0.75], line None", f"${cost:,.0f}: [152. 98.] MW, shares [0.36 0.64], line 200", f"${none.cost:,.0f} at z = 0", "$inf at z = 6.55", f"the units would have to hold {50 * free:.0f} MW", f"they have {400 - 250} MW of upward room")
assert 50 * 6.55 > 400 - 250
table = [[float(v.replace(",", "")) for v in re.findall(r"[\d,]*\.?\d+(?=%\s)|(?<=\$)[\d,]+", l)] for l in re.search(r"unit 1 high  unit 2 low.*?```", P.raw[P.raw.index("{.cx-out}\nunit 1 high"):], re.S).group(0).splitlines()[1:4]]
for row, k in zip(table, (2, level(.125), safe(.125))):
    r = dispatch(50 * k); up, down = beyond((200 - r.x[0]) / (50 * r.x[2])), beyond(r.x[1] / (50 * r.x[3])); near(up, beyond(k), 1e-6); near(down, beyond(k), 1e-6)
    near(row[0], 100 * up, .11); near(row[1], 100 * down, .11); near(row[2], 100 * (up + down), .15); near(row[3], r.cost, .51)
P.says(f'"Gaussian, 12.5%": {level(.125):.4f}', '"any distribution, 12.5%": 7**0.5', f"costs about \\${dispatch(50 * sqrt(7)).cost - dispatch(50 * level(.125)).cost:,.3g} more".replace("1.12e+03", "1,120"), "at least one of them fails in 4.6% of the cases"); near(safe(.125), sqrt(7), 1e-4); near(100 * 2 * eps, 4.6, .06)

# the weather: hour by hour from the data, June to December, without the two days that the cell names
day = lambda y, m, d: (date(y, m, d) - date(y, 1, 1)).days; out = {2024: set(), 2025: {day(2025, 9, 12), day(2025, 10, 13)}}; assert day(2025, 6, 1) == 151
P.says("# the record of the sun is faulty on 12 September and 13 October 2025", f"errors(2025, faulty={sorted(out[2025])})", "[*range(151), *faulty]")
def silent(year, first, last=365):
    """the days that a rule finds: no sun around noon, or six hours from 7 to 18 at one level below the cap, to a hundredth of the largest value of the year"""
    s = np.asarray(load(f"island_{year}")["solar"], float).reshape(365, 24); level = lambda r: max(((np.abs(r - v) <= .005 * s.max()) & (r < .99)).sum() for v in r)
    return {d for d in range(first, last) if s[d, 11:14].max() == 0 or level(s[d, 7:19]) >= 6}
def missing(year):
    w, s = (np.asarray(load(f"island_{year}")[k], float) for k in ("wind", "solar")); rows = []
    for t in range(24, len(w) - 1):
        days = {(t + k) // 24 for k in (0, 1, -24, -23)}
        if min(days) >= 151 and not days & out[year]: rows.append((4000 * (w[t] - w[t + 1]), 3000 * (s[t] + s[t + 1 - 24] - s[t - 24] - s[t + 1])))
    return np.array(rows)
for y in out: found = silent(y, 0, 151), silent(y, 151); assert len(found[0]) >= 6 and found[1] <= out[y], (y, found)      # many in the first months, none that is left in
s = np.asarray(load("island_2025")["solar"], float).reshape(365, 24); assert s[285].max() == 0 and s[254, 18] > 5 * np.delete(s[244:265, 18], 10).max()      # 13 October: nothing; 12 September: high at sunset
old, new = missing(2024), missing(2025); sd = old.std(0); total = spread(np.cov(old.T, bias=True)); hours = len(new)
P.says(f"{2 * total:.0f} MW for both, not {2 * sd.sum():.0f}: {2 * sd[0]:.0f} for the wind and {2 * sd[1]:.0f} for the sun", f"The two needs of {2 * sd[0]:.0f} and {2 * sd[1]:.0f} MW shrink to {2 * total:.0f} MW together")
near(2 * total, 2 * np.hypot(*sd), 5); count = {k: int((new.sum(1) > k * total).sum()) for k in (1.5, 2, 2.5, 3, 3.5)}
for k, n in count.items(): P.says(f"{n} hours beyond {k} standard deviations, {beyond(k) * hours:.0f} promised")
P.says(f"There were {count[2]} hours beyond two standard deviations, where {beyond(2) * hours:.0f} were promised, and {count[3]} beyond three, where {beyond(3) * hours:.0f} were promised", f"promised {beyond(3) * hours:.0f} hours beyond three standard deviations, and there were {count[3]}")

# the closing: the flawed answer, the table of the methods
P.says("$\\sqrt{30^2 + 40^2} = 50$ MW", f"the factor 2 becomes {free:.2f}", f"the dispatch costs \\${best.cost:,.0f} against \\${none.cost:,.0f} without the error", f"with 140 MW of margin the dispatch would cost \\${both.cost:,.0f}", f"at $\\varepsilon = 2.275\\%$, and {free:.2f} when only the mean")

# Exercise 1
three = lambda sd, r12=0: spread(cov(sd, 0) + r12 * sd[0] * sd[1] * np.array([[0, 1, 0], [1, 0, 0], [0, 0, 0]])); sd3 = np.array([20., 30, 60]); saved = [2 * (three(sd3) - three(sd3 - 10 * np.eye(3)[j])) for j in range(3)]
P.answers("p-three", [2 * three(sd3), 2 * three(sd3, .5), max(saved)]); assert int(np.argmax(saved)) == 2; slope = [2 * (three(sd3 + 1e-5 * np.eye(3)[j]) - three(sd3 - 1e-5 * np.eye(3)[j])) / 2e-5 for j in range(3)]
P.says("The separate needs of the farms are 40, 60 and 120 MW, which add up to 220", f"the standard deviation {three(sd3, .5):.2f} MW, and the reserve {2 * three(sd3, .5):.1f} MW", f"the reserve to {2 * three(sd3) - saved[0]:.1f} MW, which saves {saved[0]:.1f} MW. At farm 2 the sum falls to {three(sd3 - [0, 10, 0]) ** 2:,.0f}, which saves {saved[1]:.1f} MW, and at farm 3 to {three(sd3 - [0, 0, 10]) ** 2:,.0f}, which saves {saved[2]:.1f} MW", "{:.2f}, {:.2f} and {:.2f} MW of reserve per megawatt".format(*slope))

# Exercise 2: the flow for shares of 0.6 and 0.1 (units), 0.5 and 0.25 (farms); a missing megawatt at a farm takes its share away
m = lambda a: np.array([.6 * a + .1 * (1 - a) - .5, .6 * a + .1 * (1 - a) - .25]); hold = lambda a: 2 * spread(C, m(a)); v = np.array([hold(a) for a in shares]); a1 = shares[v.argmin()]
P.answers("p-line", [a1, v.min(), hold(.25)]); near(np.abs(m(.3) - [.5 * .3 - .4, .5 * .3 - .15]).max(), 0, 1e-12); near(30 * m(.48)[0], -4.8, 1e-9); near(40 * m(.48)[1], 3.6, 1e-9); near(30 * m(.25)[0], -8.25, 1e-9); near(40 * m(.25)[1], -1, 1e-9)
P.says("the derivative is $900 m_1 + 1{,}600 m_2$, which is $1{,}250\\alpha_1 - 600$", "There $30 m_1 = -4.8$ and $40 m_2 = 3.6$, the norm is 6, and the margin is 12 MW", "the two terms are −8.25 and −1, and the margin is 16.6 MW", "$\\alpha_{11} = 0.8$ and $\\alpha_{12} = 0.3$"); near((spread(C, m(.7)) ** 2 - spread(C, m(.5)) ** 2) / .2, 1250 * .6 - 600, 1e-6); near(.6 * .8 + .1 * .2 - .5, 0, 1e-12); near(.6 * .3 + .1 * .7 - .25, 0, 1e-12)

# Exercise 3: the covariance matrix of all eight errors, two farms in four hours; the total errors of two hours have the correlation 0.8
hour4 = cov([50.] * 4, .8); eight = np.kron(cov([1.] * 4, .8), np.diag(S ** 2)); near(spread(eight), spread(hour4), 1e-9); sd4 = spread(hour4)
P.answers("p-battery", [2 * sd4, 100 * beyond(280 / sd4)]); near(4 * 2500 + 12 * .8 * 2500, 13.6 * 2500); P.says(f"The standard deviation is {sd4:.1f} MWh, and the battery needs {2 * sd4:.1f} MWh", f"The 280 MWh are {280 / sd4:.2f} standard deviations, and $1 - \\Phi({280 / sd4:.2f}) = {100 * beyond(280 / sd4):.1f}\\%$", f"makes the battery {70 / 50:.1f} times the right size, the second makes it {2 / sqrt(13.6):.2f} times the right size"); near(100 * beyond(280 / sd4) / 2.275, 2.8, .05)

# Exercise 4: densities integrated here, then the code of the solution
s = 50 / sqrt(2); lap = lambda x: exp(-abs(x) / s) / 2 / s; w = 50 / sqrt(3); stu = lambda x: 2 / (pi * sqrt(3)) / (1 + (x / w) ** 2 / 3) ** 2 / w; gau = lambda x: bell(x / 50) / 50
over = lambda f, R: quad(f, R, 2000, epsabs=1e-13, limit=400)[0] + quad(f, 2000, inf)[0]
for f in (lap, stu, gau): near(2 * over(f, 0), 1, 1e-8)
near(2 * (quad(lambda x: x * x * stu(x), 0, 2000, limit=400)[0] + quad(lambda x: x * x * stu(x), 2000, inf)[0]), 2500, .1); near(2 * quad(lambda x: x * x * lap(x), 0, 2000, limit=400)[0], 2500, 1e-6)
def quantile(f, e):
    a, b = 0., 2000.
    for _ in range(60): c_ = (a + b) / 2; a, b = (c_, b) if over(f, c_) > e else (a, c_)
    return a / 50
R2, R3, F3 = ([100 * over(f, 100) for f in (gau, lap, stu)], [100 * over(f, 150) for f in (gau, lap, stu)], [quantile(f, beyond(3)) for f in (gau, lap, stu)]); u = 101; p = 2500 / (2500 + u * u); near(p * u - (1 - p) * 2500 / u, 0, 1e-9)
P.answers("p-shape", [R2[1], R3[1], F3[2]]); P.says(f"the risks are 2.28%, {R2[1]:.2f}% and {R2[2]:.2f}%. At $z = 3$ they are {R3[0]:.3f}%, {R3[1]:.2f}% and {R3[2]:.2f}%", f"The factors are {F3[0]:.0f}, {F3[1]:.2f} and {F3[2]:.2f}. The bound for every distribution would be {sqrt((1 - beyond(3)) / beyond(3)):.1f}", f"101 MW in {p:.1%} of the hours and −{2500 / u:.1f} MW in the others"); near(R2[0], 2.275, 1e-3); near(R3[1] / R3[0], 5.3, .1); near(R3[2] / R3[0], 5.1, .1)
out = io.StringIO()
with redirect_stdout(out): exec(re.search(r"#p-shape\b.*?```\s*\{\.python\}\n(.*?)\n```", P.raw, re.S).group(1), {})
got = [[float(v) for v in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", l)] for l in out.getvalue().strip().splitlines()]
for k in range(3): near(got[k][0], 50, 1e-6); near(100 * got[k][1], R2[k], 1e-3); near(100 * got[k][2], R3[k], 1e-3); near(got[k][3], F3[k], 1e-4)
near(got[3][0], 0, .2); near(got[3][1], 50, .1); near(got[3][2], p, .002)

# Exercise 5: the same linear program with symmetric probabilities
even = safe(eps, True); near(even, 1 / sqrt(2 * eps), 1e-4); P.answers("p-symmetric", [50 * even]); P.says(f"The reserves are 100, {50 * even:.1f} and {50 * free:.1f} MW", "symmetry saves at most 30%"); near(1 - 1 / sqrt(2), .293, 1e-3)
for e in (.3, .1, .01): near(safe(e, True), 1 / sqrt(2 * e), 1e-3); assert 1 / (2 * e) < (1 - e) / e

# the questions: the average of the bad hours, both limits together, a free reaction, how many errors to look at
mean = quad(lambda x: x * bell(x), 2, 40)[0] / eps; near(draw.sum(1)[draw.sum(1) > 100].mean(), 50 * mean, .5); P.says(f"these hours need {50 * mean:.1f} MW on average, {50 * mean - 100:.1f} more than the reserve", f"with the factor {mean:.2f} in place of 2")
z2 = level(eps / 2); P.says(f"the factor rises from 2 to {z2:.2f} and the cost from \\$7,250 to \\${dispatch(50 * z2).cost:,.0f} an hour")
total = 50 * rng.standard_normal(4_000_000); g2 = np.clip(50 + total, 0, 200); near((50 * g2 + 20 * (250 + total - g2)).mean(), 6625, 6); P.says("about \\$6,625 on average instead of \\$7,250")
size = lambda e: (1 - e) / e / .01; near(size(eps), 4300, 50); near(size(.001), 1e5, 200); P.says("takes about 4,300 independent errors, and a risk of 0.1% takes about 100,000")
P.done()
