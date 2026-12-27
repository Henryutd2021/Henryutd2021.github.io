"""Numbers of session 17: each is computed here from the statement of the problem and by a second method where there is one, then looked for on the page.
With --all the script repeats the Meridia round for all 24 numbers of the class and the trials with tripled sizes (about five minutes); without it, for two numbers."""
import contextlib
import io
import re
import sys
from fractions import Fraction as Fr

import numpy as np
from meridia import lp, mini, whole
from page_numbers import Page, near
from scipy.stats import binom, norm, t

P = Page("large-scale-optimization/17-sampling")
usd = lambda v, d=0: f"${v:,.{d}f}"

# ---------------------------------------------------------------- the example: capacity F, shortfall V, demand uniform on [80, 120]
grid = 80 + 40 * (np.arange(400_000) + 0.5) / 400_000


def truth(x, F=20, V=50):
    """expected cost by integration over the demand"""
    return F * x + V * np.maximum(grid - x, 0).mean()


def linear(sample, F=20, V=50):
    """the sampled problem as a linear program: the plan, then a shortfall for every demand; the least and the largest optimal plan"""
    N = len(sample)
    A = np.hstack([np.ones((N, 1)), np.eye(N)])
    s = lp(np.r_[F, np.full(N, V / N)], A, sample)
    B = np.vstack([A, -np.r_[F, np.full(N, V / N)]])
    ends = [lp(np.r_[sign, np.zeros(N)], B, np.r_[sample, -s.cost - 1e-7]).x[0] for sign in (1, -1)]
    return s.cost, ends


six = np.array([84, 92, 100, 106, 112, 118.0])
value, ends = linear(six)
near(value, 2270, 1e-6), near(ends[0], 106, 1e-4), near(ends[1], 106, 1e-4)
xs = np.arange(80, 120.01, 0.05)
best = min(xs, key=truth)
near(best, 104, 0.051), near(truth(104), 2240, 1e-3), near(truth(106), 2242.5, 1e-3)
for x in (80, 91.3, 104, 117, 120):
    near(truth(x), 2240 + 0.625 * (x - 104) ** 2, 1e-3)
assert (six > 100).mean() == 0.5 and round((six > 106).mean(), 2) == 0.33
P.says("20/50 = 0.4", "v_6 = 20 \\cdot 106 + 50 \\cdot (6 + 12)/6 = 2{,}270", "16^2/80 = 3.2", "v^\\star = 2{,}080 + 160 = 2{,}240", "14^2/80 = 2.45", "f(106) = 2{,}120 + 122.5 = 2{,}242.5")
near(np.maximum(grid - 104, 0).mean(), 3.2, 1e-4), near(np.maximum(grid - 106, 0).mean(), 2.45, 1e-4)


