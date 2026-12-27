// The certificates session's labs: the numbers on the page, from the labs' own model, and the model against brute force.
const assert = require("node:assert"), K = require("../../assets/learn/courses/large-scale-optimization/03-certificates.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-7), a + " is not " + b);
const all = (a, b) => { assert.equal(a.length, b.length); a.forEach((v, i) => near(v, b[i])); };

// the table behind the first lab
all(K.total([0.5, 0.5], 20), [0, 0.3, 40]); assert.ok(!K.proves([0.5, 0.5], 20));
all(K.total([0.3, 1], 20), [-0.7, -0.1, 10]); assert.ok(K.proves([0.3, 1], 20));
all(K.total([0.4, 1], 20), [-0.6, 0, 20]); assert.ok(K.proves([0.4, 1], 20) && K.proves([0.8, 2], 20));
all(K.total([0.4, 1], 45), [-0.6, 0, -5]); assert.ok(!K.proves([0.4, 1], 45) && K.fits([0, 100], 45));

// exactly one of the two searches succeeds, for every cap of the slider: both by trying every point of the grids of the lab
for (let E = 10; E <= 60; E += 5) {
  const plans = [], pairs = [];
  for (let c = 0; c <= 140; c += 5) for (let g = 0; g <= 170; g += 5) {
    const ok = c + g >= 100 - 1e-9 && c + 0.4 * g <= E + 1e-9; assert.equal(K.fits([c, g], E), ok); if (ok) plans.push([c, g]);
  }
  for (let i = 0; i <= 50; i++) for (let j = 0; j <= 40; j++) {
    const a = i / 50, b = j / 20, ok = a - b <= 1e-9 && a - 0.4 * b <= 1e-9 && 100 * a - E * b > 1e-9; assert.equal(K.proves([a, b], E), ok, [a, b, E].join()); if (ok) pairs.push([a, b]);
  }
  assert.equal(plans.length > 0, E >= 40); assert.equal(pairs.length > 0, E < 40);
  // a certificate rules out every dispatch: the left side of the sum is never above zero, its right side is
  pairs.forEach(y => { const t = K.total(y, E); for (const x of [[0, 0], [140, 0], [0, 170], [70, 80]]) assert.ok(t[0] * x[0] + t[1] * x[1] < t[2]); });
  // the words of the lab: with the ratio r every megawatt-hour emits at least r tonnes, and 100 r is more than the cap
  pairs.forEach(y => { const r = y[0] / y[1]; assert.ok(r <= 0.4 + 1e-9 && 100 * r > E); });
  // the pairs that cancel gas prove every cap below 40 t; at 35 t the grid holds others too, but none of them proves 39.9 t
  if (E < 40) for (let j = 1; j <= 40; j++) assert.ok(K.proves([j / 50, j / 20], E));
  pairs.filter(y => Math.abs(y[0] - 0.4 * y[1]) > 1e-9).forEach(y => assert.ok(!K.proves(y, 39.9)));
}

// the table behind the second lab: weights, bounds, least costs
const row = (E, y, w, b, c) => { all(K.weights(y), w); near(K.bound(y, E), b); if (c) near(K.cost(E), c); else assert.equal(K.cost(E), Infinity); };
row(60, [56, 40], [0, 0.28, 0.72, 4, 0], 3200, 4000); row(60, [70, 50], [0, 0, 1, 0, 0], 4000, 4000);
row(100, [45, 25], [0, 0.5, 0.5, 0, 0], 2000, 2000); row(30, [90, 100], [0, 0, 1, 0, 50], 6000);
near(K.bound([30, 40], 60), 600);                                                          // the start of the lab
// "the pairs to the right of the dashed line give a better bound", for every cap of the slider: the line holds the pairs with the bound of the pair that was chosen
for (let E = 20; E <= 130; E += 5) for (const y of [[30, 40], [56, 40], [70, 50], [94, 110]]) for (let p = 0; p <= 114; p += 3) for (let q = 0; q <= 160; q += 8) {
  const right = p - (K.bound(y, E) + E * q) / 100; if (Math.abs(right) > 1e-9) assert.equal(K.bound([p, q], E) > K.bound(y, E), right > 0);
}
const words = require("node:fs").readFileSync(require.resolve("../../assets/learn/courses/large-scale-optimization/03-certificates.js"), "utf8");
assert.equal(words.split("pairs to the right of the dashed line give a better bound").length, 4); assert.ok(!/darker|lighter/.test(words));  // three sentences, no shade: it differs by theme

// the least cost against every dispatch on a grid, and against the three corners
for (let E = 20; E <= 130; E += 5) {
  let best = Infinity; for (let c = 0; c <= 100; c += 0.05) { const g = 100 - c; if (c + 0.4 * g <= E + 1e-9) best = Math.min(best, 20 * c + 50 * g); }
  if (E < 40) assert.ok(best === Infinity && K.cost(E) === Infinity); else { assert.ok(K.cost(E) <= best + 1e-6 && best - K.cost(E) < 1.6); near(K.cost(E), Math.max(0, 2000, 7000 - 50 * E)); }
  // every pair that the reader can reach: in the dual set, a sum of corners and rays, and its bound is a bound
  let top = -Infinity;
  for (let p = 0; p <= 114; p++) for (let up = 0; up <= 160; up += 8) {
    const q = K.floor(p) + up; if (q > 160) continue;
    assert.ok(p - q <= 20 + 1e-9 && p - 0.4 * q <= 50 + 1e-9); if (up === 0 && q > 0) assert.ok(p - (q - 0.01) > 20 || p - 0.4 * (q - 0.01) > 50);
    const w = K.weights([p, q]); assert.ok(w.every(v => v >= 0)); near(w[0] + w[1] + w[2], 1);
    const back = [0, 1].map(k => K.POINTS.reduce((s, c, i) => s + w[i] * c[k], 0) + K.RAYS.reduce((s, r, i) => s + w[3 + i] * r[k], 0)); all(back, [p, q]);
    const sum = K.POINTS.concat(K.RAYS).reduce((s, g, i) => s + w[i] * K.bound(g, E), 0); near(sum, K.bound([p, q], E), 1e-6);
    assert.ok(K.bound([p, q], E) <= K.cost(E) + 1e-9); top = Math.max(top, K.bound([p, q], E));
  }
  if (E >= 40) near(top, K.cost(E));
  if (E === 30) assert.ok(top > 6000);                                                     // the third task can be done in the picture
}
// the second task: only at 100 t do all pairs on the edge give the same bound
for (let E = 20; E <= 130; E += 5) { const v = [30, 45, 60].map(p => K.bound([p, p - 20], E)); assert.equal(Math.max(...v) - Math.min(...v) < 1e-9, E === 100); }
console.log("c2-03-certificates: ok");
