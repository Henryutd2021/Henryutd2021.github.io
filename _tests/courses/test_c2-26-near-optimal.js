// The lab of session 26: the numbers of the example, and the corners and ranges against a grid of plans that knows nothing of corners.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/26-near-optimal.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const same = (a, b, t) => { assert.equal(a.length, b.length); a.forEach((v, i) => near(v, b[i], t)); };

// the page's cases
near(M.cost(M.plan(60, 40)), 4400);
const five = M.corners(0.05), has = (w, s) => assert.ok(five.some(c => Math.hypot(c[0] - w, c[1] - s) < 1e-6), w + ", " + s + " is a corner");
assert.equal(five.length, 4); has(39, 60); has(40, 60); has(60, 40); has(60, 18);
const at = (e, w, s, g) => { const r = M.ranges(e); same(r[0], w); same(r[1], s); same(r[2], g); };
at(0, [60, 60], [40, 40], [0, 0]); at(0.02, [51.2, 60], [31.2, 48.8], [0, 8.8]); at(0.05, [39, 60], [18, 60], [0, 22]); at(0.1, [28, 60], [0, 60], [0, 42]);
assert.equal(M.corners(0).length, 1);
near(M.cost([39, 39, 22]), 4830); assert.ok(M.inside([39, 39, 22], M.ranges(0.05))); near(430 / 4400, 0.0977, 1e-4);
near(M.cost([60, 0, 40]), 4800); near(400 / 4400, 0.0909, 1e-4);
assert.ok(M.ranges(0.09)[1][0] > 0.1 && Math.abs(M.ranges(0.091)[1][0]) < 1e-9, "9.1% is the first slack of the slider that allows a plan without solar");

// what a deviation costs: the two prices give the cost of every plan
for (let k = 0; k < 2000; k++) {
  const w = 60 * Math.random(), s = Math.min(60, 100 - w) * Math.random(), p = M.plan(w, s), x = M.spent(p);
  near(40 * w + 50 * s + 60 * p[2], M.cost(p), 1e-9); near(M.cost(p) - 4400, x[0] + x[1], 1e-9); assert.ok(x[0] >= 0 && x[1] >= 0);
}

// every position of the slider: corners are plans within the slack; no plan of a grid lies outside the ranges, and the ends are reached
let before = null, step = null;
for (let k = 0; k <= 120; k++) {
  const e = k / 1000, c = M.corners(e), r = M.ranges(e), top = [0, 1, 2].map(() => [1e9, -1e9]);
  c.forEach(q => { const p = M.plan(q[0], q[1]); assert.ok(Math.min(...p) > -1e-5 && p[0] <= 60 + 1e-5 && p[1] <= 60 + 1e-5 && M.cost(p) <= 4400 * (1 + e) + 1e-3); });
  for (let i = 0; i <= 240; i++) for (let j = 0; j <= 240; j++) {
    const p = M.plan(i / 4, j / 4); if (p[2] < 0 || M.cost(p) > 4400 * (1 + e) + 1e-9) continue;
    assert.ok(M.inside(p, r), p + " within " + e); p.forEach((v, n) => { top[n][0] = Math.min(top[n][0], v); top[n][1] = Math.max(top[n][1], v); });
  }
  top.forEach((t, n) => { near(t[0], r[n][0], 0.76); near(t[1], r[n][1], 0.76); });
  // the ends move outward, and never faster than before
  const now = r.flat().map((v, i) => i % 2 ? v : -v);
  if (before) { const d = now.map((v, i) => v - before[i]); d.forEach(v => assert.ok(v >= -1e-6)); if (step) d.forEach((v, i) => assert.ok(v <= step[i] + 1e-6)); step = d; }
  before = now;
}

// the share of the outline that is within the slack
const area = q => Math.abs(q.reduce((t, a, i) => { const b = q[(i + 1) % q.length]; return t + a[0] * b[1] - a[1] * b[0]; }, 0)) / 2;
near(area(five) / area([[39, 60], [40, 60], [60, 40], [60, 18], [39, 39]]), 241 / 461.5, 1e-6);
console.log("c2-26-near-optimal: ok");
