// The simplex session's lab: the numbers on the page, from the lab's own model, then a second method on many programs.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/06-simplex.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-7), a + " is not " + b);
const col = (d, n) => 1 + d.right.indexOf(n), line = (d, n) => 1 + d.left.indexOf(n), go = (d, enter, leave) => K.pivot(d, line(d, leave), col(d, enter));
const last = a => a[a.length - 1];

// ---------------------------------------------------------------- the walk of the page
const lim = K.limits("plant"), d0 = K.start(lim);
assert.deepEqual(d0.D, [[0, 30, 40], [100, -1, -1], [70, -1, 0], [160, -1, -2]]); assert.deepEqual(K.ratios(d0, 2), [100, null, 80]);
const d1 = go(d0, "x2", "s3");
assert.deepEqual(d1.left, ["s1", "s2", "x2"]); assert.deepEqual(d1.right, ["x1", "s3"]); assert.deepEqual(d1.D, [[3200, 10, -20], [20, -0.5, 0.5], [70, -1, 0], [80, -0.5, -0.5]]);
assert.deepEqual(K.point(d1), [0, 80]); assert.deepEqual(K.ratios(d1, 1), [40, 70, 160]); assert.deepEqual(K.along(d1, 1), [1, -0.5]);
const d2 = go(d1, "x1", "s1");
assert.deepEqual(d2.D, [[3600, -20, -10], [40, -2, 1], [30, 2, -1], [60, 1, -1]]); assert.deepEqual(K.point(d2), [40, 60]); assert.deepEqual(K.rising(d2), []); assert.deepEqual(K.broken(d2), []);
assert.deepEqual(K.rowz(d2, lim, [30, 30]), [3600, -800, -700]); assert.equal(K.earns([30, 30]), 2100);
// x1 first: three pivots by way of (70, 0) and (70, 30)
let e = d0; const via = []; for (const [i, o] of [["x1", "s2"], ["x2", "s1"], ["s2", "s3"]]) { e = go(e, i, o); via.push([K.point(e), e.D[0][0]]); }
assert.deepEqual(via, [[[70, 0], 2100], [[70, 30], 3300], [[40, 60], 3600]]); assert.deepEqual(K.rising(e), []);
// the wrong row in the first round: outside the region, and a row of z that proves only an upper bound
const w = go(d0, "x2", "s1"); assert.deepEqual(K.point(w), [0, 100]); assert.deepEqual(w.D[0], [4000, -10, -40]); assert.deepEqual(K.broken(w), ["s3"]); assert.equal(w.D[line(w, "s3")][0], -40); assert.deepEqual(K.rising(w), []);
const w2 = go(d1, "x1", "s2"); assert.deepEqual(K.point(w2), [70, 45]); assert.deepEqual(w2.D[0], [3900, -10, -20]); assert.deepEqual(K.broken(w2), ["s1"]);
// a turbine of 80 MW: a tie, then a step of length zero; the other choice at the tie proves the corner at once
const t0 = K.start(K.limits("tie")); assert.deepEqual(K.ratios(t0, 2), [80, null, 80]);
const t1 = go(t0, "x2", "s3"); assert.deepEqual(t1.D[0], [3200, 10, -20]); assert.deepEqual(K.ratios(t1, 1), [0, 70, 160]);
const t2 = go(t1, "x1", "s1"); assert.deepEqual(t2.D[0], [3200, -20, -10]); assert.deepEqual(K.point(t2), K.point(t1)); assert.deepEqual(go(t0, "x2", "s1").D[0], [3200, -10, -40]);
// only the export limit: no row stops x2, and a row without x2 cannot be solved for it
const o0 = K.start(K.limits("open")); assert.deepEqual(K.ratios(o0, 2), [null]); assert.deepEqual(K.ratios(o0, 1), [70]); assert.equal(K.pivot(o0, 1, 2), null);

