// The Benders session's lab: the page's numbers from the lab's own model, then that model against enumeration on random systems.
const assert = require("node:assert"), B = require("../../assets/learn/courses/large-scale-optimization/07-benders.js");
const near = (a, b, t) => assert.ok(a === b || Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const cuts = (plans, s) => plans.map(x => B.cut(B.operate(x, s), s));
// the exchange as in the lab: the planner proposes, the operator replies, until the bounds meet; first: plans of the reader's own before it starts
function exchange(c, s, first) {
  const plans = (first || []).slice(); let log = [];
  for (let k = 0; k < 40; k++) {
    const m = B.master(c, cuts(plans, s)), best = log.length ? log[log.length - 1].best : Infinity;
    if (best - m.low < 1e-6) return log;                      // the bounds meet: no further question
    plans.push(m.x); log = B.auditor(c, plans, s);
  }
  throw new Error("no end");
}

// the four rounds of the page
let log = exchange(B.BUILD);
assert.deepEqual(log.map(r => r.x), [0, 30, 120, 90]);
assert.deepEqual(log.map(r => r.low), [0, 750, 3000, 3150]);
assert.deepEqual(log.map(r => r.expected), log.map(r => r.low));          // the planner expects its own lower bound
assert.deepEqual(log.map(r => r.cost), [Infinity, 3450, 3900, 3150]);
assert.deepEqual(log.map(r => r.best), [Infinity, 3450, 3450, 3150]);
assert.deepEqual(log.map(r => r.reply.pi), [[1, 1, 1], [40, 30, 0], [10, 0, 0], [10, 0, 0]]);
assert.deepEqual(log.map(r => [r.cut.opt, r.cut.b, r.cut.a]), [[false, 30, 1], [true, 3600, 30], [true, 900, 0], [true, 900, 0]]);
assert.deepEqual(log.map(r => r.known), [false, false, false, true]);
assert.deepEqual(log.map(r => r.before), [Infinity, Infinity, 3450, 3450]);
assert.ok(!B.same({ opt: true, a: 1, b: 30 }, { opt: false, a: 1, b: 30 }));                 // a bound on the cost is not a bound on the plan
near(log[0].reply.short, 30);

// every setting of the building cost: the best plan, its cost, the number of plans priced; after the page's exchange no new question is needed
for (const [c, x, cost, priced] of [[5, 90, 1350, 4], [15, 90, 2250, 4], [25, 90, 3150, 4], [35, 30, 3750, 2], [45, 30, 4050, 2]]) {
  log = exchange(c); const last = log[log.length - 1]; near(last.x, x); near(last.best, cost); assert.equal(log.length, priced, "building cost " + c);
  const m = B.master(c, cuts([0, 30, 120, 90])), known = B.auditor(c, [0, 30, 120, 90]); near(m.x, x); near(m.low, cost); near(known[3].best, cost);
}

// the third task of the lab: with $35 the log changes, all costs stay inside the picture, and none lies below the model
log = B.auditor(35, [0, 30, 120, 90]);
assert.deepEqual(log.map(r => r.low), [0, 1050, 3750, 3750]); assert.deepEqual(log.map(r => r.cost), [Infinity, 3750, 5100, 4050]);
assert.deepEqual(log.map(r => r.best), [Infinity, 3750, 3750, 3750]); assert.deepEqual(log.map(r => r.expected), [0, 1050, 4200, 4050]);
assert.ok(log.every(r => r.cost >= r.expected && (!r.reply.ok || r.cost < 0.95 * B.TOP)));
// $45 and 150 MW: the expected and the true cost are both above the picture, so the lab marks them at its upper edge
log = B.auditor(45, [150]); assert.deepEqual([log[0].expected, log[0].cost], [6750, 7650]); assert.ok(log[0].expected > B.TOP);

// a start at 60 MW saves one round; own plans: three kinds of reply in all, and which two questions prove that 90 MW is best
assert.deepEqual(exchange(25, B.TOY, [60]).map(r => r.x), [60, 120, 90]);
const all = Array.from({ length: B.MAX + 1 }, (_, x) => x);
assert.equal(B.kinds(all).length, 3); assert.equal(B.kinds([0, 150, 45]).length, 3); assert.equal(B.kinds([0, 10, 29]).length, 1);
for (const p of all) if (p !== 90) {
  const m = B.master(25, cuts([90, p])), proved = B.auditor(25, [90, p])[1].best - m.low < 0.5;
  assert.equal(proved, p >= 30 && p < 90, "90 and " + p);
}

// random systems: the reply is optimal and its multipliers prove it; the master is the lowest point of its cuts; the bounds hold
let seed = 7; const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };
for (let i = 0; i < 400; i++) {
  const D = rnd(40, 160), s = { demand: D, old: rnd(0.1, 0.95) * D, run: rnd(1, 40), oldRun: 0 }; s.oldRun = s.run + rnd(2, 60);
  const c = rnd(1, 80), need = D - s.old, points = [[0, 0, 0], [s.run, 0, 0], [s.oldRun, s.oldRun - s.run, 0]];
  const Q = x => x < need - 1e-9 ? Infinity : Math.max(...points.map(p => D * p[0] - x * p[1] - s.old * p[2]));       // the largest cut at x
  for (let j = 0; j < 12; j++) {
    const x = j ? rnd(0, 1.5 * D) : need, r = B.operate(x, s), p = r.pi, dual = D * p[0] - x * p[1] - s.old * p[2];
    if (r.ok) {
      near(r.cost, Q(x), 1e-6); near(r.cost, s.run * r.P[0] + s.oldRun * r.P[1], 1e-6); near(r.cost, dual, 1e-6);       // strong duality
      assert.ok(r.P[0] + r.P[1] >= D - 1e-9 && r.P[0] <= x + 1e-9 && r.P[1] <= s.old + 1e-9 && Math.min(...r.P) >= 0);
      assert.ok(p[0] - p[1] <= s.run + 1e-9 && p[0] - p[2] <= s.oldRun + 1e-9 && Math.min(...p) >= 0);
    } else assert.ok(x + s.old < D && dual > 0 && p[0] - p[1] <= 0 && p[0] - p[2] <= 0);                                 // a certificate
  }
  const best = Math.min(...[need, D].map(x => c * x + Q(x))), run = exchange(c, s), end = run[run.length - 1];
  near(end.best, best, 1e-5); assert.ok(run.length <= 7);                                                               // Theorem: 1 + 3 + 3 at most
  run.forEach((r, k) => {
    assert.ok(r.low <= best + 1e-6 && r.best >= best - 1e-6);
    if (k) assert.ok(r.low >= run[k - 1].low - 1e-6 && r.best <= run[k - 1].best);
    const m = B.master(c, run.slice(0, k).map(q => q.cut)); near(m.low, r.low, 1e-6); near(m.model(m.x), m.low, 1e-6);
    for (let j = 0; j <= 300; j++) assert.ok(m.model(j / 300 * 3 * D) >= m.low - 1e-6);                                 // no point of the model is lower
    for (let j = 0; j <= 60; j++) { const x = j / 60 * 2 * D, t = c * x + Q(x); if (isFinite(t)) assert.ok(m.model(x) <= t + 1e-6); }   // and it never exceeds the true cost
  });
}
console.log("c2-07-benders: ok");
