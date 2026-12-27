// The storage session's lab: its model against the page's numbers, an exhaustive search and random schedules.
const assert = require("node:assert"), S = require("../../assets/learn/courses/energy-optimization/16-storage.js");
const near = (a, b, t) => assert.ok(Math.abs(a - b) <= (t || 1e-6), a + " is not " + b);
const DAY = [20, 10, 60, 50], TIGHT = [45, 50, 45, 50], ETAS = Array.from({ length: 19 }, (_, i) => +(0.1 + 0.05 * i).toFixed(2));

// the example of the page, schedule by schedule, and the bounds of its table
for (const [q, profit] of [[[0, -1, 0.8, 0], 38], [[-1, -1, 0.6, 1], 56], [[-1, -1, 1, 0.6], 60]]) { const r = S.run(DAY, 0.8, q); near(r.profit, profit); assert.equal(r.bad, -1); near(r.soc[3], 0); }
assert.deepEqual(S.run(DAY, 0.8, [-1, -1, 1, 0.6]).soc, [0.8, 1.6, 0.6, 0]);
assert.equal(S.run(DAY, 0.8, [-1, -1, 1, 1]).bad, 3);                                  // sells 2 MWh of 1.6
assert.equal(S.run(DAY, 0.8, [-1, -1, -1, 0]).bad, 2);                                 // holds 2.4 MWh of 2
for (const [v, b] of [[40, 64], [50, 60], [60, 66]]) near(S.bound(DAY, 0.8, v), b);
// the group cases, the break-even point, and the ties: the value printed is what a small gift of energy earns, per megawatt-hour
const is = (p, eta, profit, lo, hi, q) => { const b = S.best(p, eta); near(b.profit, profit); near(b.lo, lo); near(b.hi, hi); q.forEach((x, t) => near(b.q[t], x)); };
is(DAY, 0.8, 60, 50, 50, [-1, -1, 1, 0.6]); is(DAY, 0.3, 8, 60, 60, [0, -1, 0.3, 0]); is(DAY, 0.95, 75, 50, 50, [-1, -1, 1, 0.9]);
is(DAY, 0.5, 30, 50, 60, [-1, -1, 1, 0]); is(DAY, 1, 80, 20, 50, [-1, -1, 1, 1]);
is(TIGHT, 0.8, 0, 50, 56.25, [0, 0, 0, 0]); is(TIGHT, 0.9, 0, 50, 50, [0, 0, 0, 0]); is(TIGHT, 1, 10, 45, 50, [-1, 1, -1, 1]);
near(S.run(TIGHT, 0.9, [-1, 0.9, -1, 0.9]).profit, 0);

// exhaustive search on a grid of 0.05 MW: no feasible schedule beats the lab's optimum, at any efficiency of the slider
function search(p, eta) {
  const n = Math.round(1 / 0.05); let top = -Infinity;
  (function go(t, e, money) {
    if (t === p.length) { if (money > top) top = money; return; }
    for (let k = -n; k <= n; k++) { const q = k / n, f = e - (q < 0 ? eta * q : q); if (f >= -1e-9 && f <= S.CAP + 1e-9) go(t + 1, f, money + p[t] * q); }
  })(0, 0, 0);
  return top;
}
for (const p of [DAY, TIGHT]) for (const eta of [0.1, 0.3, 0.5, 0.8, 0.95, 1]) near(search(p, eta), S.best(p, eta).profit, 1e-6);
// at every position of the efficiency slider: the optimum is feasible, ends empty, earns the smallest bound, and has no regret
for (const p of [DAY, TIGHT]) for (const eta of ETAS) {
  const b = S.best(p, eta), r = S.run(p, eta, b.q); assert.equal(r.bad, -1); near(r.profit, b.profit); near(r.soc[3], 0);
  for (const v of [b.lo, (b.lo + b.hi) / 2, b.hi]) { near(S.bound(p, eta, v), b.profit); S.regret(p, eta, v, b.q).forEach(x => near(x, 0)); }
  if (b.lo > 1) assert.ok(S.bound(p, eta, b.lo - 1) > b.profit + 1e-9); assert.ok(S.bound(p, eta, b.hi + 1) > b.profit + 1e-9);
}
// random schedules and values: the bound holds, and the shares of the hours are nonnegative and add up to the gap
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; let seen = 0;
for (let k = 0; k < 40000; k++) {
  const p = k % 2 ? DAY : TIGHT, eta = ETAS[k % 19], v = 80 * rnd(), q = p.map(() => 2 * rnd() - 1), r = S.run(p, eta, q); if (r.bad >= 0) continue; seen++;
  const gap = S.bound(p, eta, v) - r.profit, parts = S.regret(p, eta, v, q); assert.ok(gap > -1e-7); parts.forEach(x => assert.ok(x > -1e-7)); near(parts.reduce((a, b) => a + b, 0), gap, 1e-6);
}
assert.ok(seen > 2000);
// one number instead of eight: below the value the store runs empty, above it energy is left over
assert.equal(S.run(DAY, 0.8, S.follow(DAY, 0.8, 40)).bad, 3); near(S.run(DAY, 0.8, S.follow(DAY, 0.8, 40)).soc[3], -0.4); near(S.run(DAY, 0.8, S.follow(DAY, 0.8, 55)).soc[3], 0.6);
console.log("c1-16-storage: ok, " + seen + " random schedules");