// ---------------------------------------------------------------- every dictionary that any pivots can reach, right or wrong
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, name = d => d.left.slice().sort().join();
function all(lim) { const seen = new Map(), todo = [K.start(lim)]; while (todo.length) { const d = todo.pop(); if (seen.has(name(d))) continue; seen.set(name(d), d); for (let r = 1; r <= lim.length; r++) for (const k of [1, 2]) { const q = K.pivot(d, r, k); if (q) todo.push(q); } } return Array.from(seen.values()); }
function identity(d, lim) {
  for (let i = 0; i < 6; i++) {                                                  // at plans inside and outside the region
    const p = [rnd() * 300 - 80, rnd() * 300 - 80], q = K.rowz(d, lim, p), scale = 1 + Math.max.apply(null, q.map(Math.abs));
    near(q[0] + q[1] + q[2], K.earns(p), 1e-8 * scale);
    d.left.forEach((n, j) => near(d.D[j + 1][0] + d.right.reduce((s, m, k) => s + d.D[j + 1][k + 1] * K.at(lim, m, p), 0), K.at(lim, n, p), 1e-8 * scale * 10));
  }
}
const nine = all(lim); assert.equal(nine.length, 9);                             // ten choices of three variables, less the parallel pair x1, s2
assert.equal(nine.filter(d => !K.broken(d).length).length, 5);                   // five corners
assert.equal(nine.filter(d => !K.broken(d).length && !K.rising(d).length).length, 1);
nine.forEach(d => { const p = K.point(d); assert.ok(p[0] >= -8 && p[0] <= 172 && p[1] >= -8 && p[1] <= 112, "corner outside the picture"); identity(d, lim); });
["tie", "open"].forEach(m => all(K.limits(m)).forEach(d => { const p = K.point(d); assert.ok(p[0] <= 172 && p[1] <= 112); identity(d, K.limits(m)); }));

// ---------------------------------------------------------------- random programs: the walk against a comparison of all corners
let walks = 0, open = 0;
for (let g = 0; g < 400; g++) {
  const n = 2 + Math.floor(rnd() * 4), L = Array.from({ length: n }, (_, i) => ({ id: "s" + (i + 1), a: [Math.round(rnd() * 12 - 3), Math.round(rnd() * 12 - 3)], b: Math.round(rnd() * 90 + 5) }));
  const inside = p => p[0] >= -1e-7 && p[1] >= -1e-7 && L.every(l => l.a[0] * p[0] + l.a[1] * p[1] <= l.b + 1e-6);
  let d = K.start(L), k = 0, none = false;
  while (K.rising(d).length && k++ < 60) {
    const c = d.D[0][1] >= d.D[0][2] ? 1 : 2, R = K.ratios(d, c), ok = R.filter(q => q != null); if (!ok.length) { none = true; break; }
    const m = Math.min.apply(null, ok), before = d.D[0][0], from = K.point(d), v = K.along(d, c);
    R.forEach((q, i) => { if (q != null && q > m + 1e-6) assert.ok(K.broken(K.pivot(d, i + 1, c)).length, "a larger ratio must break a limit"); });
    d = K.pivot(d, R.indexOf(m) + 1, c); assert.ok(d.D.slice(1).every(q => q[0] >= -1e-7)); near(d.D[0][0], before + m * K.earns(v), 1e-6 * (1 + Math.abs(before)));
    K.point(d).forEach((q, i) => near(q, from[i] + m * v[i], 1e-6 * (1 + Math.abs(q))));
  }
  const W = L.map(l => [l.a[0], l.a[1], l.b]).concat([[1, 0, 0], [0, 1, 0]]); let best = -1;
  W.forEach((a, i) => W.slice(i + 1).forEach(b => { const q = a[0] * b[1] - a[1] * b[0]; if (Math.abs(q) < 1e-9) return; const p = [(a[2] * b[1] - a[1] * b[2]) / q, (a[0] * b[2] - a[2] * b[0]) / q]; if (inside(p)) best = Math.max(best, K.earns(p)); }));
  if (none) { const v = K.along(d, d.D[0][1] >= d.D[0][2] ? 1 : 2), p = K.point(d); [1, 1e3, 1e6].forEach(t => assert.ok(L.every(l => l.a[0] * (p[0] + t * v[0]) + l.a[1] * (p[1] + t * v[1]) <= l.b + 1e-4))); assert.ok(K.earns(v) > 0); open++; }
  else { near(d.D[0][0], best, 1e-5 * (1 + best)); walks++; }
}
assert.ok(walks > 150 && open > 20);
console.log("c1-06-simplex: ok, " + nine.length + " dictionaries of the plant, " + walks + " random walks and " + open + " unbounded programs");
