// The lab of session 23: the numbers of the page from the lab's own model, and the model against second methods.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/23-chance-constraints.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const E = M.RISKS[2], mean = v => v.reduce((s, x) => s + x, 0) / v.length;

// the page: 2.275%, the needs alone and together, the correlations of the fallback table, both factors
near(E, 0.02275013, 1e-8); assert.equal(M.RISKS.length, 9); near(M.RISKS[8], 0.5);
near(M.factor(E, false), 2, 1e-9); near(M.factor(E, true), 6.554, 5e-4); near(M.factor(0.05, false), 1.6449, 5e-5); near(M.factor(0.05, true), 4.3589, 5e-5); near(M.factor(0.2, true), 2); near(M.factor(0.5, false), 0); near(M.factor(0.5, true), 1);
[[1, 70, 140, 458.8], [0.5, 60.8, 121.7, 398.7], [0, 50, 100, 327.7], [-0.5, 36.1, 72.1, 236.3], [-1, 10, 20, 65.5]].forEach(([r, s, g, a]) => {
  near(M.sigma(r), s, 0.05); near(M.need(r, E, false), g, 0.05); near(M.need(r, E, true), a, 0.05);
});
near(M.need(-0.375, E, false), 80, 1e-6); near(8760 * M.risk(100, 0, false), 199, 0.5); near(8760 * M.risk(140, 0, false), 22, 0.5); near(M.risk(100, 0, true), 0.2, 1e-9);

// second method for the Gaussian tail: Simpson's rule on the density, over the whole range that the sliders reach
const density = x => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
function simpson(a, b, n) { const h = (b - a) / n; let s = density(a) + density(b); for (let i = 1; i < n; i++) s += (i % 2 ? 4 : 2) * density(a + i * h); return s * h / 3; }
for (let x = -4; x <= 8; x += 0.05) { const t = simpson(x, x + 14, 2800); assert.ok(Math.abs(M.tail(x) - t) <= 1e-12 + 1e-7 * t, x + ": " + M.tail(x) + " " + t); }
near(M.tail(3 - 1e-9), M.tail(3 + 1e-9), 1e-10); assert.ok(M.tail(36) >= 0 && M.tail(36) < 1e-280);

// need and risk are inverse to each other, and both move the right way
for (const any of [false, true]) for (let k = 0; k < 9; k++) for (let r = -20; r <= 20; r++) {
  const e = M.RISKS[k], rho = r / 20, low = M.need(rho, e, any);
  near(M.risk(low, rho, any), e, 1e-9); if (low > 1) assert.ok(M.risk(low - 1, rho, any) > e); assert.ok(M.risk(low + 1, rho, any) < e);
  if (r < 20) assert.ok(M.need((r + 1) / 20, e, any) >= low); if (k < 8) assert.ok(M.need(rho, M.RISKS[k + 1], any) < low);
  assert.ok(M.need(rho, e, true) > M.need(rho, e, false)); assert.ok(low <= M.need(1, e, any) + 1e-9); near(M.need(1, e, any), M.need(0, e, any) * 70 / 50, 1e-9);
}

// the worst distribution: mean 0, the right variance, and no distribution with a few values does more harm (random three-point distributions)
let seed = 11; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (let n = 0; n < 3000; n++) {
  const R = 1 + Math.floor(359 * rnd()), rho = (Math.floor(41 * rnd()) - 20) / 20, s = M.sigma(rho), w = M.worst(R, rho);
  near(w.p * w.up + (1 - w.p) * w.down, 0, 1e-8); near(w.p * w.up ** 2 + (1 - w.p) * w.down ** 2, s * s, 1e-6); near(w.p, M.risk(R, rho, true));
  const raw = [rnd(), rnd(), rnd()], sum = raw[0] + raw[1] + raw[2], p = raw.map(v => v / sum), x = [rnd(), rnd(), rnd()], m = p.reduce((t, v, i) => t + v * x[i], 0), d = Math.sqrt(p.reduce((t, v, i) => t + v * (x[i] - m) ** 2, 0));
  const beyond = p.reduce((t, v, i) => t + ((x[i] - m) / d * s > R ? v : 0), 0); assert.ok(beyond <= M.risk(R, rho, true) + 1e-12);
}

// the hours of the first drawing: means 0, variances 900 and 1,600 and the chosen correlation; close to the risk beyond the line
for (const rho of [-1, -0.5, 0, 0.35, 1]) for (const any of [false, true]) {
  const R = any ? 100 : 2 * M.sigma(rho), h = M.hours(rho, R, any), a = h.map(v => v[0]), b = h.map(v => v[1]);
  assert.equal(h.length, 600); if (any) { const w = M.worst(R, rho), k = Math.round(600 * w.p); h.forEach((v, i) => near(v[0] + v[1], i < k ? w.up : w.down, 1e-8)); continue; }
  near(mean(a), 0, 1e-9); near(mean(b), 0, 1e-9); near(mean(a.map(v => v * v)), 900, 1e-6); near(mean(b.map(v => v * v)), 1600, 1e-6); near(mean(a.map((v, i) => v * b[i])), 1200 * rho, 1e-6);
  const beyond = h.filter(v => v[0] + v[1] > R).length / 600; assert.ok(Math.abs(beyond - E) < 0.013, rho + " " + beyond);
}

// the tasks: 100 MW by hand, 140 at correlation 1, below farm 2 from -0.40 on, 328 MW for every distribution; the ends of the controls
assert.equal(Math.ceil(M.need(0, E, false) - 1e-6), 100); assert.equal(Math.ceil(M.need(1, E, false) - 1e-6), 140); assert.ok(M.need(-0.4, E, false) < 80 && M.need(-0.35, E, false) > 80); assert.equal(Math.ceil(M.need(0, E, true) - 1e-6), 328); assert.ok(328 <= M.MOST);
near(M.risk(0, 0.5, false), 0.5); near(M.risk(0, 0.5, true), 1); assert.equal(M.worst(0, 0).down, 0); assert.ok(M.risk(M.MOST, -1, false) < 1e-280);
console.log("c2-23-chance-constraints: ok");
