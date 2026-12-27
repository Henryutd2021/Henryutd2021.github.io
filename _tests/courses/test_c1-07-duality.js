// The duality session's lab: the numbers on the page, from the lab's own model, then a second method on many programs.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/07-duality.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-7), a + " is not " + b), names = l => l.map(q => q.name);

// ---------------------------------------------------------------- the multipliers of the page
const lim = K.limits(100), large = K.limits(110);
const PAGE = [[[40, 0, 0], [40, 40], 4000], [[0, 10, 20], [30, 40], 3900], [[30, 0, 5], [35, 40], 3800], [[20, 0, 10], [30, 40], 3600], [[40, -10, 0], [30, 40], 3300]];
PAGE.forEach(([y, a, b]) => assert.deepEqual(K.sum(lim, y), { a, b }));
PAGE.slice(0, 4).forEach(([y]) => assert.ok(K.judge(lim, y, [0, 0]).proves));
// the gap of the example, term by term, and the pair without a gap
assert.deepEqual(K.gap(lim, [30, 0, 5], [50, 50]), { unused: 50, excess: 250 }); assert.equal(K.earns([50, 50]), 3500); assert.deepEqual(K.slack(lim, [50, 50]), [0, 20, 10]);
assert.deepEqual(K.gap(lim, [20, 0, 10], [40, 60]), { unused: 0, excess: 0 }); assert.equal(K.earns([40, 60]), 3600); assert.deepEqual(K.slack(lim, [40, 60]), [0, 30, 0]);
// a negative multiplier: no proof, and a feasible plan above the supposed bound
const w = K.judge(lim, [40, -10, 0], [40, 60]); assert.deepEqual([names(w.negative), w.low, w.broken, w.feasible, w.proves, w.refuted], [["export line"], [], [], true, false, true]);
assert.equal(K.judge(lim, [40, -10, 0], [20, 30]).refuted, false); assert.equal(K.judge(lim, [40, -10, 0], [60, 60]).refuted, false);   // too little; not feasible
// a sale that the sum counts too low: no bound; a plan outside the region
assert.deepEqual(K.judge(lim, [0, 0, 20], [20, 30]).low, [0]); assert.deepEqual(K.judge(lim, [30, 0, 0], [20, 30]).low, [1]); assert.equal(K.judge(lim, [0, 0, 20], [20, 30]).proves, false);
const out = K.judge(lim, [30, 0, 5], [60, 70]), left = K.judge(lim, [30, 0, 5], [-5, 10]);
assert.deepEqual([names(out.broken), out.below, out.feasible], [["turbine", "cooling"], false, false]); assert.deepEqual([left.broken, left.below, left.feasible], [[], true, false]);
// the larger turbine: the same multipliers prove 3,800, and the plan (60, 50) earns it
assert.deepEqual(K.TURBINES, [100, 110]); assert.equal(K.sum(large, [20, 0, 10]).b, 3800); assert.ok(K.judge(large, [20, 0, 10], [60, 50]).proves); assert.ok(K.judge(large, [20, 0, 10], [60, 50]).feasible); assert.equal(K.earns([60, 50]), 3800);
assert.deepEqual(K.gap(large, [20, 0, 10], [40, 60]), { unused: 200, excess: 0 });

// ---------------------------------------------------------------- every position of the sliders against the corners of the region
function corners(L) {                                                              // feasible intersections of the lines a x = b, x1 = 0, x2 = 0
  const W = L.map(l => [l.a[0], l.a[1], l.b]).concat([[1, 0, 0], [0, 1, 0]]), out = [];
  W.forEach((p, i) => W.slice(i + 1).forEach(q => { const d = p[0] * q[1] - p[1] * q[0]; if (!d) return; const x = [(p[2] * q[1] - p[1] * q[2]) / d, (p[0] * q[2] - p[2] * q[0]) / d]; if (x.every(v => v >= -1e-9) && K.slack(L, x).every(v => v >= -1e-9)) out.push(x); }));
  return out;
}
let count = 0;
for (const [L, best] of [[lim, 3600], [large, 3800]]) {
  const C = corners(L); near(Math.max.apply(null, C.map(K.earns)), best); let low = Infinity, at = null;
  for (let a = -10; a <= 50; a++) for (let b = -10; b <= 50; b++) for (let c = -10; c <= 50; c++) {
    const y = [a, b, c], J = K.judge(L, y, [0, 0]), s = K.sum(L, y); count++;
    if (!J.negative.length) C.forEach(x => assert.ok(s.a[0] * x[0] + s.a[1] * x[1] <= s.b + 1e-9));      // the sum cuts off nothing
    if (J.proves) { assert.ok(s.b >= best); if (s.b < low) { low = s.b; at = y; } }
  }
  near(low, best); assert.deepEqual(at, [20, 0, 10]);
}

// ---------------------------------------------------------------- the equation of the proof, at any plan and any multipliers; strong duality on random programs
let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, whole = (a, b) => a + Math.floor(rnd() * (b - a + 1));
for (let i = 0; i < 3000; i++) {
  const y = [0, 1, 2].map(() => rnd() * 90 - 30), x = [rnd() * 300 - 90, rnd() * 300 - 90], g = K.gap(lim, y, x), s = K.sum(lim, y);
  near(s.b - K.earns(x), g.unused + g.excess, 1e-8 * 1e4);
  const J = K.judge(lim, y, x); if (J.proves && J.feasible) assert.ok(g.unused >= -1e-9 && g.excess >= -1e-9);
}
let equal = 0;
for (let g = 0; g < 300; g++) {
  const L = Array.from({ length: 3 }, (_, i) => ({ name: "limit " + i, a: [whole(0, 9), whole(0, 9)], b: whole(5, 90) })); if ([0, 1].some(j => L.every(l => !l.a[j]))) continue;
  const best = Math.max.apply(null, corners(L).map(K.earns)); let low = Infinity;
  // the vertices of the dual: two of its five conditions (two rows, three signs) hold with equality for two multipliers, the third is zero; or one multiplier alone
  const ok = y => y.every(v => v >= -1e-9) && K.sum(L, y).a.every((a, j) => a >= K.GAIN[j] - 1e-9), test = y => { if (ok(y)) low = Math.min(low, K.sum(L, y).b); };
  for (let i = 0; i < 3; i++) {
    [0, 1].forEach(j => { if (L[i].a[j]) { const y = [0, 0, 0]; y[i] = K.GAIN[j] / L[i].a[j]; test(y); } });
    for (let k = i + 1; k < 3; k++) { const p = L[i].a, q = L[k].a, d = p[0] * q[1] - p[1] * q[0]; if (!d) continue; const y = [0, 0, 0]; y[i] = (K.GAIN[0] * q[1] - K.GAIN[1] * q[0]) / d; y[k] = (p[0] * K.GAIN[1] - p[1] * K.GAIN[0]) / d; test(y); }
  }
  near(low, best, 1e-6 * (1 + best)); equal++;
}
assert.ok(equal > 250);
console.log("c1-07-duality: ok, " + count + " positions of the sliders, " + equal + " random programs with equal optimal values");
