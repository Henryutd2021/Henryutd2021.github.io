"""Numbers of session 24: each is computed here from the statement of the problem, then looked for on the page.
The relaxations are solved with a cone solver; the AC equations with complex voltages, root finding and a local solver."""
import contextlib
import io
import re

import cvxpy as cp
import numpy as np
from scipy.optimize import brentq, minimize
from page_numbers import Page, near

P = Page("large-scale-optimization/24-conic-relaxation")
R, X = 0.02, 0.04
TIGHT = dict(solver=cp.CLARABEL, tol_gap_abs=1e-9, tol_gap_rel=1e-9, tol_feas=1e-9)


# ---- one line: the relaxation, and the AC equations with complex numbers
def relaxed(goal, load=None, r=R, x=X, high=1.05, low=0.0, lmax=20.0, rating=None, free_q=False):
    """goal(g, l) is maximized; load = (p, q) fixes the far bus, otherwise it exports g and absorbs q"""
    p, q, l, v, g, a = (cp.Variable() for _ in range(6))
    net, react = (load if load else (-g, a))
    con = [p - r * l == net, q - x * l == react, v == 1 - 2 * (r * p + x * q) + (r**2 + x**2) * l,
           cp.SOC(l + 1, cp.hstack([2 * p, 2 * q, l - 1])), v <= high**2, v >= low**2, l <= lmax]
    if not load and not free_q:
        con.append(a == 0)
    if rating:
        con.append(cp.SOC(rating, cp.hstack([g, a])))
    if load:
        con.append(g == 0)
    prob = cp.Problem(cp.Maximize(goal(g, l)), con)
    prob.solve(**TIGHT)
    need = float(p.value**2 + q.value**2)
    return dict(value=prob.value, g=float(g.value), l=float(l.value), need=need, rest=float(l.value) - need, volt=float(v.value)**0.5,
                P=float(p.value), Q=float(q.value), q=0.0 if load else float(a.value))


def flow(s, r=R, x=X):
    """far-end voltage and squared current for the net load s (complex) at the far end, from V_j = 1 - z I and s = V_j conj(I)"""
    z, v = complex(r, x), 1 + 0j
    for _ in range(4000):
        v = 1 - z * np.conj(s / v)
    i = np.conj(s / v)
    near(abs(v * np.conj(i) - s), 0, 1e-9)
    return abs(v), abs(i)**2, 1 * np.conj(i)               # the last one: the power sent from the substation


# the first example: a load of 1.0 + j0.5
v, l, sent = flow(1.0 + 0.5j)
a, b, c = R * R + X * X, 2 * (R * 1.0 + X * 0.5) - 1, 1.0**2 + 0.5**2
roots = np.sort(np.roots([a, b, c]).real)
near(roots[0], l, 1e-8)
near(sent.real, 1 + R * l, 1e-9)
near(sent.imag, 0.5 + X * l, 1e-9)
P.says(rf"${a:.3f}\ell^2 - {-b:.2f}\ell + {c:.2f} = 0$", f"The roots are {roots[0]:.4f} and {roots[1]:.2f}")
second = (1 - 2 * (R * 1.0 + X * 0.5) - a * roots[1])
P.says(f"a voltage of {second**0.5:.2f} at the load")
s = relaxed(lambda g, l: -R * l, load=(1.0, 0.5))
near(s["l"], l, 1e-5)
near(s["rest"], 0, 1e-5)
linear = (1 - 2 * (R * 1.0 + X * 0.5))**0.5
assert linear > v + 1e-3
P.says(rf"$0.02 \cdot {l:.4f} = {R * l:.4f}$", rf"$v_j = 0.92 - 0.002\ell = {v * v:.4f}$ and $|V_j| = {v:.4f}$",
       rf"$|V_j| \approx {linear:.4f}$", f"A voltage of {v:.4f} is {100 * v:.2f}%")

