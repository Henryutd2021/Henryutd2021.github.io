/* The model of the lab of session 17, against the worked example, brute force, integration, simulation and the theorem of the page. */
"use strict";
const assert = require("assert"), fs = require("fs"), path = require("path");
const root = path.join(__dirname, "..", "..");
const M = require(path.join(root, "assets/learn/courses/large-scale-optimization/17-sampling.js"));
const page = fs.readFileSync(path.join(root, "learn/courses/large-scale-optimization/17-sampling.qmd"), "utf8").replace(/\s+/g, " ");
const near = (a, b, tol) => assert(Math.abs(a - b) <= (tol || 1e-9) * (1 + Math.abs(b)), a + " is not " + b);
const SIZES = [6, 12, 24, 48], PRICES = [50, 500];

// the worked example
assert.deepStrictEqual(M.EXAMPLE, [84, 92, 100, 106, 112, 118]);
near(M.fitted(M.EXAMPLE, 50), 106); near(M.onSample(106, M.EXAMPLE, 50), 2270); near(M.truly(106, 50), 2242.5);
near(M.optimum(50).x, 104); near(M.optimum(50).v, 2240); near(M.optimum(500).x, 118.4); near(M.optimum(500).v, 2384);

// the true cost, by integration over the demand; the optimum, by a fine search
PRICES.forEach(V => {
  for (let x = 80; x <= 120; x += 2.5) { let s = 0; const n = 4000; for (let i = 0; i < n; i++) s += Math.max(80 + 40 * (i + 0.5) / n - x, 0) / n; near(M.truly(x, V), 20 * x + V * s, 1e-6); }
  let best = Infinity; for (let x = 80; x <= 120; x += 0.01) best = Math.min(best, M.truly(x, V)); near(M.optimum(V).v, best, 1e-6); assert(best >= M.optimum(V).v - 1e-9);
});

// the plan for a sample: better than every other plan on a fine grid and than all other sampled demands
const next = M.stream(11);
PRICES.forEach(V => SIZES.forEach(N => { for (let k = 0; k < 60; k++) {
  const D = M.draw(next, N), x = M.fitted(D, V), v = M.onSample(x, D, V);
  assert(D.length === N && D[0] >= 80 && D[N - 1] <= 120 && D.every((d, i) => !i || d >= D[i - 1]) && D.includes(x));
  for (let y = 80; y <= 120; y += 0.25) assert(M.onSample(y, D, V) >= v - 1e-9);
  D.forEach(d => assert(d === x || M.onSample(d, D, V) > v));
} }));

// the expectations: the table of the page, the theorem for every size up to 60, and a simulation with four standard errors
[[6, 2200, 2271.43], [12, 2220.51, 2257.14], [24, 2230, 2249.23], [48, 2235.03, 2244.9]].forEach(([N, v, c]) => { near(M.expected(N, 50).value, v, 5e-6); near(M.expected(N, 50).cost, c, 5e-6); });
near(M.expected(6, 50).plan, 80 + 160 / 7);
PRICES.forEach(V => { let last = -Infinity; for (let N = 1; N <= 60; N++) { const E = M.expected(N, V); assert(E.value >= last - 1e-9 && E.value <= M.optimum(V).v + 1e-9 && E.cost >= M.optimum(V).v - 1e-9, "size " + N); last = E.value; } });
function run(seed, N, V, plan, n) {
  const g = M.stream(seed), v = [], c = [];
  for (let i = 0; i < n; i++) { const D = M.draw(g, N), x = plan == null ? M.fitted(D, V) : plan; v.push(M.onSample(x, D, V)); c.push(M.truly(x, V)); }
  return { v: M.mean(v), c: M.mean(c), best: M.optimum(V).v };
}
PRICES.forEach(V => SIZES.forEach(N => { const r = run(99, N, V, null, 20000), E = M.expected(N, V); assert(Math.abs(r.v.m - E.value) < 2.1 * r.v.half && Math.abs(r.c.m - E.cost) < 2.1 * r.c.half, V + " " + N); }));
{ const r = run(5, 6, 50, 100, 20000); assert(Math.abs(r.v.m - 2250) < 2.1 * r.v.half); near(r.c.m, 2250); }      // a fixed plan has no bias

// quantiles of Student's t distribution, from a table; the generator is even and repeats itself
[[9, 2.262], [19, 2.093], [23, 2.069], [39, 2.023], [99, 1.984]].forEach(([n, t]) => assert(Math.abs(M.quantile(n) - t) < 0.004, "t " + n));
{ const g = M.stream(3), a = Array.from({ length: 40000 }, g), bins = Array(10).fill(0); a.forEach(u => { assert(u >= 0 && u < 1); bins[Math.floor(10 * u)]++; }); bins.forEach(b => assert(Math.abs(b - 4000) < 300)); const h = M.stream(3); assert(a.slice(0, 50).every(u => u === h())); }

// the tasks of the lab: reached with the right settings for each of ten seeds or nearly so, out of reach with the wrong ones
const seeds = Array.from({ length: 10 }, (_, i) => i + 1), count = f => seeds.filter(f).length;
const below = r => r.v.m + r.v.half < r.best, close = r => r.v.m - r.v.half >= r.best - 15 && r.v.m + r.v.half <= r.best + 15, dear = r => r.c.m > 1.05 * r.best;
assert(count(s => below(run(s, 6, 50, null, 200))) >= 9, "bias");
assert(count(s => { const r = run(s, 6, 50, 104, 200); return Math.abs(r.v.m - r.c.m) <= r.v.half; }) >= 8, "fixed");
assert(count(s => close(run(s, 48, 50, null, 200))) >= 9 && count(s => close(run(s, 6, 50, null, 2000))) === 0 && count(s => close(run(s, 12, 50, null, 2000))) === 0, "close");
assert(count(s => dear(run(s, 6, 500, null, 200))) >= 9 && count(s => dear(run(s, 12, 500, null, 200))) === 0 && count(s => dear(run(s, 6, 50, null, 200))) === 0, "rare");

// the table behind the lab
const usd = v => "$" + Math.round(v).toLocaleString("en-US");
[[50, 6], [50, 48], [500, 6], [500, 48]].forEach(([V, N]) => { const E = M.expected(N, V), row = "<tr><td>$" + V + "</td><td>" + N + "</td><td>" + [M.optimum(V).v, E.value, E.cost].map(usd).join("</td><td>") + "</td></tr>"; assert(page.includes(row), "the page has no row " + row); });
console.log("c2-17-sampling: ok");
