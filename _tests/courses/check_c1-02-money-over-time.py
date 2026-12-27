"""Numbers of session 2: each is computed here from the statement of the problem. The formulas are compared with an account or a loan that is
followed year by year, the internal rates of return with the roots of a polynomial, and the code printed on the page is executed."""
import contextlib
import io
import re

import numpy as np
from course_tools import load
from page_numbers import Page, near

P = Page("energy-optimization/02-money-over-time")


def crf(r, n):
    return 1 / n if r == 0 else r / (1 - (1 + r) ** -n)


def npv(r, x):
    return sum(v / (1 + r) ** t for t, v in enumerate(x))


def account(start, r, payments):
    """what is left of an amount after the payments at the end of each year; also a loan: the debt after the payments"""
    out = [start]
    for p in payments:
        out.append(out[-1] * (1 + r) - p)
    return out


def rates(x):
    """all internal rates of return above -100%: the positive real roots of the polynomial in 1/(1 + r)"""
    z = np.roots(np.array(x, float)[::-1])
    z = z[np.abs(z.imag) < 1e-9].real
    return sorted(1 / v - 1 for v in z if v > 1e-12)


def fixed(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


# the capital recovery factor by the formula, by the sum of the discount factors and by a loan, over many rates and lives
for r in (0.001, 0.02, 0.04, 0.07, 0.09675, 0.15, 0.5, 3.0):
    for n in (1, 2, 7, 15, 20, 25, 30, 40, 60):
        a = crf(r, n)
        near(a * sum((1 + r) ** -t for t in range(1, n + 1)), 1, 1e-9)
        near(account(1, r, [a] * n)[-1] / (1 + r) ** n, 0, 1e-9)
        assert r <= a <= r + 1 / n + 1e-12          # the test of plausibility in Example 2.1

# the opening question
A = [0] + 20 * [100]
pv = [100 / 1.07 ** t for t in range(1, 21)]
P.says("\\$2,000 in all", f"$1.07^2 = {1.07 ** 2:.2f}$ after two and $1.07^{{10}} = {1.07 ** 10:.2f}$ after ten", f"amounts to \\${1100 / 20:.0f} for each of the 20")
P.says(f"the first ten together are worth \\${sum(pv[:10]):.0f}. The last ten add only \\${sum(pv[10:]):.0f}, for a total of \\${npv(0.07, A):,.0f}")
near(npv(0.07, A), 100 / crf(0.07, 20), 1e-9)
assert 1000 < npv(0.07, A) < 1100 and 2000 / 1.07 ** 20 < 550 and sum(pv[:10]) > 0.5 * 1000 and pv[9] < 55 < pv[0]
P.says(f"and \\${account(1100, 0.07, [100] * 20)[-1]:.0f} is left")
assert min(account(1100, 0.07, [100] * 20)) > 0

# the drawing of the 20 payments: 100 $ are 180 units high, the year t begins at 50 + 29 (t - 1)
for t in range(1, 21):
    P.says(f"M{50 + 29 * (t - 1)} 222V{fixed(222 - 1.8 * pv[t - 1])}h21V222Z", f"M{50 + 29 * (t - 1)} 222V42h21V222")
P.says("".join(f'<text class="tx ink" x="{fixed(60.5 + 29 * (t - 1))}" y="36" text-anchor="middle">{pv[t - 1]:.0f}</text>' for t in (1, 5, 10, 15, 20)))
P.says("{:.0f} dollars in year 1, {:.0f} in year 5, {:.0f} in year 10, {:.0f} in year 15 and {:.0f} in year 20".format(*(pv[t - 1] for t in (1, 5, 10, 15, 20))),
       f"the 20 filled parts add up to ${sum(pv):,.0f}")

# Example 2.1
q, f20 = 1.07 ** -20, crf(0.07, 20)
P.says(f"$1.07^{{-20}} = {q:.5f}$", f"$0.07/(1 - {q:.5f}) = 0.07/{1 - q:.5f} = {f20:.5f}$", f"$900 \\cdot {f20:.5f} = {900 * f20:.2f}$",
       f"${900 * f20:.2f} + 14 = {900 * f20 + 14:.2f}$, rounded to {900 * f20 + 14:.0f} dollars", f"$0.07 + 1/20 = {0.07 + 1 / 20:.2f}$")

# Round 1: the cost sheet, from the data of the course
d = load("cost_sheet")
sheet = {n: (c, y, o) for n, c, y, o in zip(d["plant"], d["capex"], d["life"], d["fom"])}
for n in ("Base", "Mid", "Wind", "Solar", "Battery"):
    c, y, o = sheet[n]
    P.says(f"| {n} | {c:,.0f} | {y:.0f} | {o:.0f} |")
total = {n: c * crf(0.07, y) + o for n, (c, y, o) in sheet.items()}
plain = {n: c / y + o for n, (c, y, o) in sheet.items()}
for n, v in zip(d["plant"], d["fixed"]):
    near(round(total[n]), v)                      # the fixed cost that the later sessions use
near(sheet["Peaker"][0], 900)
near(sheet["Peaker"][2], 14)
b, m = 4000 * crf(0.07, 40), 1700 * crf(0.07, 30)
P.answers("p-cost-sheet", [total["Base"], total["Mid"], b - 100])
P.says(f"$\\mathrm{{CRF}}(7\\%, 40) = {crf(0.07, 40):.5f}$ and $4{{,}}000 \\cdot {crf(0.07, 40):.5f} + 39 = {total['Base']:.0f}$",
       f"$\\mathrm{{CRF}}(7\\%, 30) = {crf(0.07, 30):.5f}$ and $1{{,}}700 \\cdot {crf(0.07, 30):.5f} + 22 = {total['Mid']:.0f}$",
       f"$4{{,}}000/40 + 39 = {plain['Base']:.0f}$ and $1{{,}}700/30 + 22 = {plain['Mid']:.0f}$",
       f"Interest adds {total['Base'] - plain['Base']:.0f} to Base and {total['Mid'] - plain['Mid']:.0f} to Mid", f"the annualized investment of {b:.0f}",
       "The other rows give {:.0f} for wind, {:.0f} for solar and {:.0f} for the battery".format(*(total[n] for n in ("Wind", "Solar", "Battery"))))
near((b - 100) / b, 2 / 3, 0.001)
P.says(f"| {4000 / 40 + 39:.0f} | the investment was divided by the life | the interest in every year |", f"| {4000 * f20 + 39:.0f} | a peaker's life of 20 years was used |",
       f"| {(4000 + 39) * crf(0.07, 40):.0f} | the fixed O&M was also multiplied by the factor |", f"| {4000 * 0.08 + 39:.0f} | the factor was rounded to 0.08 | four digits are needed: {crf(0.07, 40):.4f} |",
       "must lie above the cost without interest")
assert plain["Base"] < total["Base"] and plain["Mid"] < total["Mid"]
near(round(4000 * 0.0750 + 39), 339)
P.says(f"only a fifth lower, {crf(0.07, 40):.4f} against {f20:.4f}")
near(1 - crf(0.07, 40) / f20, 0.2, 0.01)
assert crf(0.07, 1000) >= 0.07

# Example 2.2 and its drawing
pump = [-1000] + 20 * [110]
v7, v9, v10, zero = npv(0.07, pump), npv(0.09, pump), npv(0.10, pump), rates(pump)
assert len(zero) == 1
near(npv(zero[0], pump), 0, 1e-6)
P.says(f"$110/{f20:.5f} = {110 / f20:,.0f}$ dollars today", f"$1{{,}}165 - 1{{,}}000 = {v7:.0f}$ dollars", f"At 9% the factor is {crf(0.09, 20):.5f}, and the net present value is $110/{crf(0.09, 20):.5f} - 1{{,}}000 = {v9:.1f}$ dollars",
       f"At 10% it is ${v10:.1f}$ dollars", f"$9 + 4.1/(4.1 + 63.5) = {9 + 4.1 / (4.1 + 63.5):.2f}$ percent", f"below {100 * zero[0]:.2f}%")
near(110 / crf(0.09, 20) - 1000, v9, 1e-9)
for r in np.linspace(-0.5, 1, 151):
    assert (npv(r, pump) > 0) == (r < zero[0])
x, y = lambda r: 66 + 556 * r / 0.15, lambda v: 14 + (1200 - v) / 1600 * 236
P.says("M" + "L".join(f"{fixed(x(k * 0.00375))} {fixed(y(npv(k * 0.00375, pump)))}" for k in range(41)))
P.says(f'cx="{fixed(x(0.07))}" cy="{fixed(y(v7))}"', f'cx="{fixed(x(zero[0]))}" cy="{fixed(y(0))}"', f"{v7:.0f} at 7%</text>", f">{100 * zero[0]:.2f}%, the internal rate of return<", "1,200, the plain sum",
       "crosses zero at 9.06 percent and reaches minus 311 dollars at 15 percent")
near(sum(pump), 1200)
assert -312 < npv(0.15, pump) < -311
for v, text in ((1200, "1,200"), (800, "800"), (400, "400"), (0, "0"), (-400, "\u2212400")):
    P.says(f'y="{fixed(y(v) + 5)}" text-anchor="end">{text}<')
for r in (0, 0.03, 0.06, 0.09, 0.12, 0.15):
    P.says(f'x="{fixed(x(r))}" y="270" text-anchor="middle">{100 * r:.0f}%<')

# Definition 2.3: one change of sign gives one rate; several changes can give two rates or none
rng = np.random.default_rng(2)
for _ in range(400):
    n, s = int(rng.integers(1, 9)), 0
    s = int(rng.integers(0, n))
    c = np.concatenate([-rng.integers(0, 50, s + 1), rng.integers(0, 50, n - s)]).astype(float)
    if not (c < 0).any() or not (c > 0).any():
        continue
    z = rates(c)
    assert len(z) == 1 and (abs(c.sum()) < 1e-9 or (z[0] > 0) == (c.sum() > 0)), (c, z)
    for r in (-0.6, -0.2, 0.01, 0.3, 2.0, 9.0):
        assert abs(r - z[0]) < 1e-6 or (npv(r, c) > 0) == (r < z[0])
assert rates([1, -2, 1.5]) == [] and len(rates([-3, 10, 10, -10, -10])) == 2

# real and nominal
P.says("If wheat loses 4% of its gold price over the year, 8% interest in gold equals 12.5% in wheat")
near(1.08 / 0.96 - 1, 0.125)
nom = 1.04 * 1.025 - 1
buys = 100 / 1.025 ** 20
P.says(f"$1.04 \\cdot 1.025 - 1 = {nom:.3f}$", f"$100/1.066^{{20}} = {100 / 1.066 ** 20:.2f}$ dollars", f"$100/1.025^{{20}} = {buys:.2f}$ dollars today", f"${buys:.2f}/1.04^{{20}} = {buys / 1.04 ** 20:.2f}$ dollars",
       f"The sum of the two rates, {4 + 2.5}%, comes close", f"$0.04 \\cdot 0.025 = {0.04 * 0.025:.3f}$")
near(nom, 0.066, 1e-12)
for r in (-0.3, 0.0, 0.04, 0.2):
    for g in (-0.1, 0.0, 0.025, 0.5):
        c = rng.integers(-50, 50, 12).astype(float)
        near(npv((1 + r) * (1 + g) - 1, c), npv(r, [v / (1 + g) ** t for t, v in enumerate(c)]), 1e-6 * max(1, abs(npv(r, c))))

# Round 2: the two memos
n7 = 1.07 * 1.025 - 1
buy, lease_memo, lease = 10000 * 900 / 1e6, 1.1 / crf(0.07, 15), 1.1 / crf(n7, 15)
P.says("$10{,}000 \\cdot 900$ dollars, \\$9.00 million today", f"$1.1/{crf(0.07, 15):.5f}$, \\${lease_memo:.2f} million today", f"Buying is \\${lease_memo - buy:.2f} million cheaper")
year, crew_memo, crew = 20000 * 35 / 1e6, 0.7 / crf(n7, 25), 0.7 / crf(0.07, 25)
P.says(f"$20{{,}}000 \\cdot 35$ dollars, \\${year:.2f} million a year", f"$1.07 \\cdot 1.025 - 1 = {100 * n7:.3f}\\%$", f"$0.70/{crf(n7, 25):.5f}$, \\${crew_memo:.2f} million today", f"The crew is \\${7.40 - crew_memo:.2f} million cheaper")
near(sheet["Battery"][0], 900)
near(sheet["Battery"][1], 15)
near(sheet["Wind"][1], 25)
near(sheet["Wind"][2], 35)
P.answers("p-memos", [lease, crew])
P.says(f"The nominal rate is {100 * n7:.3f}%, its factor for 15 years is {crf(n7, 15):.5f}, and the lease is worth $1.1/{crf(n7, 15):.5f} = {lease:.2f}$ million dollars. The memo's value is {100 * (lease_memo / lease - 1):.0f}% too high",
       f"The lease is \\${buy - lease:.2f} million cheaper", f"$0.70/{crf(0.07, 25):.5f} = {crew:.2f}$ million dollars. The memo's value is {100 * (1 - crew_memo / crew):.0f}% too low", f"The offer is \\${crew - 7.40:.2f} million cheaper")
assert lease < buy < lease_memo and crew_memo < 7.40 < crew         # both corrections change the advice
near(npv(n7, [0] + 15 * [1.1]), lease, 1e-9)
near(npv(n7, [0] + [0.7 * 1.025 ** t for t in range(1, 26)]), crew, 1e-9)      # the crew in dollars of each year, at the nominal rate

# the table behind the lab, the error analysis
right, mixed = 100 / crf(nom, 20), 100 / crf(0.04, 20)
hi, lo = round(100 * (mixed / right - 1)), round(100 * (1 - right / mixed))
for a, r, v, t, e in (("the same dollars every year", "nominal, 6.6%", right, right, "none"), ("the same dollars every year", "real, 4%", mixed, right, f"{hi}% too high"),
                      ("rising with prices", "real, 4%", mixed, mixed, "none"), ("rising with prices", "nominal, 6.6%", right, mixed, f"{lo}% too low")):
    P.says(f"<tr><td>{a}</td><td>{r}</td><td>${v:,.0f}</td><td>${t:,.0f}</td><td>{e}</td></tr>")
P.says(f"The same \\${mixed:,.0f} is right for one contract", f"the 20 payments are worth \\${mixed:,.0f} today", f"$1.04 \\cdot 1.025 - 1 = 6.6\\%$, and the contract is worth \\${right:,.0f}. The answer is {hi}% too high",
       f"$0.07/(1 - 1.07^{{-20}}) = {f20:.5f}$ per year", f"$900 \\cdot {f20:.5f} + 14 = {900 * f20 + 14:.2f}$ dollars")

# Round 3: the rate of 4%
low = {n: c * crf(0.04, y) + o for n, (c, y, o) in sheet.items()}
drop = {n: 1 - low[n] / total[n] for n in sheet}
assert max(drop, key=drop.get) == "Base" and sorted(drop.values())[-2] < drop["Base"] - 0.02
P.says(f"Base falls from {total['Base']:.0f} to {low['Base']:.0f}, by {100 * drop['Base']:.0f}%", "at 7% two thirds of its annualized investment is interest")

# the code on the page, executed: the printed results are those of the page, and the functions agree with the ones above
code = re.findall(r"```\{\.python\}\n(.*?)```", P.raw, re.S)
assert len(code) == 4
space, printed = {}, []
for block in code:
    with contextlib.redirect_stdout(io.StringIO()) as out:
        exec(block, space)
    printed.append(out.getvalue())
for text in printed[:3]:
    for line in text.strip("\n").splitlines():
        if not line.startswith("[") and line.strip() and "chart" not in line:
            P.says(line)
near(space["crf"](0.07, 40), crf(0.07, 40), 1e-15)
near(space["crf"](0, 8), 1 / 8)
near(space["irr"](np.array(pump, float), 0, 1), zero[0], 1e-12)
P.says(f"internal rate: {100 * zero[0]:.2f}%", f"NPV at  7%:  {v7:.2f} $", f"NPV at 10%:  {v10:.2f} $")

# the lease as a loan: the lender's rate from the polynomial, and the debt that it brings to zero
loan = rates([-9.0] + 15 * [1.1])
assert len(loan) == 1
near(account(9.0, loan[0], [1.1] * 15)[-1], 0, 1e-7)
equal = (1 + loan[0]) / 1.07 - 1
near(1.1 / crf(1.07 * (1 + equal) - 1, 15), 9.0, 1e-9)
P.says(f"the lease is a loan at {100 * loan[0]:.2f}%", f"equal cost at {100 * equal:.1f}% inflation")
P.says("0.0944 at 7% over 20 years", f"At 7% over 20 years it is {f20:.4f}, almost twice the {1 / 20:.2f} that division by the life would give")

# Exercise 2.3
early = npv(0.07, 20 * [100])
P.answers("p-first-today", [early])
P.says(f"$1.07 \\cdot 1{{,}}059.40 = {early:,.2f}$ dollars", f"here {f20 / 1.07:.4f}")
near(early, 1.07 * npv(0.07, A), 1e-9)
near(100 / (f20 / 1.07), early, 1e-9)
assert early > 1100

# Exercise 2.4: the loan year by year against the formula
pay = 900 * f20
debt = account(900, 0.07, [pay] * 20)
for t, v in enumerate(debt):
    near(v, pay / 0.07 - (pay / 0.07 - 900) * 1.07 ** t, 1e-9)
first = next(t for t, v in enumerate(debt) if v <= 450)
P.answers("p-debt", [0.07 * 900, first])
P.says(f"$0.07 \\cdot 900 = {0.07 * 900:.0f}$ of the {pay:.2f} dollars. Only \\${pay - 63:.2f} lowers the debt", f"$A/r = {pay / 0.07:,.1f}$", f"$t \\ge \\ln 2.435/\\ln 1.07 = {np.log(2.435) / np.log(1.07):.1f}$", f"It takes {first} of the 20 payments")
near((1213.6 - 450) / (1213.6 - 900), 2.435, 0.0005)
near(debt[10] / 900, 2 / 3, 0.01)
near(debt[20], 0, 1e-9)

# Exercise 2.5: the page's own code, and the roots of the polynomial
change = np.array([-3.0, 20 - 10, 20 - 10, 0 - 10, 0 - 10])
z = rates(change)
assert len(z) == 2
P.answers("p-two-rates", [npv(0.07, change), 100 * z[0], 100 * z[1]])
got = [float(v) for v in re.findall(r"-?\d+\.\d+(?:e-?\d+)?", printed[3])]
near(got[-3], npv(0.07, change), 1e-9)
near(got[-2], z[0], 1e-9)
near(got[-1], z[1], 1e-9)
grid = np.linspace(0, 4, 40001)
value = sum(v / (1 + grid) ** t for t, v in enumerate(change))
P.says(f"The net present value is ${npv(0, change):.0f}$ at 0%, crosses zero at {100 * z[0]:.2f}%", f"its maximum of {value.max():.2f} near {100 * grid[value.argmax()]:.0f}%", f"below zero again at {100 * z[1]:.0f}%",
       f"at 20%, where it adds \\${npv(0.20, change):.2f} million")
assert npv(0.07, change) < 0 < npv(0.2, change) and npv(3.0, change) < 0
near(change[1:].sum(), 0)                                               # the pump brings up no more oil

# Exercise 2.6 (d): at low rates the net present value of this pump rises
assert npv(0.01, change) > npv(0, change)

# the questions
P.says(f"$165.34/1.07 = {npv(0.07, [0] + pump):.2f}$", f"The NPV function of Excel")
near(v7, 165.34, 0.005)
near(v7 / 1.07, npv(0.07, [0] + pump), 1e-9)
small, large = [-1000, 1300], [-10000, 11500]
P.says(f"for \\$1,300 after a year earns {100 * rates(small)[0]:.0f}%", f"for \\$11,500 earns {100 * rates(large)[0]:.0f}%", f"At 7% the first is worth \\${npv(0.07, small):.0f} and the second \\${npv(0.07, large):.0f}")
near(npv(0.07, [0] + 40 * [99]) - npv(0.07, [0] + 20 * [99]), npv(0.07, [0] + 20 * [99]) / 1.07 ** 20, 1e-9)      # two Peakers in a row cost the same per year as one
P.says("keeps paying 99 thousand dollars per megawatt per year", "The 40 years of one Base plant then span two peakers in a row", "My spreadsheet gives \\$154.52 for the waterworks pump")

# the statements from which everything above was computed, and results that the page repeats
P.says("| A | \\$100 at the end of each year for 20 years, \\$2,000 in all |", "| B | \\$1,100 today |", "invested or borrowed at 7% a year", "Offer A pays \\$100 at the end of each year for 20 years, and offer B pays \\$1,100 today. Money earns 7% a year",
       f"The payment in year 10 is worth \\${pv[9]:.0f} today, and the one in year 20 only \\${pv[19]:.0f}", "divides \\$2,000 by $1.07^{20}$", "Deposit the \\$1,100 at 7% and withdraw \\$100")
P.says("A peaker costs \\$900 per kilowatt and lasts 20 years", "costs \\$14 per kilowatt per year. The discount rate is 7%", f"this is {total['Peaker']:.0f} thousand dollars a year", "at a discount rate of 7%", "If your number for Base is in this list")
P.says("An efficient pump costs \\$1,000 more than an ordinary one. It saves \\$110 worth of electricity a year for 20 years. The discount rate is 7%", "A contract pays \\$100 at the end of every year. The real rate is 4%, and inflation is 2.5%")
P.says("discounts at a real rate of 7% and expects inflation of 2.5% a year", "a 10 MW battery for 15 years. It can buy one for \\$900 per kilowatt, or lease one for \\$1.1 million", "A 20 MW wind farm needs maintenance for 25 years",
       "costs \\$35 per kilowatt per year in today's dollars", "a single payment of \\$7.40 million today", "the island keeps \\$9 million today and pays \\$1.1 million a year", "discount at 4% instead of 7%")
P.says("a plant at \\$900 per kilowatt over 20 years at 7%, with \\$14 per kilowatt", "a fixed \\$100 at the end of each year for 20 years, if the real rate is 4% and inflation is 2.5%",
       f"Base costs {total['Base']:.0f} thousand dollars per megawatt per year whether it runs or not, and Mid costs {total['Mid']:.0f}")
P.says("\\$100 today and \\$100 at the beginning of each of the next 19 years", "borrows the \\$900 for one kilowatt of a peaker at 7%. It repays the loan with 20 equal payments of \\$84.95",
       "will earn \\$10 million at the end of each of the next four years", "A larger pump costs \\$3 million today. It brings up the same oil in two years, for \\$20 million at the end of each",
       "The changes are $-3$ today, $+10$ in years 1 and 2, and $-10$ in years 3 and 4", f"\"The internal rate of return is {100 * z[1]:.0f}%\" is true")
P.done()