# the second example: a plant at the far end, voltage at most 1.05, l at most 20
ac_max = brentq(lambda g: flow(-g + 0j)[0] - 1.05, 1.0, 4.0, xtol=1e-12)
ac_l = flow(-ac_max + 0j)[1]
e = relaxed(lambda g, l: g)
near(e["l"], 20, 1e-5)
P.says(rf"so $g \le {(1.05**2 - 1) / (2 * R):.4f} + {a / (2 * R):.2f}\ell$", rf"The smaller root is $\ell = {ac_l:.2f}$, and $g = {ac_max:.2f}$",
       f"+ 0.05 \\cdot 20 = {e['g']:.4f}$", f"$P = {e['P']:.4f}$ and $Q = {e['Q']:.1f}$, so $P^2 + Q^2 = {e['need']:.2f}$")
P.says(f"It reports losses of {R * e['l']:.2f}, where a line with this flow loses {R * e['need']:.2f}", f"seems to export {e['g'] - ac_max:.2f} more than it can")
P.says(f"at most g = {ac_max:.2f} with l = {ac_l:.2f}")
for word, value in (("AC optimum", ac_max), ("relaxed", e["g"])):        # the labels of the drawing stand on two lines
    assert re.search(rf">{word}</text><text[^>]*>{value:.2f}</text>", P.raw), word
g0 = (1.05**2 - 1) / (2 * R)                               # with the voltage at its limit: P = -(g0 + (0.05 - R) l), Q = X l
quad = [(0.05 - R)**2 + X * X, 2 * g0 * (0.05 - R) - 1, g0 * g0]
near(np.sort(np.roots(quad).real)[0], ac_l, 1e-6)
P.says(rf"${quad[0]:.4f}\ell^2 - {-quad[1]:.5f}\ell + {quad[2]:.4f} = 0$")
# the current that this flow really causes: the losses of a line that sends P + jQ from the substation
near(abs(complex(e["P"], e["Q"]))**2 * R, 0.2128, 1e-4)

# the table of the lab
for label, goal, high, word in (("largest export", lambda g, l: g, 1.05, "exports"),
                                ("largest export, charge 0.04 on ℓ", lambda g, l: g - 0.04 * l, 1.05, "exports"),
                                ("largest export, charge 0.06 on ℓ", lambda g, l: g - 0.06 * l, 1.05, "exports"),
                                ("largest export, no voltage limit", lambda g, l: g, 9.0, "exports"),
                                ("largest load, voltage at least 0.95", lambda g, l: -g, 1.05, "takes")):
    t = relaxed(goal, high=high, low=0.95 if word == "takes" else 0.0)
    exact = "yes" if t["rest"] < 1e-4 else "no"
    P.says(f"<td>{label}</td><td>{word} {abs(t['g']):.2f}</td><td>{t['l']:.2f}</td><td>{t['need']:.2f}</td><td>{exact}</td>")

# error analysis and ledger
P.says(f"The solver returns an export of {e['g']:.2f} with", f"$20 - {e['need']:.2f} = {e['rest']:.2f}$", f"satisfies the AC equations is {ac_max:.2f}",
       f"0 with the load, {e['rest']:.2f} with the export", f"{e['g']:.2f} against {ac_max:.2f}")

# exercise: a heavier load
v, l, _ = flow(1.4 + 0.5j)
lin = (1 - 2 * (R * 1.4 + X * 0.5))**0.5
P.answers("p-heavier", [l, R * l, v, lin])
P.says(rf"$0.002\ell^2 - {1 - 2 * (R * 1.4 + X * 0.5):.3f}\ell + {1.4**2 + 0.5**2:.2f} = 0$, so $\ell = {l:.3f}$", f"= {v * v:.4f}$ and $|V_j| = {v:.4f}$", rf"$\sqrt{{0.904}} = {lin:.4f}$")
assert v < 0.95 < lin

