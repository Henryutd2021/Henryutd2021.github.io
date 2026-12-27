// The first session's lab: the numbers of the page from the lab's own model, and the merit order against a search of all dispatches.
const assert = require("node:assert"), K = require("../../assets/learn/courses/energy-optimization/01-one-hour.js");
const NOW = [400, 300, 200], cost = K.PLANTS.map(p => p.cost);
assert.deepEqual(cost, [10, 40, 100]);
// load: dispatch, cost of the hour, cost of one more megawatt, saving of one less (the table on the page and the example)
for (const [d, P, c, up, down] of [[300, [300, 0, 0], 3000, 10, 10], [350, [350, 0, 0], 3500, 10, 10], [400, [400, 0, 0], 4000, 40, 10], [600, [400, 200, 0], 12000, 40, 40],
  [601, [400, 201, 0], 12040, 40, 40], [700, [400, 300, 0], 16000, 100, 40], [750, [400, 300, 50], 21000, 100, 100], [800, [400, 300, 100], 26000, 100, 100], [900, [400, 300, 200], 36000, null, 100]]) {
  const r = K.dispatch(d, NOW); assert.deepEqual(r.P, P); assert.equal(r.cost, c); assert.equal(r.short, 0);
  assert.equal(K.next(d, NOW), up); assert.equal(K.saved(d, NOW), down);
}
assert.equal(K.dispatch(1000, NOW).short, 100); assert.equal(K.next(1000, NOW), null); assert.equal(K.saved(1000, NOW), null); assert.equal(K.saved(0, NOW), null);
assert.deepEqual(K.jumps(NOW), [400, 700]); assert.equal(K.total(NOW), 900);

// every position of the controls: the load is served exactly, no limit is broken, and the cost of one more is the running cost of the first plant with room
let seen = 0;
for (let b = 300; b <= 700; b += 10) for (let m = 100; m <= 300; m += 10) {
  const cap = [b, m, 200], all = K.total(cap), J = K.jumps(cap); let was = 0;
  for (let d = 0; d <= 1000; d += 10) {
    const r = K.dispatch(d, cap), n = K.next(d, cap); r.P.forEach((p, i) => assert.ok(p >= 0 && p <= cap[i]));
    assert.equal(r.P.reduce((a, p) => a + p, 0) + r.short, d); assert.equal(r.short, Math.max(0, d - all));
    if (d >= all) { assert.equal(n, null); assert.equal(K.marginal(d, cap), -1); continue; }
    assert.equal(n, cost[K.marginal(d, cap)]); assert.ok(n >= was); was = n;                       // it never falls as the load grows
    if (d > 0) assert.equal(n !== K.saved(d, cap), J.includes(d));                                 // the two sides differ at a jump and nowhere else
    seen++;
  }
}
assert.ok(seen > 60000);

// a second method: all dispatches in whole megawatts of small random fleets
const rnd = (s => () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; })(7), pick = n => 1 + Math.floor(rnd() * n);
for (let k = 0; k < 400; k++) {
  const cap = [pick(7), pick(7), pick(7)], d = Math.floor(rnd() * (K.total(cap) + 1)); let best = Infinity;
  for (let a = 0; a <= cap[0]; a++) for (let b = 0; b <= cap[1]; b++) for (let c = 0; c <= cap[2]; c++) if (a + b + c >= d) best = Math.min(best, a * cost[0] + b * cost[1] + c * cost[2]);
  assert.equal(K.dispatch(d, cap).cost, best);
}

// the tasks: where one more megawatt costs more than four times the average, and the capacities that solve the last two
const over = []; for (let d = 10; d < 900; d += 10) if (K.next(d, NOW) > 4 * K.dispatch(d, NOW).cost / d + 1e-9) over.push(d);
assert.deepEqual(over, [700, 710]);
const at = c => [K.dispatch(600, c).cost, K.next(600, c)], cheaper = [], tighter = [];
for (let b = 300; b <= 700; b += 10) if (at([b, 300, 200])[0] < 12000 && at([b, 300, 200])[1] === 40) cheaper.push(b);
for (let m = 100; m <= 300; m += 10) if (at([400, m, 200])[0] === 12000 && at([400, m, 200])[1] > 40) tighter.push(m);
assert.equal(cheaper[0], 410); assert.equal(cheaper[cheaper.length - 1], 600); assert.equal(cheaper.length, 20); assert.deepEqual(tighter, [200]);
assert.deepEqual(at([400, 200, 200]), [12000, 100]); assert.deepEqual(at([610, 300, 200]), [6000, 10]);
console.log("c1-01-one-hour: ok");
