// The ADMM session's lab: the runs of the page from the lab's own model, and that model against a search over all outputs, for every setting of the controls.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/13-admm.js");
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const prices = (mode, step, n) => M.run(mode, step, n).slice(1).map(s => +s.price.toFixed(2)), OPT = 3200, MODES = ["price", "penalty"];
const ends = (mode, step) => M.run(mode, step, M.MOST).findIndex(s => M.gap(s) <= M.TOL);

// the three runs of the page
assert.deepEqual(prices("price", 0.1, 7), [40, -20, 20, 10, 25, 2.5, 36.25]); assert.deepEqual(prices("price", 0.04, 2), [16, 16]);
const three = M.run("penalty", 0.05, 4).slice(1);
assert.deepEqual(three.map(s => [s.p[0], s.p[1], s.miss, s.price].map(v => +v.toFixed(6))), [[80, 160, 160, 8], [80, 240, 80, 12], [80, 280, 40, 14], [80, 300, 20, 15]]);
assert.deepEqual(three.map(s => [+s.low.toFixed(1), +s.high.toFixed(1)]), [[2400, 3555.6], [3000, 3250], [3150, 3209.9], [3187.5, 3202.2]]);
assert.deepEqual(three.map(s => +s.off.toFixed(6)), [8, 4, 2, 1]);                                      // the difference of the marginal costs is the dual residual

// a second method: every answer against a search over outputs from 0 up, the bound against the same search, the plan against the load
const charged = (mode, step, i, heard, other, q) => M.SLOPE[i] * q * q / 2 - heard * q + (mode === "price" ? 0 : step / 2 * (M.LOAD - other - q) ** 2);
for (const mode of MODES) for (const step of M.STEPS) {
  let before = M.start;
  for (const s of M.run(mode, step, 12).slice(1)) {
    for (const i of [0, 1]) {
      const other = i === 0 ? before.p[1] : s.p[0], mine = charged(mode, step, i, s.heard, other, s.p[i]);
      assert.ok(s.p[i] >= 0);
      for (const d of [-50, -5, -0.5, -0.05, 0.05, 0.5, 5, 50]) if (s.p[i] + d >= 0) assert.ok(charged(mode, step, i, s.heard, other, s.p[i] + d) > mine - 1e-9);
      assert.ok(charged(mode, step, i, s.heard, other, 0) >= mine - 1e-9);
    }
    near(s.miss, M.LOAD - s.p[0] - s.p[1]); near(s.price, before.price + step * s.miss); near(s.heard, before.price);
    const dual = [0, 1].reduce((t, i) => { const q = Math.max(0, s.price / M.SLOPE[i]); return t + M.SLOPE[i] * q * q / 2 - s.price * q; }, M.LOAD * s.price);
    near(s.low, dual, 1e-6 * (1 + Math.abs(dual))); assert.ok(s.low <= OPT + 1e-9 && s.high >= OPT - 1e-9 && s.best <= OPT + 1e-9 && s.top >= OPT - 1e-9 && s.best >= before.best && s.top <= before.top);
    if (s.plan) { near(s.plan[0] + s.plan[1], M.LOAD); near(M.cost(s.plan), s.high); } else assert.equal(s.high, Infinity);
    const run = before.price >= 0 && s.p.every(q => q > 0); if (run) near(s.price - 16, M.left(mode, step) * (before.price - 16), 1e-6 * (1 + Math.abs(before.price)));
    if (mode === "penalty") { near(s.price, M.SLOPE[1] * s.p[1]); near(s.off, step * (s.p[1] - before.p[1])); }
    before = s;
  }
}

// which settings settle, and in how many rounds
assert.deepEqual(M.STEPS.map(s => ends("price", s)), [13, 5, 3, 2, 3, 5, 13].concat(Array(8).fill(-1)));
assert.deepEqual(M.STEPS.map(s => ends("penalty", s)), [16, 9, 7, 6, 6, 5, 5, 5, 5, 5, 5, 6, 7, 11, 20]);
assert.ok(M.STEPS.every(s => M.left("penalty", s) < 1 && M.left("penalty", s) > 0)); near(M.left("price", 0.08), -1); near(M.left("penalty", 0.1), 4 / 9);
assert.equal(M.STEPS.reduce((a, b) => M.left("penalty", b) < M.left("penalty", a) ? b : a), 0.1);
// goal c: these three settings, and no other, send 8, 12, 14 and 15 dollars
assert.deepEqual(MODES.flatMap(m => M.STEPS.filter(s => String(prices(m, s, 4)) === "8,12,14,15").map(s => m + " " + s)), ["price 0.02", "penalty 0.05", "penalty 0.2"]);
// goal d: a load nearly met by a plan three times too expensive needs the largest penalty
const goalD = MODES.flatMap(m => M.STEPS.filter(s => M.run(m, s, M.MOST).slice(1).some(q => Math.abs(q.miss) < 5 && isFinite(q.high) && q.high > 3 * OPT)).map(s => m + " " + s));
assert.deepEqual(goalD, ["penalty 1"]); near(M.run("penalty", 1, 1)[1].high, 11392); near(M.run("penalty", 0.01, 1)[1].high, 3218.93, 0.01);
assert.equal(M.repair([0, 0]), null); assert.equal(M.gap(M.start), Infinity);
console.log("c2-13-admm: ok");