# exercise: the inverter; the true maximum by a scan of the AC equations
no_q = relaxed(lambda g, l: g - R * l, rating=3.5)
with_q = relaxed(lambda g, l: g - R * l, rating=3.5, free_q=True)
P.answers("p-inverter", [no_q["value"], with_q["value"]])
P.says(rf"with $\ell = {no_q['l']:.2f}$, although the flow needs only {no_q['need']:.2f}", f"the true maximum is {ac_max - R * ac_l:.2f}",
       rf"$g = {with_q['g']:.3f}$, $q = {with_q['q']:.3f}$ and $\ell = {with_q['l']:.2f}$", f"so {with_q['value']:.3f} is the true maximum")
near(with_q["rest"], 0, 1e-5)


def arrives(q):
    top = min((3.5**2 - q * q)**0.5, brentq(lambda g: flow(complex(-g, q))[0] - 1.05, 1.0, 5.0))
    return top - R * flow(complex(-top, q))[1]


near(max(arrives(q) for q in np.r_[np.linspace(0, 0.6, 61), np.linspace(0.18, 0.2, 201)]), with_q["value"], 1e-5)

# exercise: the charge
P.says("The threshold is $0.002/0.04 = 0.05$")
near((R * R + X * X) / (2 * R), 0.05, 1e-12)
t = relaxed(lambda g, l: g - 0.04 * l)
P.answers("p-threshold", [0.05, t["value"]])
P.says(rf"$2.9598 - 0.04 \cdot 7.9459 = {ac_max - 0.04 * ac_l:.4f}$")
near(ac_max, 2.9598, 5e-5)
near(ac_l, 7.9459, 5e-5)
rng = np.random.default_rng(24)
for _ in range(60):                                      # (a) for random lines, limits and charges above the threshold
    r, x, high = rng.uniform(0.01, 0.06), rng.uniform(0.005, 0.06), rng.uniform(1.01, 1.08)
    w = (r * r + x * x) / (2 * r) * rng.uniform(1.05, 2.5)
    t = relaxed(lambda g, l: g - w * l, r=r, x=x, high=high, lmax=rng.uniform(5, 25))
    near(t["rest"], 0, 2e-4)
for r, x in ((0.03, 0.02), (0.02, 0.04)):                # (c) paying for the losses alone: exact with r > x, not with x > r
    t = relaxed(lambda g, l: g - r * l, r=r, x=x)
    assert (t["rest"] < 1e-4) == (r > x)

# the theorem: random feeders whose loads have no upper limit; the least losses leave no residual
start = np.array([0, 1, 2, 3, 4, 5, 2, 7, 4, 9, 10])
r11 = np.array([4, 4, 5, 5, 6, 6, 8, 8, 6, 8, 8]) / 1000
x11 = 2 * r11
onward = start == np.arange(1, 12)[:, None]


def feeder(load, sun, charge=0.0, reactive=None, low=0.95, lmax=40.0, theorem=None):
    """the relaxation of the page's feeder; theorem = (costs, r, x, start): least cost of generation with loads that may rise"""
    r, x, st = (r11, x11, start) if theorem is None else theorem[1:]
    n = len(r)
    on = st == np.arange(1, n + 1)[:, None]
    p, q, l, used, inv = (cp.Variable(n) for _ in range(5))
    v = cp.Variable(n + 1)
    u = v[st]
    base = [v[1:] == u - 2 * (cp.multiply(r, p) + cp.multiply(x, q)) + cp.multiply(r**2 + x**2, l),
            cp.SOC(l + u, cp.vstack([2 * p, 2 * q, l - u]), axis=0), v[0] == 1, v <= 1.05**2, l <= lmax, used >= 0, used <= sun]
    if theorem is None:
        con = base + [p - cp.multiply(r, l) + used == load + on @ p, q - cp.multiply(x, l) + inv == 0.3 * load + on @ q,
                      v >= low**2, cp.abs(inv) <= 0.05]
        goal = r @ l - cp.sum(used) + charge * cp.sum(l)
    else:
        con = base + [p - cp.multiply(r, l) + used >= load + on @ p, q - cp.multiply(x, l) + inv >= reactive + on @ q,
                      v >= low**2, inv >= 0, inv <= 0.05]
        goal = theorem[0] @ used + r @ l
    prob = cp.Problem(cp.Minimize(goal), con)
    prob.solve(solver=cp.CLARABEL, tol_gap_abs=1e-9, tol_gap_rel=1e-9, tol_feas=1e-9)
    if prob.status not in ("optimal", "optimal_inaccurate"):
        return None
    rest = l.value - (p.value**2 + q.value**2) / u.value
    return dict(p=p.value, q=q.value, l=l.value, v=v.value, u=u.value, used=used.value, inv=inv.value, rest=rest, losses=float(r @ l.value))


