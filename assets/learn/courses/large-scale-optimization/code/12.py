"""Large-Scale Optimization for Energy Systems, session 12: Plans as columns

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/12-column-generation.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% The restricted master in both rounds
import numpy as np
from meridia import lp

def master(plans, cap, B):
    """Cheapest mix of plans (block, cost, tonnes): cost, weights,
    price of the cap, numbers to beat."""
    block, cost, tonnes = np.array(plans).T
    rows = np.vstack([-tonnes, block == np.arange(B)[:, None]])
    s = lp(cost, rows, np.r_[-cap, np.ones(B)], equal=range(1, B + 1))
    return s.cost, s.x, max(0, s.dual[0]), s.dual[1:]

plans = [(0, 2000, 100), (1, 4300, 40)]          # A burns coal, B gas
print("cost, $  $/t  to beat, $")
for new in ([], [(1, 2500, 100)]):               # then B offers coal
    plans += new
    cost, weight, price, beat = master(plans, 164, 2)
    print(f"{cost:7,.0f} {price:4.0f} {beat[0]:6,.0f} {beat[1]:6,.0f}")
print("weights", weight.round(2), "of A-coal, B-gas, B-coal")

# %% Five regions that plan for themselves
from scipy.sparse import block_diag, vstack
from meridia import mini, whole

names = ["Capital", "Plains", "Coast", "Ridge", "Highlands"]
model, co2 = [], []
for name in names:                               # one region, no links
    m = mini([name], weeks=4)
    model.append(whole(m))                       # costs, rows, limits
    co2.append(np.r_[0 * m.cx, np.concatenate([b.co2 for b in m.blocks])])

def answer(r, price):
    """Best plan of region r at a price per tonne: M$ and Mt a year."""
    cost, *limits = model[r]
    y = lp(cost + price * co2[r], *limits).x
    return cost @ y, co2[r] @ y

def together(cap):
    """All regions and the cap in one linear program."""
    q, A, h, most = zip(*model)
    A = vstack([block_diag(A), -np.concatenate(co2)])
    return lp(np.concatenate(q), A, np.r_[np.concatenate(h), -cap],
              np.concatenate(most))

for price in (0, 50, 500):                       # $/t, the same as M$ per Mt
    cost, tonnes = np.sum([answer(r, price) for r in range(5)], axis=0)
    print(f"{price:3} $/t: {tonnes:.1f} Mt, {cost:,.0f} M$ a year")

# %% Column generation, with the bound of every round
def generate(answer, plans, cap, B, tol=0.01):
    """Column generation; also returns what every price has proved."""
    best, sent = -np.inf, []
    while True:
        cost, weight, price, beat = master(plans, cap, B)
        offers = [answer(b, price) for b in range(B)]
        charged = np.array([c + price * t for c, t in offers])
        reduced = charged - beat
        bound = cost + reduced.sum()
        best = max(best, bound)
        sent.append((price, charged.sum()))
        print(f"{cost:9,.2f} {bound:9,.2f} {price:6.2f}")
        if cost - best < tol:
            return plans, weight, sent
        plans += [(b, *offers[b]) for b in np.flatnonzero(reduced < -1e-6)]

print(" M$, mix     bound    $/t")
# a cap below 29.7 Mt needs cleaner first plans than those at 500 $/t
start = [(r, *answer(r, price)) for price in (0, 500) for r in range(5)]
plans, weight, sent = generate(answer, start, 40, 5)
print(f"{together(40).cost:9,.2f} M$ in one linear program")

# %% One exchange answers for other caps
from course_tools import chart

for (r, cost, tonnes), w in zip(plans, weight):
    if 1e-6 < w < 1 - 1e-6:
        print(f"weight {w:.2f}: {names[r]}, {tonnes:.2f} Mt")
caps = np.arange(34, 47)                         # Mt a year
mix = np.array([master(plans, cap, 5)[0] for cap in caps])
bound = np.array([max(charged - price * cap for price, charged in sent)
                  for cap in caps])
exact = np.array([together(cap).cost for cap in caps])
print(f"at most {(mix / bound - 1).max():.2%} from mix to bound")
chart(caps, {"Mix of the plans in hand": mix, "One linear program": exact,
             "Bound from the prices sent": bound},
      xlabel="Cap, Mt a year", ylabel="Cost, M$ a year")