# ---------------------------------------------------------------- expectations over all samples, exactly: moments of ordered uniform demands
def exact(N, F=20, V=50):
    k = -((-N * (V - F)) // V)                                        # the first rank with a share of at most F / V above it
    m = lambda j: 80 + Fr(40 * j, N + 1)
    var = 1600 * Fr(k * (N + 1 - k), (N + 1) ** 2 * (N + 2))
    value = F * m(k) + Fr(V, N) * sum(m(j) - m(k) for j in range(k + 1, N + 1))
    opt = 120 - Fr(40 * F, V)
    cost = lambda x: F * x + Fr(V, 80) * (120 - x) ** 2
    return m(k), value, cost(opt) + Fr(V, 80) * (var + (m(k) - opt) ** 2), var, cost(opt)


plan, v6, c6, var6, opt = exact(6)
assert (v6, opt) == (2200, 2240)
P.says(f"80 + 160/7 = {float(plan):.2f}$ MW", f"2{{,}}057.14 + 142.86 = 2{{,}}200$ dollars", "2{,}240 - 2{,}200 = 40", f"has a variance of {float(var6):.2f}", f"0.625\\,({float(var6):.2f} + {float(104 - plan):.2f}^2) = {float(c6):,.2f}")
near(20 * float(plan), 2057.14, 0.005), near(50 / 6 * (40 / 7 + 80 / 7), 142.86, 0.005)
for N in (6, 12, 24, 48):
    P.says(f"| {N} | {usd(float(exact(N)[1]), 2)} | {usd(float(exact(N)[2]), 2)} |")
    assert abs(float(2240 - exact(N)[1]) * N / 240 - 1) < 0.05          # the bias is about 240 / N
flat = lambda N: 3000 - sum(binom.pmf(k, N, 0.5) * min(3000, 2000 + 2000 * k / N) for k in range(N + 1))   # capacity at $25, demand 80 or 120 MW:
near(20 * flat(400) / (10 * flat(100)), 1, 0.01)                        # every plan between them is best, and the bias falls like 1 / sqrt(N)
for F, V in ((20, 50), (20, 500), (15, 50)):                            # theorem (a) and (b), exactly, for every size up to 80
    e = [exact(N, F, V) for N in range(1, 81)]
    assert all(a[1] <= b[1] for a, b in zip(e, e[1:])) and all(a[1] <= a[4] <= a[2] for a in e)
rng = np.random.default_rng(2024)
for N, F, V in ((6, 20, 50), (48, 20, 50), (6, 20, 500), (4, 15, 50)):  # the same by simulation
    s = np.sort(rng.uniform(80, 120, (200_000, N)), axis=1)
    x = s[:, [-((-N * (V - F)) // V) - 1]]
    v, c = F * x[:, 0] + V * np.maximum(s - x, 0).mean(axis=1), F * x[:, 0] + V * (120 - x[:, 0]) ** 2 / 80
    assert abs(v.mean() - exact(N, F, V)[1]) < 4 * v.std() / 447 and abs(c.mean() - exact(N, F, V)[2]) < 4 * c.std() / 447
    if (N, V) in ((6, 50), (48, 50)):
        near(v.std() * N ** 0.5 / 250, 1, 0.03)                         # Exercise 17.4: about 250 / sqrt(N)

# the figure with three demands
curve = lambda x, d: 20 * x + 50 * max(d - x, 0)
least = [min(curve(x, d) for x in xs) for d in (84, 100, 116)]
together = min(sum(curve(x, d) for d in (84, 100, 116)) / 3 for x in xs)
P.says(f"The plan fitted to one of them alone costs {usd(least[0])}, {usd(least[1])} or {usd(least[2])}, on average {usd(np.mean(least))}", f"Its lowest point is {usd(together)}", f">{usd(together)}</text>")

# ---------------------------------------------------------------- round 1 and round 2, from the cells of the page
cells = re.findall(r"^```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M)


def run(code, ns):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code, ns)
    return out.getvalue()


ns = {}
run(cells[0], ns), run(cells[1], ns)
draw, best_on, cost = ns["draw"], ns["best_on"], ns["cost"]
assert (draw(5) == np.sort(np.random.default_rng(5).uniform(80, 120, 6).round(1))).all()
people = []
for k in range(1, 25):
    v, ends = linear(draw(k))
    assert abs(best_on(draw(k))[1] - v) < 1e-6 and ends[0] - 1e-3 <= best_on(draw(k))[0] <= ends[1] + 1e-3
    people.append((best_on(draw(k))[0], v))
plans, values = map(np.array, zip(*people))
real = np.array([truth(x) for x in plans])
assert (values > 2240).sum() == 9 and (real > 2240 - 1e-3).all() and np.ptp(values) > 300
P.says("nine of the 24 values exceed the true optimum", f"and their mean is {usd(values.mean())}", f"and the mean is {usd(real.mean())}", f"from {values.min():,.0f} to {values.max():,.0f} dollars", f"misses the optimum by {usd(2240 - values.mean())}")
new = np.sort(np.random.default_rng(0).uniform(80, 120, 1000).round(1))
c = 20 * plans[0] + 50 * np.maximum(new - plans[0], 0)
noise_L, noise_U = t.ppf(0.975, 23) * values.std(ddof=1) / 24 ** 0.5, 1.96 * c.std(ddof=1) / 1000 ** 0.5
L, U = values.mean() - noise_L, c.mean() + noise_U
P.says(f"{usd(L)} is the lower bound L", f"{usd(U)} is the upper bound U for {plans[0]} MW", f"{usd(U - L)} at most is the gap", f"**Where the {usd(U - L)} comes from**", f"the plan of {plans[0]} MW costs {usd(real[0], 2)}")
parts = [real[0] - 2240, 40, noise_L, noise_U, (2200 - values.mean()) + (c.mean() - real[0])]
near(sum(parts), U - L, 1e-6)
for row, v in zip(("gap of the plan | a better plan", "bias of the lower bound | larger samples, $N$", "uncertainty of the mean value | more samples, $M$", "uncertainty of the mean cost | more new demands, $N'$", "luck in these samples, of either sign | more samples and more new demands, $M$ and $N'$"), parts):
    P.says(f"| {row} | {v:.0f} |")
assert sum(round(p) for p in parts) == round(U - L)
near(norm.ppf(0.975), 1.96, 1e-4)

# ---------------------------------------------------------------- Meridia: recorded for the numbers 1 to 24, recomputed for two of them or, with --all, for all
GAP = [2.9, 7.2, 4.3, 5.1, 5.4, 4.8, 4.5, 11.6, 4.2, 3.9, 4.7, 4.3, 5.0, 4.8, 4.0, 4.4, 4.3, 6.6, 5.0, 7.9, 4.3, 6.2, 3.5, 3.9]
THREE = [(2.9, 2.1, 2.7, 2.3), (7.2, 4.6, 6.2, 6.3), (4.3, 2.4, 3.0, 4.9), (5.1, 3.4, 4.2, 3.9), (5.4, 2.7, 3.8, 5.0), (4.8, 2.4, 3.5, 4.8), (4.5, 1.9, 3.4, 3.9),
         (11.6, 2.9, 11.3, 9.7), (4.2, 3.2, 3.1, 4.0), (3.9, 3.1, 3.2, 3.4), (4.7, 3.5, 4.4, 5.5), (4.3, 2.9, 4.1, 3.9)]   # as it is; N, M, N' tripled
P.says(f"between {min(GAP)}% and {max(GAP)}%, with a median of {np.median(GAP):.1f}%", "In trials with the first twelve numbers, tripling $N$ gave the lowest bound in almost every case")
assert sum(row[1] == min(row) for row in THREE) == 11 and GAP[0] == min(GAP) and [r[0] for r in THREE] == GAP[:12]
lower = lambda v: np.mean(v) - t.ppf(0.975, len(v) - 1) * np.std(v, ddof=1) / len(v) ** 0.5
upper = lambda c: np.mean(c) + 1.96 * np.std(c, ddof=1) / len(c) ** 0.5


def years(m, first, N):
    """the sampled problem for N years, written out here once more: the plan and its value"""
    part = m.blocks[first:first + N]
    keep, m.blocks = m.blocks, part
    c, A, h, top = whole(m)
    m.blocks = keep
    n = len(m.cx)
    c = np.r_[m.cx, np.concatenate([b.q / b.prob / N for b in part])]
    s = lp(c, A, h, top)
    return s.x[:n], s.cost


def price(m, x, blocks):
    return np.array([m.cx @ x + lp(b.q / b.prob, b.W, b.h - b.T @ x).cost for b in blocks])


def meridia(number, triple=False):
    k = 3 if triple else 1
    m, new = mini(regions=2, weeks=1, step=6, scenarios=240 * k, seed=number), mini(regions=2, weeks=1, step=6, scenarios=200 * k, seed=100 + number)
    found = [years(m, i, 12) for i in range(0, 240, 12)]
    yearly = price(m, found[0][0], new.blocks[:200])
    v = [a for _, a in found]
    gap = lambda L, U: 100 * (U - L) / U
    row = [gap(lower(v), upper(yearly))]
    if triple:
        big = [years(m, i, 36) for i in range(0, 720, 36)]
        row += [gap(lower([a for _, a in big]), upper(price(m, big[0][0], new.blocks[:200]))), gap(lower([a for _, a in [years(m, i, 12) for i in range(0, 720, 12)]]), upper(yearly)),
                gap(lower(v), upper(price(m, found[0][0], new.blocks)))]
    return m, new, found, yearly, row


m, fresh, found, yearly, row = meridia(1)
near(row[0], GAP[0], 0.051)
x = found[0][0]
missing = np.array([sum(lp(b.q / b.prob, b.W, b.h - b.T @ x).x[i] for i in range(len(b.q)) if "unserved" in m.col_names[i % len(m.col_names)]) for b in fresh.blocks])
inside = np.array([sum(lp(b.q / b.prob, b.W, b.h - b.T @ x).x[i] for i in range(len(b.q)) if "unserved" in m.col_names[i % len(m.col_names)]) for b in m.blocks[:12]])
lost, sd, mean = int((missing > 1e-6).sum()), yearly.std(ddof=1), yearly.mean()
assert lost == 8 and (inside < 1e-9).all()                              # eight of 200 new years, none of the twelve of the sample
P.says(f"{GAP[0]}% gap at most, L {lower([a for _, a in found]):,.0f}, U {upper(yearly):,.0f} M$", f"{np.mean([a for _, a in found]):,.0f} and {mean:,.0f} M$, the two means", f"{lost} of 200 new years with lost load")
eight = meridia(8)
near(eight[4][0], GAP[7], 0.051)
for k in ([] if "--all" not in sys.argv else [*range(2, 8), *range(9, 25)]):
    near(meridia(k)[4][0], GAP[k - 1], 0.051)
if "--all" in sys.argv:
    for k in range(1, 13):
        for a, b in zip(meridia(k, True)[4], THREE[k - 1]):
            near(a, b, 0.051)

# ---------------------------------------------------------------- the plan of number 1 in steps of one hour, in the first 60 new years
steps = {}
for step in (6, 1):
    inst = mini(regions=2, weeks=1, step=step, scenarios=60, seed=101)
    runs, lack = [lp(b.q / b.prob, b.W, b.h - b.T @ x) for b in inst.blocks], np.tile(["unserved" in s for s in inst.col_names], inst.periods)
    steps[step] = m.cx @ x + np.array([r.cost for r in runs]), sum(r.x @ lack > 1e-6 for r in runs)
assert np.allclose(steps[6][0], yearly[:60]) and (steps[1][0] > steps[6][0]).all()
P.says(f"costs {steps[1][0].mean() / steps[6][0].mean() - 1:.0%} more in the first 60 new years, and it loses load in {steps[1][1]} of them instead of {steps[6][1]}")

# ---------------------------------------------------------------- the plans of the numbers 1 and 8 in 200,000 new years, against plans fitted to all 240 years
half = mini(regions=2, weeks=1, step=6, scenarios=[(1, 40, 0.5, 1)])    # half of the wind, so that no share is cut off at 1
need, share = half.blocks[0].h.reshape(28, -1), half.blocks[0].T.toarray().reshape(28, -1, 7)
wind, sun = 2 * share[:, [3, 6], [1, 4]], share[:, [4, 7], [2, 5]]


def dispatch(x, draws):
    """cost of a plan in each year: in every period only the flow f from the first region to the second is free, so the least cost lies at a kink of a function of f"""
    a, g, w = draws.T[:, :, None]
    rest = [a * need[:, r] - np.minimum(1, w * wind[:, r]) * x[3 * r + 1] - sun[:, r] * x[3 * r + 2] for r in (0, 1)]
    run = lambda z, gas: g * np.clip(z, 0, gas) + 10_000 * np.maximum(z - gas, 0)
    cost = lambda f: run(rest[0] + f, x[0]) + run(rest[1] - f, x[3]) + 0.01 * np.abs(f)
    most, kinks = x[6] - need[0, 8], (0 * rest[0], -rest[0], x[0] - rest[0], rest[1], rest[1] - x[3])
    return m.cx @ x + 1e-3 * 52 * 6 * np.min([cost(np.clip(f, -most, most)) for f in kinks], axis=0).sum(axis=1)


assert np.allclose(dispatch(x, np.array(fresh.scenarios)[:, :3]), yearly, atol=1e-3)
many = np.split(np.random.default_rng(78).uniform([0.85, 25, 0.85], [1.25, 65, 1.15], (200_000, 3)), 8)
extra = [sum(dispatch(plan, d).sum() for d in many) / sum(dispatch(years(inst, 0, 240)[0], d).sum() for d in many) - 1 for inst, plan in ((m, x), (eight[0], eight[2][0][0]))]
assert 0 < extra[0] <= 0.001
P.says(f"In 200,000 new years the plan of number 8 costs {extra[1]:.1%} more than a plan fitted to all 240 years, so it lies at least that far above the best plan. The plan of number 1 costs at most 0.1% more")

# ---------------------------------------------------------------- rare events
p, q = Fr(lost, 200), Fr(24, 87600)                                     # 2.4 hours of 8,760
need = lambda k2, r: -((-k2) // (Fr(r) ** 2))                           # the smallest whole n >= kappa^2 / r^2
kappa2 = Fr(((16 ** 3 / 120 - 3.2 ** 2) * 2500) / 2240 ** 2).limit_denominator(10 ** 9)
c = 20 * 104 + 50 * np.maximum(grid - 104, 0)
near(c.std() / c.mean(), float(kappa2) ** 0.5, 1e-5)
for name, k2 in (("cost of the plan of 104 MW", kappa2), ("a year with lost load in Meridia, 8 in 200 with the plan of number 1", (1 - p) / p), ("an hour with lost load, 2.4 hours a year", (1 - q) / q)):
    k = float(k2) ** 0.5
    P.says(f"| {name} | {k:.3f} |" if k < 1 else f"| {name} | {k:.2f} |" if k < 10 else f"| {name} | {k:.1f} |", f"| {need(k2, '1/10'):,} | {need(k2, '1/100'):,} |")
P.says(f"give the mean cost with a relative standard error of {sd / mean / 200 ** 0.5:.2%}", f"with lost load with one of {float((1 - p) / p / 200) ** 0.5:.0%}", f"364,900 independent hours are {364900 / 8760:.1f} years")
flags = np.random.default_rng(8).random((200_000, 200)) < float(p)      # the formula of the proposition, by simulation
near(flags.mean(axis=1).std() / float(p), float((1 - p) / p / 200) ** 0.5, 2e-3)

# ---------------------------------------------------------------- larger samples from the same 240 years
means = [np.mean([years(m, i, N)[1] for i in range(0, 240, N)]) for N in (6, 12, 24, 48)]
bounds = [lower([years(m, i, N)[1] for i in range(0, 240, N)]) for N in (6, 12, 24, 48)]
assert means == sorted(means) and bounds[3] < bounds[2]
P.says(f"the quantile $t$ is {t.ppf(0.975, 4):.2f}")

# ---------------------------------------------------------------- closing and exercises
P.says("2{,}120 + 50 \\cdot (6 + 12)/6 = 2{,}270", "the optimal values average $2,200, which is below the true optimal cost of $2,240", "under the true distribution is $2,242.50", "(2,200 against 2,240 for six scenarios)")
four = np.array([83, 95, 109, 117.0])
v4, ends = linear(four, 15)
near(ends[0], 109, 1e-4), near(ends[1], 109, 1e-4)
near(min(truth(x, 15) for x in xs), 1710, 0.01), near(truth(108, 15), 1710, 1e-3)
e4 = exact(4, 15, 50)
P.answers("p-four", [v4, truth(109, 15), float(e4[1])])
P.says("x_4 = 109$ MW and $v_4 = 15 \\cdot 109 + 50 \\cdot 8/4 = 1{,}735", "15 \\cdot 108 + 50 \\cdot 12^2/80 = 1{,}710", "1{,}635 + 50 \\cdot 11^2/80 = 1{,}710.6", "15 \\cdot 104 + \\tfrac{50}{4} \\cdot 8 = 1{,}660", f"The bias is {float(e4[4] - e4[1]):.0f} dollars")
P.answers("p-report", [100 * sd / mean / 200 ** 0.5, 100 * float((1 - p) / p / 200) ** 0.5, need((1 - p) / p, "1/10")])
P.says(f"of the plan is {found[0][1]:,.0f} M$ a year", f"costs {mean:,.0f} M$ on average, with a standard deviation of {sd:,.0f} M$", f"0.78^{{12}} = {0.78 ** 12:.0%}".replace("%", r"\%"), f"= {sd / mean / 200 ** 0.5:.2%}".replace("%", r"\%"), "= 34.6\\%", "0.96/(0.04 \\cdot 0.1^2) = 2{,}400")
assert need(Fr(sd / mean) ** 2, "1/10") == 2 and found[0][1] * 1e-4 < 1

code = re.search(r"\{#p-common\}.*?```\{\.python\}\n(.*?)^```", P.raw, re.S | re.M).group(1)
printed = run(code, ns)
G = {N: [20 * 106 + 50 * np.maximum(draw(k, N) - 106, 0).mean() - linear(draw(k, N))[0] for k in range(1, 25)] for N in (6, 48)}
bound = {N: np.mean(g) + t.ppf(0.95, 23) * np.std(g, ddof=1) / 24 ** 0.5 for N, g in G.items()}
apart = {N: upper(20 * 106 + 50 * np.maximum(new - 106, 0)) - lower([linear(draw(k, N))[0] for k in range(1, 25)]) for N in (6, 48)}
assert min(map(min, G.values())) > -1e-6 and all(f"${bound[N]:.1f} against ${apart[N]:.1f}, size {N}" in printed for N in (6, 48))
P.answers("p-common", [bound[6], bound[48]])
P.says(f"The bound is {usd(bound[6], 1)} against {usd(apart[6], 1)}", f"The bound is {usd(bound[48], 1)} against {usd(apart[48], 1)}", f"The one-sided quantile is {t.ppf(0.95, 23):.3f}", "The true gap is $2.50")
both = lambda N: np.corrcoef([20 * 106 + 50 * np.maximum(draw(k, N) - 106, 0).mean() for k in range(1, 25)], [linear(draw(k, N))[0] for k in range(1, 25)])[0, 1]
assert 0.85 < both(6) < both(48) and np.std(G[6], ddof=1) < values.std(ddof=1) / 2

expect = {}
for M in (384, 96, 24, 12, 2):
    N, q = 2304 // M, round(t.ppf(0.975, M - 1), 2)
    expect[M] = 2240 - 240 / N - q * 250 / 2304 ** 0.5
    P.says(f"| {M} | {N:,} | {240 / N + 1e-9:.1f} | {q * 250 / 48:.1f} | {expect[M]:,.1f} |")
near(250 / 48, 5.21, 0.005)
P.says("The quantiles $t$ are " + ", ".join(f"{t.ppf(0.975, M - 1):.2f}" for M in (384, 96, 24, 12)) + f" and {t.ppf(0.975, 1):.2f}", f"for a bound that is {expect[12] - expect[24]:.1f} dollars better", "\\sqrt 2 = 1.41")
P.answers("p-budget", [expect[24], expect[2]])

# the proof of part (b), on random scenarios: the mean of the functions without one scenario is the function of all, and the values follow
for _ in range(200):
    D = rng.uniform(80, 120, 9)
    f = lambda x, d: 20 * x + 50 * np.maximum(d - x, 0).mean()
    leave = [np.delete(D, i) for i in range(9)]
    x = rng.uniform(80, 120)
    assert abs(f(x, D) - np.mean([f(x, d) for d in leave])) < 1e-9 and best_on(D)[1] >= np.mean([best_on(d)[1] for d in leave]) - 1e-9

# questions
P.says(f"it costs {float(c6) / 2240 - 1:.1%} more than the optimum on average", f"give plans that cost {float(exact(6, 20, 500)[2] / exact(6, 20, 500)[4]) - 1:.0%} too much")
assert (1 - 1.6 / 40) ** 6 > 0.5                                       # most samples of six hold no demand above the best plan of 118.4 MW
P.done()