solved = 0
for _ in range(40):
    n = int(rng.integers(2, 10))
    st = np.array([rng.integers(0, k + 1) for k in range(n)])
    s = feeder(rng.uniform(0, 0.25, n), rng.uniform(0, 0.5, n), reactive=rng.uniform(0, 0.1, n), low=0.93,
               theorem=(rng.uniform(0.0, 0.05, n), rng.uniform(0.002, 0.012, n), rng.uniform(0.002, 0.02, n), st))
    if s:
        solved += 1
        near(s["rest"].max(), 0, 1e-5)
assert solved > 25

# the feeder at noon: the table of the exercise, the bound, and the plan with a charge
noon, sun = 0.07 * np.ones(11), 0.6 * np.ones(11)
n0 = feeder(noon, sun)
for k in (8, 9, 10):
    row = [n0["p"][k], n0["q"][k], n0["l"][k], n0["u"][k]]
    P.says("| %d | " % (k + 1) + " | ".join(f"{z:.4f}".replace("-", "−") for z in row) + " |")
    if k < 10:
        near((round(row[0], 4)**2 + round(row[1], 4)**2) / round(row[3], 4), round(row[2], 4), 3e-4)
P.answers("p-status", [n0["rest"][10]])
P.says(f"/1.0980 = {(0.4864**2 + 0.1583**2) / 1.0980:.3f}$, but the solution has {n0['l'][10]:.3f}, so the residual is {n0['rest'][10]:.3f}")
bound = n0["used"].sum() - n0["losses"]
n1 = feeder(noon, sun, charge=0.015)
plan = n1["used"].sum() - n1["losses"]
near(n1["rest"].max(), 0, 1e-6)
P.says(f"No plan delivers more than {bound:.3f}", f"satisfies the AC equations and delivers {plan:.3f}", f"lies between {plan:.3f} and {bound:.3f}", f"at most {np.ceil(1000 * (bound - plan) / bound) / 10:.1f}% below")   # a bound is rounded up
assert (np.abs(np.delete(n0["rest"], 10)) < 1e-6).all()


def powerflow(net, react, r=r11, x=x11, st=start):
    """complex voltages of the feeder for given net loads, by sweeps over currents"""
    n, z = len(r), r + 1j * x
    volt = np.ones(n + 1, complex)
    on = st == np.arange(1, n + 1)[:, None]
    for _ in range(300):
        cur = np.linalg.solve(np.eye(n) - on, np.conj((net + 1j * react) / volt[1:]))
        for k in range(n):
            volt[k + 1] = volt[st[k]] - z[k] * cur[k]
    return volt, np.abs(cur)**2


def ac_deliver(y):
    """delivered power and constraint margins of a plan y = (used, inverters), by the AC equations"""
    volt, l = powerflow(noon - y[:11], 0.3 * noon - y[11:])
    return y[:11].sum() - r11 @ l, np.concatenate([1.05 - np.abs(volt[1:]), np.abs(volt[1:]) - 0.95, (40 - l) / 40])


