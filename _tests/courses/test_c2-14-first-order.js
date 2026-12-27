// The first-order session's lab: the run of the page from the lab's own model, and that model against the small problems that each iteration solves, for every
// setting of the controls: a plant's new output, the new price, the bound over all dispatches within the limits, and the distance that the theorem lets fall.
const assert = require("node:assert"), M = require("../../assets/learn/courses/large-scale-optimization/14-first-order.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-9), a + " is not " + b), OPT = [0.8, 0.2, 3], MODES = [true, false];

// the run of the page: outputs, announced sum, price, bound; and what the page says about later iterations
const log = M.run(0.5, true, 71);
[[0, 0, 0, 0.5, 0.5], [0, 0, 0, 1, 1], [0, 0, 0, 1.5, 1.1], [0.25, 0, 0.5, 1.75, 1.15], [0.625, 0, 1, 1.75, 1.15], [0.8, 0, 0.975, 1.7625, 1.1525]].forEach((r, i) => {
  const s = log[i + 1]; near(s.x[0], r[0]); near(s.x[1], r[1]); near(s.said, r[2]); near(s.y, r[3]); near(s.low, r[4]);
});
near(log[18].y, 2.9625); near(log[18].low, 1.3925); near(log[18].miss, 0.2); near(log[20].y, 3.13125); near(log[20].low, 1.295); near(log[20].best, 1.3925); near(log[20].x[1], 0.03125);
near(log[25].own, 1.6531, 1e-4); near(log[71].low, 1.3999, 5e-5); near(log[40].low, 1.3981, 5e-5); assert.ok(M.off(log[70]) > M.TOL && M.off(log[71]) <= M.TOL);

// a second method for one iteration: each answer beats every other output within the limits, with the charge for the move; the same for the price
const TOP = [M.CAP, Infinity];
for (const ahead of MODES) for (const t of M.STEPS) {
  let before = M.start;
  for (const s of M.run(t, ahead, 60).slice(1)) {
    for (const i of [0, 1]) {
      const f = q => (M.COST[i] - before.y) * q + (q - before.x[i]) ** 2 / (2 * t);
      assert.ok(s.x[i] >= 0 && s.x[i] <= TOP[i]);
      for (const d of [-0.3, -0.01, 0.01, 0.3]) { const q = Math.min(TOP[i], Math.max(0, s.x[i] + d)); assert.ok(f(q) >= f(s.x[i]) - 1e-12); }
    }
    const sum = s.x[0] + s.x[1], was = before.x[0] + before.x[1], h = p => p * (1 - s.said) - (p - before.y) ** 2 / (2 * t);
    near(s.said, ahead ? 2 * sum - was : sum); near(s.miss, 1 - sum); near(s.heard, before.y);
    for (const d of [-0.3, -0.01, 0.01, 0.3]) assert.ok(h(s.y + d) <= h(s.y) + 1e-12);
    // the bound is the least value of cost + price times what is missing over all dispatches within the limits; that is at a corner
    near(s.low, Math.min(...[0, M.CAP].flatMap(a => [0, 1].map(b => a + 3 * b + s.y * (1 - a - b)))));
    const plan = M.repair(s.x); near(plan[0] + plan[1], 1); assert.ok(plan[0] >= 0 && plan[0] <= M.CAP && plan[1] >= 0); near(M.cost(plan), s.high);
    near(s.own, M.cost(s.x)); near(s.best, Math.max(before.best, s.low)); near(s.top, Math.min(before.top, s.high)); assert.ok(s.best <= M.BEST + 1e-9 && s.top >= M.BEST - 1e-9);
    // the distance of the proof never rises within the guaranteed range
    const far = z => { const a = z.x[0] - OPT[0], b = z.x[1] - OPT[1], p = z.y - OPT[2]; return (a * a + b * b) / t + 2 * p * (a + b) + p * p / t; };
    if (ahead && 2 * t * t < 1) assert.ok(far(s) <= far(before) + 1e-12);
    // near the optimum only plant 2 and the price move: the recursion of the last exercise
    if (before.x[0] === M.CAP && s.x[0] === M.CAP && before.x[1] > 0 && s.x[1] > 0) {
      const e = before.x[1] - 0.2, p = before.y - 3; near(s.x[1] - 0.2, e + t * p); near(s.y - 3, (1 - (ahead ? 2 : 1) * t * t) * p - t * e);
    }
    before = s;
  }
}

// which settings settle and which close the gap, and from which iteration on; what never settles does not settle later either
assert.deepEqual(M.STEPS.map(t => M.settles(t, true)), [1587, 410, 190, 111, 71, 50, 38, 29, 23, 13, 32, 304, null, null, null]);
assert.deepEqual(M.STEPS.map(t => M.proves(t, true, 0.01)), [75, 39, 28, 22, 18, 16, 19, 13, 12, 11, 10, 40, null, 12, 11]);
assert.ok(M.STEPS.every(t => M.settles(t, false) === null));
assert.deepEqual(M.STEPS.map(t => M.proves(t, false, 0.01)), [72, 36, 24, 18, 14, 12, 24, 9, 8, 7, 6, 11, 11, 18, 21]);
for (const [t, a] of [[1.16, true], [1.2, true], [1.3, true], [0.1, false], [1, false], [1.3, false]]) assert.ok(M.run(t, a, 20000).slice(-50).some(s => M.off(s) > 100 * M.TOL), t + " " + a);
for (const t of M.STEPS) for (const a of MODES) assert.ok(M.run(t, a, 2000).every(s => s.y >= 0 && s.y < 4 && s.x[0] + s.x[1] < 1.4), "inside the plane: " + t);   // and the price needs no limit at zero

// the goals: the iterations that prove 1% while a fifth is missing; the only step below 20 iterations; the last step that settles
assert.deepEqual(M.run(0.5, true, 100).filter(s => M.gap(s) < 0.01 && s.miss > 0.19).map(s => s.k), [18, 19]);
assert.deepEqual(M.STEPS.filter(t => M.settles(t, true) !== null && M.settles(t, true) < 20), [1]);
assert.equal(M.STEPS.filter(t => M.settles(t, true) !== null).pop(), 1.15); assert.equal(M.STEPS[M.STEPS.indexOf(1.15) + 1], 1.16);
near(M.bound(0), 0); near(M.bound(3), 1.4); near(M.cost(M.repair([0, 0])), 3); assert.equal(M.gap(M.start), 1);
console.log("c2-14-first-order: ok");
