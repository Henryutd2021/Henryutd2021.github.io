"""Large-Scale Optimization for Energy Systems, session 1: Draw the matrix first

The Python cells of https://henryutd2021.github.io/learn/courses/large-scale-optimization/01-draw-the-matrix.html
Needs: pip install numpy scipy cvxpy highspy clarabel matplotlib, and beside this file course_tools.py and meridia.py from https://henryutd2021.github.io/learn/courses/setup.html
© 2026 Honglin Li. All rights reserved. Free to run and change for your own study;
terms: https://henryutd2021.github.io/copyright.html"""

# %% Two regions, first with the cap, then with a price
import numpy as np
from meridia import lp

# columns: coal A, gas A, coal B, gas B, in MWh
cost = np.array([20.0, 50.0, 25.0, 43.0])       # $ per MWh
rate = np.array([1.0, 0.4, 1.0, 0.4])           # tonnes per MWh
served = np.array([[1, 1, 0, 0], [0, 0, 1, 1]])
demand = np.array([100.0, 100.0])

for cap in (300, 164):                          # 300 t never binds
    s = lp(cost, np.vstack([served, -rate]), np.append(demand, -cap))
    print(f"{s.cost:,.0f} $, {rate @ s.x:.0f} t with a cap of {cap} t,")
    print(f"   price {s.dual[2] + 0.0:.0f} $/t, plan {s.x.round(1) + 0.0}")

for price in (29, 30, 31):                      # the cap is gone
    pays = cost + price * rate
    print(f"{price} $/t: A pays {pays[0]:.2f} or {pays[1]:.2f},"
          f" B {pays[2]:.2f} or {pays[3]:.2f} $/MWh")

# %% The parts of the full Meridia matrix
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from meridia import mini, whole

def label(M):
    """The independent part to which each row and column belongs."""
    graph = sp.bmat([[None, M], [M.T, None]])   # one node per row and column
    part = connected_components(graph, directed=False)[1]
    return part[:M.shape[0]], part[M.shape[0]:]

def parts(M):
    filled = np.diff(M.indptr) > 0              # rows that have an entry
    return len(set(label(M)[0][filled]))

m = mini(regions=5, weeks=4, step=3)
A, K = whole(m, cap=25)[1], len(m.cx)           # K capacities first, cap last
print(f"{A.shape[0]:,} rows, {A.shape[1]:,} columns, {A.nnz:,} nonzeros")
print("Independent parts of the matrix")
for name, M in [("as it is", A), (f"without its {K} capacities", A[:, K:]),
                ("without the cap", A[:-1]), ("without both", A[:-1, K:])]:
    print(f"{parts(M):4}  {name}")

# %% Find the blocks when rows and columns are shuffled
def picture(M, height=18, width=36):
    """One sign for each tile of the matrix: # if it holds an entry."""
    i, j = M.nonzero()
    tile = np.full((height, width), ".")
    tile[i * height // M.shape[0], j * width // M.shape[1]] = "#"
    print("\n".join("".join(line) for line in tile))

rng = np.random.default_rng(1)
S = A[rng.permutation(A.shape[0])][:, rng.permutation(A.shape[1])]
print("As it arrives:")
picture(S)

# inside a block a row has at most 12 entries, a column at most 3
many_r = np.diff(S.indptr) > 12
many_c = np.diff(S.tocsc().indptr) > 3
r, c = np.flatnonzero(~many_r), np.flatnonzero(~many_c)
inner = S[r][:, c]
part_r, part_c = label(inner)
rows = np.append(r[np.argsort(part_r)], np.flatnonzero(many_r))
columns = np.append(np.flatnonzero(many_c), c[np.argsort(part_c)])
print(f"\n{parts(inner)} blocks after sorting,")
print(f"border: {many_c.sum()} columns, {many_r.sum()} row")
picture(S[rows][:, columns])

# %% Iterations of two methods as the horizon grows
from course_tools import chart

sizes, simplex, interior = [], [], []
for weeks in (1, 2, 4, 8, 12):
    program = whole(mini(regions=5, weeks=weeks, step=3))
    a = lp(*program, solver="simplex")
    b = lp(*program, solver="ipm", run_crossover="off")
    assert abs(a.cost - b.cost) < 1e-4 * a.cost
    sizes.append(program[1].shape[0])
    simplex.append(a.iterations)
    interior.append(b.iterations)
    print(f"{sizes[-1]:6,} rows: {a.iterations / sizes[-1]:.1f} simplex"
          " iterations per row")

# the exact counts differ a little from one computer to the next
ceiling = 10 * (max(interior) // 10 + 1)
print(f"Interior point: below {ceiling} at every size")
chart(sizes, {"Simplex": simplex, "Interior point": interior},
      kind="line", xlabel="Rows", ylabel="Iterations")