got, margin = ac_deliver(np.r_[n1["used"], n1["inv"]])
near(got, plan, 1e-5)
assert margin.min() > -1e-6
volt, _ = powerflow(noon - n0["used"], 0.3 * noon - n0["inv"])
near(np.abs(volt).max(), 1.0570, 5e-5)                     # printed by the last cell
near(n0["v"].max()**0.5, 1.05, 1e-6)
local = minimize(lambda y: -ac_deliver(y)[0], np.r_[0.4 * np.ones(11), np.zeros(11)], method="SLSQP", bounds=[(0, 0.6)] * 11 + [(-0.05, 0.05)] * 11,
                 constraints={"type": "ineq", "fun": lambda y: ac_deliver(y)[1]}, options={"maxiter": 200, "ftol": 1e-10})
assert plan - 2e-4 < -local.fun < bound                    # a local solver finds nothing better than the plan with the charge
smallest = next(k for k in range(31) if feeder(noon, sun, charge=k / 1000)["rest"].max() < 1e-4)
big = feeder(noon, sun, charge=0.03)
P.answers("p-charge", [smallest / 1000, plan, big["used"].sum() - big["losses"]])
near(feeder(noon, sun, charge=0.013)["used"].sum() - feeder(noon, sun, charge=0.013)["losses"], plan, 1e-4)
near(feeder(noon, sun, charge=0.012)["rest"].max(), 5.216, 1e-3)
P.says("$(0.008^2 + 0.016^2)/0.016 = 0.020$", "has to exceed 0.012")
near((0.008**2 + 0.016**2) / 0.016 - 0.008, 0.012, 1e-12)
low, high = 0.012, 0.013                                   # the threshold on the feeder, by bisection on the residual
for _ in range(9):
    mid = (low + high) / 2
    low, high = (mid, high) if feeder(noon, sun, charge=mid)["rest"].max() > 1e-3 else (low, mid)
P.says(f"a little higher, {high:.4f}")
near(high, 0.01262, 2e-5)

# the ring: every residual is zero, the angles do not close
x_ring, p_ring = 0.1, 0.5
l_ring = brentq(lambda l: p_ring**2 + (x_ring * l / 2)**2 - l, 0, 1)      # voltages all 1: 2 x Q = x^2 l
angle = np.degrees(np.arcsin(x_ring * p_ring))
near(1 - 2 * x_ring * (x_ring * l_ring / 2) + x_ring**2 * l_ring, 1, 1e-12)
P.says(f"lags the one before it by {angle:.1f} degrees", f"add up to {3 * angle:.1f} degrees")

# the code of the page as a student runs it: the four cells in order, then the code of the two solutions
def code(anchor):
    return re.search(r"\n```\{\.python\}\n(.*?)\n```\n", P.raw[P.raw.index("#" + anchor):], re.S).group(1)


space = {}


def run(anchor):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code(anchor), space)
    return out.getvalue()


assert f"export: ell 20, needed {e['need']:.5g}, voltage 1.0500" in run("cell-line")
evening = feeder(0.2 * np.ones(11), np.zeros(11))
assert f"{evening['losses']:.4f} lost, {evening['v'].min()**0.5:.4f} lowest voltage" in run("cell-feeder") and evening["rest"].max() < 1e-6
linear_text = run("cell-linear")
assert f"up to {max(space['near']**0.5 - space['volt']):.4f} too high" in linear_text
assert (space["near"]**0.5 >= space["volt"] - 1e-9).all()              # the linear approximation is too high at every bus
noon_text = run("cell-noon")
assert f"{bound:.3f} delivered" in noon_text and f"{plan:.3f} delivered" in noon_text and "1.0570" in noon_text
inverter = run("p-inverter")
assert f"{no_q['value']:.4f} reaches" in inverter and f"{with_q['value']:.4f} reaches" in inverter
charges = run("p-charge")
assert f"0.012: residual {n0['rest'][10]:.4f}" in charges and f"0.013: residual 0.0000, {plan:.3f} delivered" in charges and "5.439 delivered" in charges
P.done()
